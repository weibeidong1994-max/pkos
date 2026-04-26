"""核心消息处理模块"""
import logging
import httpx
from datetime import datetime
from typing import Dict, Any, List, Optional
import re

logger = logging.getLogger(__name__)


class OpenClawClient:
    """OpenClaw 回调客户端"""
    
    def __init__(self, notify_url: str = "http://localhost:8002/openclaw/notify"):
        self.notify_url = notify_url
        self.timeout = 30.0
        logger.info(f"[OpenClawClient] 初始化，回调地址: {notify_url}")
    
    async def notify_receipt(self, msg_id: str, chat_id: str, content: str) -> bool:
        """发送确认收到通知"""
        payload = {
            "reply_to": msg_id,
            "chat_id": chat_id,
            "notify_type": "receipt",
            "content": [{"type": "text", "data": content}]
        }
        return await self._send(payload)
    
    async def notify_saved(self, msg_id: str, chat_id: str, inbox_id: str, msg_type: str) -> bool:
        """发送已保存通知"""
        content = f"✅ **已保存到知识库**\n\n• 类型: {msg_type}\n• ID: `{inbox_id}`\n\n🤖 正在分析内容..."
        payload = {
            "reply_to": msg_id,
            "chat_id": chat_id,
            "notify_type": "receipt",
            "content": [{"type": "text", "data": content}]
        }
        return await self._send(payload)
    
    async def notify_output_start(self, msg_id: str, chat_id: str, query: str) -> bool:
        """发送输出开始通知"""
        content = f"📄 **文章输出中**\n\n正在为主题生成文章：\n> {query[:100]}{'...' if len(query) > 100 else ''}\n\n⏳ 请稍候..."
        payload = {
            "reply_to": msg_id,
            "chat_id": chat_id,
            "notify_type": "progress",
            "content": [{"type": "text", "data": content}]
        }
        return await self._send(payload)
    
    async def notify_output_complete(self, msg_id: str, chat_id: str, task_info: dict) -> bool:
        """发送输出完成通知"""
        title = task_info.get('title', '无标题')
        genre = task_info.get('genre', '未指定')
        channel = task_info.get('channel', '未指定')
        word_count = task_info.get('word_count', 0)
        task_id = task_info.get('task_id', 'unknown')
        
        content = f"""✅ **文章输出成功！**

📋 **{title}**

📊 任务信息
• 体裁: {genre}
• 渠道: {channel}
• 字数: {word_count}
• 任务ID: `{task_id}`"""
        
        payload = {
            "reply_to": msg_id,
            "chat_id": chat_id,
            "notify_type": "result",
            "content": [{"type": "text", "data": content}]
        }
        return await self._send(payload)
    
    async def notify_result(self, msg_id: str, chat_id: str, result_text: str) -> bool:
        """发送处理结果通知"""
        payload = {
            "reply_to": msg_id,
            "chat_id": chat_id,
            "notify_type": "result",
            "content": [{"type": "text", "data": result_text}]
        }
        return await self._send(payload)
    
    async def _send(self, payload: Dict[str, Any]) -> bool:
        """发送 HTTP POST 请求"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(self.notify_url, json=payload)
                response.raise_for_status()
                logger.info(f"[OpenClawClient] 回调成功: {payload.get('notify_type')}")
                return True
        except Exception as e:
            logger.error(f"[OpenClawClient] 回调失败: {e}")
            return False


class MessageHandler:
    """消息处理器"""
    
    # 意图路由表：前缀 → (channel, genre)
    # 按匹配优先级排序（越具体越靠前）
    _INTENT_ROUTES = [
        # 公众号
        ("发到公众号：", "wechat", "long_article"),
        ("发到公众号:", "wechat", "long_article"),
        ("发公众号：", "wechat", "long_article"),
        ("发公众号:", "wechat", "long_article"),
        # 小红书
        ("发小红书：", "xiaohongshu", "opinion"),
        ("发小红书:", "xiaohongshu", "opinion"),
        # 知乎
        ("发知乎：", "zhihu", "opinion"),
        ("发知乎:", "zhihu", "opinion"),
        # 即刻
        ("发即刻：", "jike", "opinion"),
        ("发即刻:", "jike", "opinion"),
        # Twitter
        ("发twitter：", "twitter", "opinion"),
        ("发twitter:", "twitter", "opinion"),
        ("发Twitter：", "twitter", "opinion"),
        ("发Twitter:", "twitter", "opinion"),
        # 通用输出（无明确渠道 → 默认 blog）
        ("整理成文章：", "blog", "long_article"),
        ("整理成文章:", "blog", "long_article"),
        ("生成文章：", "blog", "long_article"),
        ("生成文章:", "blog", "long_article"),
        ("写成文章：", "blog", "long_article"),
        ("写成文章:", "blog", "long_article"),
        ("输出文章：", "blog", "long_article"),
        ("输出文章:", "blog", "long_article"),
    ]
    
    # 保存意图前缀（仅保存，不触发输出）
    SAVE_ONLY_PREFIXES = [
        "保存：", "保存:", "记录：", "记录:", "知识库：", "知识库:", "存档：", "存档:", "记下来：", "记下来:",
    ]
    
    # 输出意图关键词（用于关键词匹配兜底）
    OUTPUT_INTENT_KEYWORDS = [
        "整理成文章", "生成文章", "写成文章", "输出文章", "整理成文",
        "发到公众号", "发公众号", "发小红书", "发知乎", "发即刻", "发twitter",
        "公众号文章", "小红书文章", "知乎文章",
    ]
    
    def __init__(self, storage, llm_client, compile_engine, output_engine, config=None):
        self.storage = storage
        self.llm_client = llm_client
        self.compile_engine = compile_engine
        self.output_engine = output_engine
        self.config = config
        notify_url = config.get('input.openclaw.notify_url', 'http://localhost:8002/openclaw/notify') if config else 'http://localhost:8002/openclaw/notify'
        self.openclaw_client = OpenClawClient(notify_url=notify_url)
    
    async def handle_envelope_sync(
        self,
        msg_id: str,
        user_id: str,
        chat_id: str,
        timestamp: int,
        content: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        同步处理消息信封（立即返回）
        
        流程：
        1. 快速分类
        2. 写入 inbox
        3. 立即回调
        4. 返回确认
        """
        from src.storage.markdown_storage import InboxEntry
        
        text_content = self._extract_text(content)
        msg_type = self._quick_classify(text_content)
        
        entry_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        
        entry = InboxEntry(
            id=entry_id,
            type=msg_type,
            tags=[],
            source="openclaw",
            created=datetime.now().isoformat(),
            status="raw",
            raw_content=text_content,
            llm_summary="",
            suggested_tags=[],
            related_wiki_pages=[],
            chat_id=chat_id
        )
        
        file_path = self.storage.save_inbox(entry)
        
        await self.openclaw_client.notify_receipt(
            msg_id=msg_id,
            chat_id=chat_id,
            content=f"✅ 已收到消息，正在处理...\n\n📝 ID: `{entry_id}`"
        )
        
        return {
            "status": "received",
            "inbox_id": entry_id,
            "msg_type": msg_type,
            "file_path": file_path,
            "chat_id": chat_id
        }
    
    async def process_envelope_async(self, msg_id: str, inbox_id: str, msg_type: str, chat_id: str = ""):
        """
        异步处理消息
        
        流程：
        1. LLM 分类
        2. 更新 inbox
        3. 检测用户意图（仅保存 vs 保存并输出）
        4. 根据意图执行对应操作
        """
        try:
            entry = self.storage.load_inbox(inbox_id)
            if not entry:
                logger.error(f"[MessageHandler] Inbox 条目不存在: {inbox_id}")
                return
            
            text_content = entry.raw_content
            
            llm_result = await self.llm_client.classify_content(text_content)
            
            entry.tags = llm_result.get('tags', ['待分类'])
            entry.llm_summary = llm_result.get('summary', '')
            entry.suggested_tags = llm_result.get('tags', [])
            entry.related_wiki_pages = llm_result.get('related_topics', [])
            
            self.storage.save_inbox(entry)
            
            target_chat_id = entry.chat_id or chat_id
            if not target_chat_id:
                logger.warning(f"[MessageHandler] 无法发送通知，chat_id 为空")
                return
            
            await self.openclaw_client.notify_saved(
                msg_id=msg_id,
                chat_id=target_chat_id,
                inbox_id=inbox_id,
                msg_type=msg_type
            )
            
            intent_result = self._detect_intent(text_content)
            intent = intent_result.get("intent", "save_only")
            channel = intent_result.get("channel", "blog")
            genre = intent_result.get("genre", "long_article")
            
            logger.info(f"[MessageHandler] 意图识别结果: {intent} | channel={channel} | genre={genre} (inbox: {inbox_id})")
            
            if intent == "save_and_output":
                query = self._extract_query(text_content)
                
                await self.openclaw_client.notify_output_start(
                    msg_id=msg_id,
                    chat_id=target_chat_id,
                    query=query
                )
                
                try:
                    result = await self.output_engine.create_output(
                        query=query,
                        genre=genre,
                        channel=channel,
                        source_topics=llm_result.get('related_topics', []),
                        extra_instructions=f"原始消息: {text_content[:300]}"
                    )
                    
                    if result and result.get('success'):
                        await self.openclaw_client.notify_output_complete(
                            msg_id=msg_id,
                            chat_id=target_chat_id,
                            task_info=result
                        )
                    else:
                        await self.openclaw_client.notify_result(
                            msg_id=msg_id,
                            chat_id=target_chat_id,
                            result_text=f"⚠️ 文章生成失败，但内容已保存。\n\n📝 Inbox ID: `{inbox_id}`\n\n💡 可以回复 `重试 {inbox_id}` 重新生成"
                        )
                
                except Exception as output_err:
                    logger.error(f"[MessageHandler] 输出失败: {output_err}")
                    await self.openclaw_client.notify_result(
                        msg_id=msg_id,
                        chat_id=target_chat_id,
                        result_text=f"❌ 文章生成失败: {str(output_err)[:100]}\n\n📝 Inbox ID: `{inbox_id}`\n\n💡 可以回复 `重试 {inbox_id}` 重新生成"
                    )
            
            else:  # save_only
                await self.openclaw_client.notify_result(
                    msg_id=msg_id,
                    chat_id=target_chat_id,
                    result_text=f"📝 已记录 | 类型: {msg_type} | 标签: {', '.join(llm_result.get('tags', []))}"
                )
        
        except Exception as e:
            logger.error(f"[MessageHandler] 异步处理失败: {e}")
            import traceback
            traceback.print_exc()
    
    def _extract_text(self, content: List[Dict[str, Any]]) -> str:
        """提取文本内容"""
        texts = []
        for item in content:
            if item.get('type') == 'text':
                texts.append(item.get('data', ''))
        return '\n'.join(texts)
    
    def _quick_classify(self, text: str) -> str:
        """快速分类"""
        if re.match(r'https?://', text):
            return 'link'
        elif len(text) < 50:
            return 'idea'
        else:
            return 'note'
    
    def _detect_intent(self, text: str) -> Dict[str, str]:
        """
        检测用户意图
        
        Returns:
            {"intent": "save_and_output", "channel": "xxx", "genre": "xxx"}
            {"intent": "save_only"}
        """
        text_lower = text.lower().strip()
        
        # 1. 检查保存前缀 → 仅保存
        for prefix in self.SAVE_ONLY_PREFIXES:
            if text_lower.startswith(prefix.lower()):
                return {"intent": "save_only"}
        
        # 2. 检查输出意图前缀路由表 → 保存并输出，带渠道/体裁
        for prefix, channel, genre in self._INTENT_ROUTES:
            if text_lower.startswith(prefix.lower()):
                return {"intent": "save_and_output", "channel": channel, "genre": genre}
        
        # 3. 检查输出关键词兜底 → 保存并输出，默认 blog + long_article
        for keyword in self.OUTPUT_INTENT_KEYWORDS:
            if keyword.lower() in text_lower:
                return {"intent": "save_and_output", "channel": "blog", "genre": "long_article"}
        
        # 4. 默认：仅保存
        return {"intent": "save_only"}
    
    def _extract_query(self, text: str) -> str:
        """提取输出查询主题（移除所有意图前缀和关键词）"""
        result = text
        
        # 移除保存前缀
        for prefix in self.SAVE_ONLY_PREFIXES:
            if result.startswith(prefix):
                result = result[len(prefix):]
                break
        
        # 移除输出前缀
        for prefix, _, _ in self._INTENT_ROUTES:
            if result.startswith(prefix):
                result = result[len(prefix):]
                break
        
        # 移除关键词（仅当关键词在开头附近时）
        for keyword in self.OUTPUT_INTENT_KEYWORDS:
            if result.startswith(keyword):
                result = result[len(keyword):]
                break
        
        return result.strip(" ：:，,。.！!？?")
