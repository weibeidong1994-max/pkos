"""MiniMax Coding Plan MCP 客户端

封装 MiniMax MCP 服务器的 web_search 和 understand_image 工具。
使用 stdio 传输方式，每次调用时启动子进程。

依赖: mcp (Python SDK)
"""
import logging
import os
from typing import Dict, Any, Optional
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = logging.getLogger(__name__)


class MiniMaxMCPClient:
    """MiniMax Coding Plan MCP 客户端"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_host: str = "https://api.minimaxi.com",
        command: str = "uvx",
        timeout: float = 60.0,
    ):
        """
        初始化 MCP 客户端

        Args:
            api_key: MiniMax API Key，默认从环境变量 MINIMAX_API_KEY 读取
            api_host: MiniMax API Host
            command: 启动 MCP 服务器的命令（uvx 或绝对路径）
            timeout: 单次工具调用超时（秒）
        """
        self.api_key = api_key or os.environ.get("MINIMAX_API_KEY", "")
        self.api_host = api_host
        self.command = command
        self.timeout = timeout

        if not self.api_key:
            logger.warning("[MiniMaxMCPClient] API Key 未设置，MCP 功能将不可用")

    def _get_server_params(self) -> StdioServerParameters:
        """构建 MCP 服务器启动参数"""
        return StdioServerParameters(
            command=self.command,
            args=["minimax-coding-plan-mcp", "-y"],
            env={
                **os.environ,
                "MINIMAX_API_KEY": self.api_key,
                "MINIMAX_API_HOST": self.api_host,
            },
        )

    @asynccontextmanager
    async def _session(self):
        """建立 MCP 会话（异步上下文管理器）"""
        if not self.api_key:
            raise RuntimeError("MiniMax API Key 未配置")

        params = self._get_server_params()
        logger.debug("[MiniMaxMCPClient] 启动 MCP 服务器...")

        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                logger.debug("[MiniMaxMCPClient] MCP 会话已建立")
                yield session

    async def web_search(self, query: str) -> Dict[str, Any]:
        """
        使用 MiniMax MCP 进行网络搜索

        Args:
            query: 搜索查询词，建议 3-5 个关键词

        Returns:
            {
                "success": bool,
                "query": str,
                "results": list[dict] | None,
                "error": str | None
            }
        """
        logger.info(f"[MiniMaxMCPClient] web_search: {query}")

        try:
            async with self._session() as session:
                result = await session.call_tool(
                    "web_search",
                    {"query": query},
                )

                # 解析工具返回结果
                text_parts = []
                for content in result.content:
                    if hasattr(content, "text"):
                        text_parts.append(content.text)

                raw_text = "\n".join(text_parts)

                # 尝试解析为结构化数据（MCP 返回的通常是 JSON 字符串）
                import json

                try:
                    parsed = json.loads(raw_text)
                    return {
                        "success": True,
                        "query": query,
                        "results": parsed if isinstance(parsed, list) else [parsed],
                        "raw": raw_text,
                        "error": None,
                    }
                except json.JSONDecodeError:
                    # 非 JSON 格式，作为纯文本返回
                    return {
                        "success": True,
                        "query": query,
                        "results": None,
                        "raw": raw_text,
                        "error": None,
                    }

        except Exception as e:
            logger.error(f"[MiniMaxMCPClient] web_search 失败: {e}")
            return {
                "success": False,
                "query": query,
                "results": None,
                "raw": None,
                "error": str(e),
            }

    async def understand_image(
        self,
        image_url: str,
        prompt: str = "请详细描述这张图片的内容",
    ) -> Dict[str, Any]:
        """
        使用 MiniMax MCP 分析图片内容

        Args:
            image_url: 图片路径，支持本地绝对/相对路径 或 HTTP/HTTPS URL
            prompt: 对图片的分析要求/提问

        Returns:
            {
                "success": bool,
                "image_url": str,
                "prompt": str,
                "result": str | None,
                "error": str | None
            }
        """
        logger.info(f"[MiniMaxMCPClient] understand_image: {image_url}")

        try:
            async with self._session() as session:
                result = await session.call_tool(
                    "understand_image",
                    {
                        "image_source": image_url,
                        "prompt": prompt,
                    },
                )

                text_parts = []
                for content in result.content:
                    if hasattr(content, "text"):
                        text_parts.append(content.text)

                raw_text = "\n".join(text_parts)

                return {
                    "success": True,
                    "image_url": image_url,
                    "prompt": prompt,
                    "result": raw_text,
                    "error": None,
                }

        except Exception as e:
            logger.error(f"[MiniMaxMCPClient] understand_image 失败: {e}")
            return {
                "success": False,
                "image_url": image_url,
                "prompt": prompt,
                "result": None,
                "error": str(e),
            }

    async def health_check(self) -> Dict[str, Any]:
        """健康检查：尝试列出可用工具"""
        try:
            async with self._session() as session:
                tools = await session.list_tools()
                tool_names = [t.name for t in tools.tools]
                return {
                    "success": True,
                    "available_tools": tool_names,
                    "error": None,
                }
        except Exception as e:
            return {
                "success": False,
                "available_tools": [],
                "error": str(e),
            }
