"""Markdown 存储模块"""
import os
import json
import logging
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
import frontmatter

logger = logging.getLogger(__name__)


# 常见的意图前缀（Hermes/OpenClaw 等客户端添加）
_INTENT_PREFIXES = [
    "保存：", "保存:", "记录：", "记录:", "知识库：", "知识库:", "存档：", "存档:", "记下来：", "记下来:",
    "整理成文章：", "整理成文章:", "生成文章：", "生成文章:", "写成文章：", "写成文章:", "输出文章：", "输出文章:",
    "发到公众号：", "发到公众号:", "发公众号：", "发公众号:",
    "发小红书：", "发小红书:", "发知乎：", "发知乎:", "发即刻：", "发即刻:",
]


def _safe_filename_title(text: str, max_length: int = 50) -> str:
    """
    从文本中提取安全的文件名标题
    
    1. 取第一行非空内容，若为空则取前 80 个字符
    2. 去除已知的意图前缀
    3. 去除非法文件名字符
    4. 智能截断到 max_length（优先在中文标点处截断，其次在空格/英文标点，避免截断在词中间）
    """
    if not text or not text.strip():
        return "未命名"
    
    # 取第一行
    first_line = text.strip().split('\n')[0].strip()
    if not first_line:
        first_line = text.strip()[:80]
    
    # 去除意图前缀
    for prefix in _INTENT_PREFIXES:
        if first_line.startswith(prefix):
            first_line = first_line[len(prefix):].strip()
            break
    
    # 去除非法文件名字符
    safe = re.sub(r'[\\/:*?"<>|\n\r\t]', '', first_line)
    safe = safe.strip()
    
    # 去除可能的 Markdown 标题前缀 (# )
    safe = safe.lstrip("# ").strip()
    
    # 智能截断
    if len(safe) > max_length:
        truncated = safe[:max_length]
        
        # 1. 优先在中文标点处截断（保留完整的中文语义单元）
        match = re.search(r'[，。！？；：、][^，。！？；：、]*$', truncated)
        if match:
            truncated = truncated[:match.start()]
        else:
            # 2. 其次在空格或英文标点处截断
            match = re.search(r'[\s\.,;:!?][^\s\.,;:!?]*$', truncated)
            if match:
                truncated = truncated[:match.start()]
            else:
                # 3. 回退到中英文边界（避免截断在英文单词中间）
                match = re.search(r'([a-zA-Z])([^a-zA-Z])[^a-zA-Z]*$', truncated)
                if match:
                    truncated = truncated[:match.start(2)]
        
        safe = truncated.strip()
    
    return safe if safe else "未命名"


@dataclass
class InboxEntry:
    """inbox 条目数据类"""
    id: str
    type: str
    tags: List[str]
    source: str
    created: str
    status: str
    raw_content: str
    title: str = ""  # 从 payload 提取的标题（独立于 raw_content）
    llm_summary: str = ""
    suggested_tags: List[str] = None
    related_wiki_pages: List[str] = None
    chat_id: str = ""
    
    def __post_init__(self):
        if self.suggested_tags is None:
            self.suggested_tags = []
        if self.related_wiki_pages is None:
            self.related_wiki_pages = []
    
    def to_markdown(self) -> str:
        """转换为 Markdown 文件内容"""
        metadata = {
            'id': self.id,
            'type': self.type,
            'tags': self.tags,
            'source': self.source,
            'created': self.created,
            'status': self.status,
            'chat_id': self.chat_id,
            'title': self.title,  # 新增：独立标题字段
        }
        
        content = f"""# 原始内容

{self.raw_content}

# LLM 初步处理

- **核心要点**：{self.llm_summary}
- **建议标签**：{' '.join(f'#{tag}' for tag in self.suggested_tags)}
- **关联线索**：{', '.join(self.related_wiki_pages) if self.related_wiki_pages else '无'}
"""
        
        post = frontmatter.Post(content, **metadata)
        return frontmatter.dumps(post)


class MarkdownStorage:
    """Markdown 文件存储管理器"""
    
    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.inbox_path = self.base_path / "inbox"
        self.wiki_path = self.base_path / "wiki"
        self.output_path = self.base_path / "output"
    
    def ensure_directories(self):
        """确保所有目录存在"""
        self.inbox_path.mkdir(parents=True, exist_ok=True)
        self.wiki_path.mkdir(parents=True, exist_ok=True)
        self.output_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"[MarkdownStorage] 目录已初始化: {self.base_path}")
    
    def save_inbox(self, entry: InboxEntry) -> str:
        """保存 inbox 条目"""
        title = _safe_filename_title(entry.raw_content, max_length=20)
        file_name = f"{entry.id}-{title}.md"
        file_path = self.inbox_path / file_name
        content = entry.to_markdown()
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"[MarkdownStorage] 保存 inbox: {file_path}")
        return str(file_path)
    
    def load_inbox(self, entry_id: str) -> Optional[InboxEntry]:
        """加载 inbox 条目（支持带标题的文件名）"""
        # 先尝试精确匹配（兼容旧格式）
        file_path = self.inbox_path / f"{entry_id}.md"
        
        if not file_path.exists():
            # 尝试通配匹配（新格式：YYYYMMDD-HHMMSS-标题.md）
            matches = list(self.inbox_path.glob(f"{entry_id}-*.md"))
            if matches:
                file_path = matches[0]
        
        if not file_path.exists():
            return None
        
        with open(file_path, 'r', encoding='utf-8') as f:
            post = frontmatter.load(f)
        
        import re
        content = post.content
        raw_match = re.search(r'# 原始内容\s*\n\n(.+?)(?=\n#|$)', content, re.DOTALL)
        raw_content = raw_match.group(1).strip() if raw_match else ""
        
        summary_match = re.search(r'\*\*核心要点\*\*：(.+?)(?=\n-|$)', content)
        llm_summary = summary_match.group(1).strip() if summary_match else ""
        
        return InboxEntry(
            id=post.get('id', entry_id),
            type=post.get('type', 'note'),
            tags=post.get('tags', []),
            source=post.get('source', 'openclaw'),
            created=post.get('created', datetime.now().isoformat()),
            status=post.get('status', 'raw'),
            raw_content=raw_content,
            title=post.get('title', ''),  # 从 frontmatter 读取 title
            llm_summary=llm_summary,
            suggested_tags=post.get('tags', []),
            related_wiki_pages=[],
            chat_id=post.get('chat_id', '')
        )
