"""输出引擎"""
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import json

logger = logging.getLogger(__name__)


# 常见的意图前缀（Hermes/OpenClaw 等客户端添加）
_INTENT_PREFIXES = [
    "保存：", "保存:", "记录：", "记录:", "知识库：", "知识库:", "存档：", "存档:", "记下来：", "记下来:",
    "整理成文章：", "整理成文章:", "生成文章：", "生成文章:", "写成文章：", "写成文章:", "输出文章：", "输出文章:",
    "发到公众号：", "发到公众号:", "发公众号：", "发公众号:",
    "发小红书：", "发小红书:", "发知乎：", "发知乎:", "发即刻：", "发即刻:",
]


# ========== 渠道配置（Channel）==========
# 渠道决定文章的风格、格式、语言特征
CHANNELS: Dict[str, Dict[str, Any]] = {
    "blog": {
        "name": "博客",
        "style_rules": [
            "文章长度 1200~2500 字",
            "段落之间空一行",
            "使用 Markdown 小标题（## 或 ###）划分层次",
            "语言自然流畅，有个人风格",
            "结尾有总结或思考",
            "不使用 emoji",
        ],
        "format": {
            "title_style": "简洁有力的标题",
            "paragraph_length": "每段 3~5 行",
            "has_summary": True,
            "has_tags": False,
        },
    },
    "wechat": {
        "name": "微信公众号",
        "style_rules": [
            "文章长度 1500~3000 字",
            "段落之间空一行，便于移动端阅读",
            "使用小标题（## 或 ###）划分层次",
            "语言正式但不生硬，可适当使用比喻和案例",
            "结尾有简短总结或金句收束",
            "不使用 emoji",
        ],
        "format": {
            "title_style": "一句话标题，有吸引力",
            "paragraph_length": "每段 3~5 行，不超过 100 字",
            "has_summary": True,
            "has_tags": False,
        },
    },
    "zhihu": {
        "name": "知乎",
        "style_rules": [
            "文章长度 1000~2500 字",
            "采用总-分-总结构",
            "善用列表、引用块增强可读性",
            "语言理性、客观，可适度犀利",
            "适当引用数据、案例支撑观点",
            "可包含先说结论等知乎特色开头",
            "不使用 emoji",
        ],
        "format": {
            "title_style": "疑问句或观点句",
            "paragraph_length": "每段 2~4 行",
            "has_summary": True,
            "has_tags": False,
        },
    },
    "xiaohongshu": {
        "name": "小红书",
        "style_rules": [
            "文章长度 300~800 字",
            "多用短句、断行，营造节奏感",
            "大量使用 emoji 作为视觉分隔和情绪表达",
            "语言亲切、口语化，像朋友聊天",
            "开头有钩子（痛点/好奇/共鸣）",
            "结尾引导互动（提问/求点赞收藏）",
        ],
        "format": {
            "title_style": "带 emoji 的短标题，15 字以内",
            "paragraph_length": "每段 1~3 行，甚至单行成段",
            "has_summary": False,
            "has_tags": True,
        },
    },
    "jike": {
        "name": "即刻",
        "style_rules": [
            "文章长度 200~600 字",
            "像发动态，轻松随意",
            "可玩梗、有态度、带个人色彩",
            "适当使用 emoji，但不要过度",
            "结尾可引导讨论",
        ],
        "format": {
            "title_style": "可无标题，或以短句开头",
            "paragraph_length": "极度碎片化，单句或双句成段",
            "has_summary": False,
            "has_tags": True,
        },
    },
    "twitter": {
        "name": "Twitter / X",
        "style_rules": [
            "文章长度 100~500 字",
            "核心观点前置，第一句就是金句",
            "语言精炼，没有废话",
            "可适当使用 emoji 增强视觉",
        ],
        "format": {
            "title_style": "无标题，直接正文",
            "paragraph_length": "极短，每段 1~3 行",
            "has_summary": False,
            "has_tags": True,
        },
    },
}


