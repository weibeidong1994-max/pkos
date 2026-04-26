"""SNS 内容采集引擎

接收 Hermes 抓取的结构化内容，执行图片 OCR，合并存储到 inbox。
"""
import logging
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

from src.storage.markdown_storage import MarkdownStorage, InboxEntry

logger = logging.getLogger(__name__)

# 支持的来源平台
SUPPORTED_SOURCES = {"xiaohongshu", "weibo", "zhihu", "jike", "twitter"}

# 仅保存类前缀（不触发文章输出）
SAVE_ONLY_PREFIXES = [
    "保存：", "保存:", "记录：", "记录:", "知识库：", "知识库:",
    "存档：", "存档:", "记下来：", "记下来:",
]

# 来源平台中文名
SOURCE_NAMES = {
    "xiaohongshu": "小红书",
    "weibo": "微博",
    "zhihu": "知乎",
    "jike": "即刻",
    "twitter": "Twitter/X",
}


class IngestEngine:
    """SNS 内容采集引擎"""

    def __init__(self, storage: MarkdownStorage, mcp_client=None, output_engine=None):
        self.storage = storage
        self.mcp_client = mcp_client
        self.output_engine = output_engine

    async def process_sync(self, payload: dict) -> dict:
        """
        同步阶段：验证 + 保存到 inbox

        Returns:
            {"status": "received", "ingest_id": "...", "source": "...", "media_count": N}
        """
        source = payload.get("source", "")
        if source not in SUPPORTED_SOURCES:
            return {
                "status": "error",
                "error": "invalid_source",
                "message": f"不支持的来源平台: {source}",
            }

        url = payload.get("url", "")
        title = (payload.get("title") or "未命名").lstrip("# ").strip()
        text = payload.get("text", "")
        images = payload.get("images", [])
        image_urls = payload.get("image_urls", [])
        tags = payload.get("tags", [])
        chat_id = payload.get("chat_id", "hermes-session")

        # 构建 inbox 条目（先存图片 URL，OCR 后续补充）
        now = datetime.now()
        entry_id = now.strftime("%Y%m%d-%H%M%S")

        raw_content = self._build_raw_content(
            title=title,
            text=text,
            ocr_results=[],
            source=source,
            url=url,
            tags=tags,
            media_count=len(images) or len(image_urls),
            image_urls=image_urls,
        )

        entry = InboxEntry(
            id=entry_id,
            type="sns_post",
            tags=tags,
            source=source,
            created=now.isoformat(),
            status="raw",
            raw_content=raw_content,
            title=title,  # 新增：保存标题到 frontmatter
            chat_id=chat_id,
        )

        file_path = self.storage.save_inbox(entry)
        logger.info(f"[IngestEngine] 同步保存完成: {entry_id} -> {file_path}")

        total_media = len(images) + len(image_urls)
        return {
            "status": "received",
            "ingest_id": entry_id,
            "source": source,
            "media_count": total_media,
            "message": f"内容已接收，{'正在处理 OCR...' if total_media else '已保存'}",
        }

    async def process_async(
        self,
        ingest_id: str,
        payload: dict,
        intent_prefix: str = "保存：",
    ):
        """
        异步阶段：OCR + 内容合并 + 更新 inbox + 可选触发输出
        """
        images = payload.get("images", [])
        image_urls = payload.get("image_urls", [])
        source = payload.get("source", "")
        url = payload.get("url", "")
        title = (payload.get("title") or "未命名").lstrip("# ").strip()
        text = payload.get("text", "")
        tags = payload.get("tags", [])
        chat_id = payload.get("chat_id", "hermes-session")

        # 1. 图片 OCR
        ocr_results = []
        all_images = images + await self._download_remote_images(image_urls)

        if all_images and self.mcp_client:
            logger.info(f"[IngestEngine] 开始 OCR，共 {len(all_images)} 张图片")
            for i, img_path in enumerate(all_images):
                try:
                    ocr_text = await self._ocr_image(img_path)
                    if ocr_text:
                        ocr_results.append({
                            "index": i + 1,
                            "path": img_path,
                            "text": ocr_text,
                        })
                        logger.info(f"[IngestEngine] 图片 {i+1} OCR 完成: {len(ocr_text)} 字")
                except Exception as e:
                    logger.warning(f"[IngestEngine] 图片 {i+1} OCR 失败: {e}")
                    ocr_results.append({
                        "index": i + 1,
                        "path": img_path,
                        "text": f"[OCR 失败: {e}]",
                    })
        elif all_images:
            logger.warning("[IngestEngine] MCP 客户端未初始化，跳过 OCR")

        # 2. 重建完整内容（含图片 URL + OCR）
        raw_content = self._build_raw_content(
            title=title,
            text=text,
            ocr_results=ocr_results,
            source=source,
            url=url,
            tags=tags,
            media_count=len(all_images),
            image_urls=image_urls,
        )

        # 3. 更新 inbox 文件
        entry = self.storage.load_inbox(ingest_id)
        if entry:
            entry.raw_content = raw_content
            entry.status = "processed"
            entry.llm_summary = f"来自{SOURCE_NAMES.get(source, source)}的采集内容，{len(all_images)} 张图片，{len(ocr_results)} 条 OCR"
            self.storage.save_inbox(entry)
            logger.info(f"[IngestEngine] inbox 已更新: {ingest_id}")

        # 4. 根据意图前缀决定是否触发文章输出
        if intent_prefix not in SAVE_ONLY_PREFIXES and self.output_engine:
            logger.info(f"[IngestEngine] 触发文章生成，前缀: {intent_prefix}")
            try:
                channel, genre = self._resolve_channel_genre(intent_prefix)
                await self.output_engine.create_output(
                    query=f"基于以下采集内容生成文章：\n\n{raw_content}",
                    genre=genre,
                    channel=channel,
                )
                logger.info(f"[IngestEngine] 文章生成任务已创建")
            except Exception as e:
                logger.error(f"[IngestEngine] 文章生成失败: {e}")

    async def _ocr_image(self, image_path: str) -> str:
        """对单张图片做 OCR"""
        if not self.mcp_client:
            return ""

        result = await self.mcp_client.understand_image(
            image_url=image_path,
            prompt="请提取这张图片中的所有文字内容，保持原始排版。如果图片是纯文字截图，直接输出文字。如果图片包含图表或设计稿，描述其主要内容。",
        )
        if result.get("success"):
            return result.get("result", "")
        return ""

    async def _download_remote_images(self, image_urls: List[str]) -> List[str]:
        """下载远程图片到本地临时目录"""
        if not image_urls:
            return []

        import tempfile
        import urllib.request

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_dir = Path(tempfile.mkdtemp(prefix=f"pkos_ingest_{timestamp}_"))
        local_paths = []

        for i, url in enumerate(image_urls):
            try:
                ext = ".jpg"
                parsed_path = Path(url.split("?")[0])
                if parsed_path.suffix and len(parsed_path.suffix) <= 5:
                    ext = parsed_path.suffix

                dest = dest_dir / f"img_{i:03d}{ext}"
                req = urllib.request.Request(url, headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
                })
                with urllib.request.urlopen(req, timeout=30) as resp:
                    dest.write_bytes(resp.read())
                local_paths.append(str(dest))
            except Exception as e:
                logger.warning(f"[IngestEngine] 下载图片失败 {url}: {e}")

        return local_paths

    def _build_raw_content(
        self,
        title: str,
        text: str,
        ocr_results: List[dict],
        source: str,
        url: str,
        tags: List[str],
        media_count: int,
        image_urls: Optional[List[str]] = None,
    ) -> str:
        """构建结构化的 Markdown 内容"""
        clean_title = title.lstrip("# ").strip() if title else "未命名"
        parts = [f"# {clean_title}\n"]

        # 正文
        if text:
            parts.append(text)
            parts.append("")

        # 图片 URL（先存，OCR 后续补充）
        if image_urls:
            parts.append("## 图片链接\n")
            for i, img_url in enumerate(image_urls, 1):
                parts.append(f"- 图片 {i}: {img_url}")
            parts.append("")

        # OCR 结果
        if ocr_results:
            parts.append("## 图片 OCR\n")
            for ocr in ocr_results:
                parts.append(f"### 图片 {ocr['index']}")
                parts.append(f"> {ocr['text']}\n")

        # 元信息
        parts.append("## 元信息")
        parts.append(f"- 来源: {SOURCE_NAMES.get(source, source)}")
        parts.append(f"- 原始链接: {url}")
        parts.append(f"- 图片数量: {media_count}")
        if tags:
            parts.append(f"- 标签: {' '.join('#' + t for t in tags)}")

        return "\n".join(parts)

    def _resolve_channel_genre(self, intent_prefix: str) -> tuple:
        """根据意图前缀解析 channel 和 genre"""
        prefix_map = {
            "整理成文章：": ("blog", "long_article"),
            "整理成文章:": ("blog", "long_article"),
            "生成文章：": ("blog", "long_article"),
            "生成文章:": ("blog", "long_article"),
            "写成文章：": ("blog", "long_article"),
            "写成文章:": ("blog", "long_article"),
            "输出文章：": ("blog", "long_article"),
            "输出文章:": ("blog", "long_article"),
            "发到公众号：": ("wechat", "long_article"),
            "发到公众号:": ("wechat", "long_article"),
            "发公众号：": ("wechat", "long_article"),
            "发公众号:": ("wechat", "long_article"),
            "发小红书：": ("xiaohongshu", "opinion"),
            "发小红书:": ("xiaohongshu", "opinion"),
            "发知乎：": ("zhihu", "opinion"),
            "发知乎:": ("zhihu", "opinion"),
            "发即刻：": ("jike", "opinion"),
            "发即刻:": ("jike", "opinion"),
            "发twitter：": ("twitter", "opinion"),
            "发twitter:": ("twitter", "opinion"),
        }
        return prefix_map.get(intent_prefix, ("blog", "long_article"))
