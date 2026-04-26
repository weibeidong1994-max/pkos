"""LLM 抽象层客户端"""
import asyncio
import logging
import re
from typing import Dict, Any, Optional
from openai import OpenAI

logger = logging.getLogger(__name__)


class LLMClient:
    """LLM 抽象层 - 统一的 LLM 调用接口"""
    
    def __init__(
        self,
        provider: str = "openai",
        model: str = None,
        api_key: str = None,
        max_tokens: int = 4096,
        base_url: str = None
    ):
        self.provider = provider.lower()
        self.model = model or "gpt-4"
        self.max_tokens = max_tokens
        self.base_url = base_url
        
        if self.provider in ["openai", "zai", "minimax"]:
            if base_url:
                self.client = OpenAI(api_key=api_key, base_url=base_url)
            else:
                self.client = OpenAI(api_key=api_key)
        else:
            raise ValueError(f"不支持的 provider: {provider}")
        
        logger.info(f"[LLMClient] 初始化完成: provider={provider}, model={model}")
    
    async def chat(
        self,
        prompt: str,
        system_prompt: str = None,
        temperature: float = 0.7
    ) -> str:
        """统一的聊天接口"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        loop = asyncio.get_event_loop()
        
        def _call():
            return self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=temperature
            )
        
        response = await loop.run_in_executor(None, _call)
        
        message = response.choices[0].message
        content = message.content or ""
        
        if not content and hasattr(message, 'reasoning_content'):
            content = message.reasoning_content or ""
        
        # MiniMax M2.7 的响应包含 <think>...</think> 思考过程，过滤掉
        if self.provider == "minimax":
            content = re.sub(r'<think>.*?</think>\s*', '', content, flags=re.DOTALL)
        
        return content
    
    async def classify_content(self, content: str) -> Dict[str, Any]:
        """对内容进行初步分类"""
        try:
            system_prompt = """你是一个内容分类助手。请分析输入的内容，返回 JSON 格式：
{
  "type": "idea|link|note|log|media",
  "tags": ["标签1", "标签2"],
  "summary": "内容摘要",
  "related_topics": ["相关主题1", "相关主题2"]
}"""
            
            prompt = f"请分析以下内容：\n{content}"
            response = await self.chat(prompt, system_prompt=system_prompt, temperature=0.3)
            
            import json
            
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                return {
                    "type": "note",
                    "tags": ["待分类"],
                    "summary": content[:100],
                    "related_topics": []
                }
        
        except Exception as e:
            logger.error(f"[LLMClient] 分类失败: {e}")
            return {
                "type": "note",
                "tags": ["待分类"],
                "summary": content[:100],
                "related_topics": []
            }