# ========== 体裁配置（Genre）==========
# 体裁决定文章的内容结构和叙事方式
GENRES: Dict[str, Dict[str, Any]] = {
    "long_article": {
        "name": "长文章",
        "structure": [
            "引人入胜的开头（故事/问题/场景）",
            "正文展开（3~5 个小节，层层递进）",
            "案例或数据支撑",
            "总结升华",
            "结尾金句或行动号召",
        ],
    },
    "tutorial": {
        "name": "教程/指南",
        "structure": [
            "目标说明：解决什么问题",
            "前置条件：需要什么准备",
            "步骤详解：分步骤说明，每步有要点",
            "常见问题：可能遇到的坑",
            "进阶建议：下一步可以做什么",
        ],
    },
    "review": {
        "name": "评测/复盘",
        "structure": [
            "评测对象简介",
            "评价维度（列出评估标准）",
            "各维度分析（优缺点）",
            "综合评分/结论",
            "适合人群/使用建议",
        ],
    },
    "opinion": {
        "name": "观点/评论",
        "structure": [
            "核心观点（开门见山）",
            "背景/上下文",
            "论证过程（正反两面）",
            "反驳可能的质疑",
            "结论与展望",
        ],
    },
    "story": {
        "name": "故事/叙事",
        "structure": [
            "场景设定（时间、地点、人物）",
            "冲突/转折",
            "过程展开",
            "高潮",
            "结局与感悟",
        ],
    },
}


# ========== System Prompt ==========
SYSTEM_PROMPT = """你是一位专业的内容创作者，擅长根据不同平台的特点撰写高质量文章。
你的文章结构清晰、语言流畅、观点鲜明，能够引发读者共鸣。
请直接输出文章正文，不要包含思考过程或元信息。"""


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


class OutputEngine:
    """输出引擎 - 生成文章"""
    
    def __init__(self, storage, llm_client, config):
        self.storage = storage
        self.llm_client = llm_client
        self.config = config
        self.output_dir = Path(storage.output_path)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def _build_prompt(
        self,
        query: str,
        channel: str,
        genre: str,
        source_topics: Optional[List[str]] = None,
        extra_instructions: Optional[str] = None
    ) -> str:
        """组装最终 prompt"""
        channel_cfg = CHANNELS.get(channel, CHANNELS["blog"])
        genre_cfg = GENRES.get(genre, GENRES["long_article"])
        
        parts = []
        
        # 渠道风格指令
        parts.append(f"【平台要求】\n你正在为一篇「{channel_cfg['name']}」平台的内容写作。")
        parts.append("风格要求：")
        for rule in channel_cfg["style_rules"]:
            parts.append(f"- {rule}")
        
        fmt = channel_cfg["format"]
        parts.append("\n格式要求：")
        parts.append(f"- 标题风格：{fmt['title_style']}")
        parts.append(f"- 段落长度：{fmt['paragraph_length']}")
        if fmt.get("has_summary"):
            parts.append("- 结尾需包含总结")
        if fmt.get("has_tags"):
            parts.append("- 结尾需包含 3~5 个话题标签（#tag 格式）")
        
        # 体裁结构指令
        parts.append(f"\n【文章结构】\n这是一篇「{genre_cfg['name']}」，请按以下结构组织内容：")
        for item in genre_cfg["structure"]:
            parts.append(f"- {item}")
        
        # 主题
        parts.append(f"\n【主题】\n{query}")
        
        # 关联知识
        if source_topics:
            parts.append("\n【关联知识】")
            for topic in source_topics:
                parts.append(f"- {topic}")
        
        # 补充说明
        if extra_instructions:
            parts.append(f"\n【补充说明】\n{extra_instructions}")
        
        parts.append("\n请根据以上要求生成一篇完整的文章。直接输出正文，不要包含思考过程。")
        
        return "\n".join(parts)
    
    async def create_output(
        self,
        query: str,
        genre: Optional[str] = None,
        channel: Optional[str] = None,
        source_topics: Optional[List[str]] = None,
        extra_instructions: Optional[str] = None
    ) -> Dict[str, Any]:
        """创建输出任务"""
        channel = channel or "blog"
        genre = genre or "long_article"
        
        logger.info(f"[OutputEngine] 创建输出任务: channel={channel}, genre={genre}, query={query[:50]}...")
        
        task_id = datetime.now().strftime("%Y%m%d%H%M%S")
        
        try:
            prompt = self._build_prompt(
                query=query,
                channel=channel,
                genre=genre,
                source_topics=source_topics,
                extra_instructions=extra_instructions
            )
            
            content = await self.llm_client.chat(
                prompt,
                system_prompt=SYSTEM_PROMPT,
                temperature=0.75
            )
            
            # 文件名统一为 YYYYMMDD-HHMMSS-标题.md，与 inbox 格式一致，不建子文件夹
            title = _safe_filename_title(query)
            file_name = f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{title}.md"
            file_path = self.output_dir / file_name
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"[OutputEngine] 文章已保存: {file_path}")
            
            return {
                "success": True,
                "task_id": task_id,
                "title": query[:50],
                "genre": genre,
                "channel": channel,
                "word_count": len(content),
                "file_path": str(file_path)
            }
        
        except Exception as e:
            logger.error(f"[OutputEngine] 创建输出失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }
