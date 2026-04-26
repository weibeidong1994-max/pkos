#!/usr/bin/env python3
"""
Hermes Agent - PKOS API 调用示例

演示 Hermes 如何使用 PKOS skill 调用 PKOS 服务。
这个脚本展示了完整的调用流程：意图识别 → 添加前缀 → 调用 API → 处理响应。
"""

import json
import time
import uuid
import subprocess
from datetime import datetime
from typing import Dict, Any, Optional


class PKOSClient:
    """PKOS 客户端 - Hermes 调用 PKOS 服务的封装"""

    def __init__(
        self,
        pkos_url: str = "http://localhost:8001",
        user_id: str = "hermes-agent",
        chat_id: str = "hermes-session"
    ):
        """
        初始化 PKOS 客户端

        Args:
            pkos_url: PKOS 服务地址
            user_id: 用户标识
            chat_id: 对话标识（用于回调）
        """
        self.pkos_url = pkos_url.rstrip('/')
        self.user_id = user_id
        self.chat_id = chat_id

    def _detect_intent(self, user_input: str) -> str:
        """
        检测用户意图

        Returns:
            "save_only" - 仅保存到知识库
            "save_and_output" - 保存并生成文章
        """
        # 输出意图关键词（包含平台发布意图）
        output_keywords = [
            "整理成文章", "生成文章", "写成文章", "输出文章", "整理成文",
            "发到公众号", "发公众号", "发小红书", "发知乎", "发即刻",
            "公众号文章", "小红书文章", "知乎文章"
        ]

        user_input_lower = user_input.lower().strip()

        # 检查输出意图
        for keyword in output_keywords:
            if keyword.lower() in user_input_lower:
                return "save_and_output"

        # 默认：仅保存
        return "save_only"

    def _add_prefix(self, user_input: str, intent: str) -> str:
        """
        根据意图添加前缀

        Args:
            user_input: 用户原始输入
            intent: 意图类型

        Returns:
            添加了前缀的文本
        """
        if intent == "save_only":
            return f"保存：{user_input}"
        elif "公众号" in user_input:
            return f"发到公众号：{user_input}"
        elif "小红书" in user_input:
            return f"发小红书：{user_input}"
        elif "知乎" in user_input:
            return f"发知乎：{user_input}"
        else:
            return f"整理成文章：{user_input}"

    def _call_curl(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        使用 curl 调用 PKOS API

        Args:
            payload: JSON 请求体

        Returns:
            PKOS 响应（已解析的 JSON）
        """
        cmd = [
            "curl", "-s", "-X", "POST",
            f"{self.pkos_url}/agent/receive",
            "-H", "Content-Type: application/json",
            "-d", json.dumps(payload, ensure_ascii=False)
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                return {
                    "error": True,
                    "message": f"Curl 执行失败: {result.stderr}"
                }

            return json.loads(result.stdout)
        except subprocess.TimeoutExpired:
            return {"error": True, "message": "请求超时"}
        except json.JSONDecodeError as e:
            return {"error": True, "message": f"响应解析失败: {e}", "raw": result.stdout}
        except Exception as e:
            return {"error": True, "message": str(e)}

    def check_health(self) -> bool:
        """检查 PKOS 服务健康状态"""
        try:
            result = subprocess.run(
                ["curl", "-s", f"{self.pkos_url}/health"],
                capture_output=True,
                text=True,
                timeout=5
            )
            data = json.loads(result.stdout)
            return data.get("status") == "ok"
        except:
            return False

    def save(self, content: str, chat_id: Optional[str] = None) -> Dict[str, Any]:
        """
        保存内容到知识库（仅保存）

        Args:
            content: 要保存的内容
            chat_id: 对话ID（可选，默认使用初始化时的 chat_id）

        Returns:
            PKOS 响应
        """
        prefixed = f"保存：{content}"
        return self._send(prefixed, chat_id)

    def generate_article(
        self,
        content: str,
        chat_id: Optional[str] = None,
        genre: str = "long_article",
        channel: str = "wechat"
    ) -> Dict[str, Any]:
        """
        保存并生成文章

        Args:
            content: 内容主题或原文
            chat_id: 对话ID
            genre: 文章体裁（long_article, short_post 等）
            channel: 发布渠道（wechat, xiaohongshu, zhihu 等）

        Returns:
            PKOS 响应
        """
        # 根据渠道选择前缀
        if channel == "wechat":
            prefix = "整理成文章："
        elif channel == "xiaohongshu":
            prefix = "发小红书："
        elif channel == "zhihu":
            prefix = "发知乎："
        else:
            prefix = "生成文章："

        prefixed = f"{prefix}{content}"
        response = self._send(prefixed, chat_id)

        # 如果是手动触发（无原文上下文），额外调用 /api/output
        if response.get("status") == "received" and genre:
            self._trigger_output(content, genre, channel)

        return response

    def _send(self, prefixed_text: str, chat_id: Optional[str] = None) -> Dict[str, Any]:
        """内部方法：发送请求到 PKOS"""
        payload = {
            "msg_id": str(uuid.uuid4()),
            "user_id": self.user_id,
            "chat_id": chat_id or self.chat_id,
            "timestamp": int(time.time()),
            "content": [
                {
                    "type": "text",
                    "data": prefixed_text
                }
            ]
        }

        return self._call_curl(payload)

    def _trigger_output(self, query: str, genre: str, channel: str):
        """手动触发输出任务（当没有保存上下文时）"""
        cmd = [
            "curl", "-s", "-X", "POST",
            f"{self.pkos_url}/api/output",
            "-H", "Content-Type: application/json",
            "-d", json.dumps({
                "query": query,
                "genre": genre,
                "channel": channel
            }, ensure_ascii=False)
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            return json.loads(result.stdout)
        except:
            return {"error": True}

    def retry(self, inbox_id: str) -> Dict[str, Any]:
        """
        重试失败的任务

        Args:
            inbox_id: 要重试的 inbox 条目 ID

        Returns:
            重试响应
        """
        cmd = [
            "curl", "-s", "-X", "POST",
            f"{self.pkos_url}/api/retry/{inbox_id}",
            "-H", "Content-Type: application/json"
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            return json.loads(result.stdout)
        except:
            return {"error": True}

    def format_response(self, response: Dict[str, Any], intent: str) -> str:
        """
        格式化响应为用户友好的消息

        Args:
            response: PKOS 响应
            intent: 用户意图

        Returns:
            格式化后的消息字符串
        """
        if response.get("error"):
            return f"❌ 调用 PKOS 失败: {response.get('message', '未知错误')}"

        status = response.get("status")
        inbox_id = response.get("inbox_id", "unknown")
        msg_type = response.get("msg_type", "note")

        if status != "received":
            return f"⚠️ PKOS 返回异常: {json.dumps(response, ensure_ascii=False)}"

        if intent == "save_only":
            return (
                f"✅ 已保存到知识库\n\n"
                f"• Inbox ID: `{inbox_id}`\n"
                f"• 类型: {msg_type}\n\n"
                f"🤖 PKOS 正在分析内容..."
            )
        else:
            return (
                f"✅ 已收到并开始处理\n\n"
                f"• Inbox ID: `{inbox_id}`\n"
                f"• 类型: {msg_type}\n\n"
                f"📄 正在生成文章...\n"
                f"⏳ 请稍候（约 2-3 分钟）..."
            )


# ============================================================================
# 使用示例
# ============================================================================

def example_usage():
    """使用示例"""

    # 创建客户端
    client = PKOSClient(
        pkos_url="http://localhost:8001",
        user_id="hermes-agent",
        chat_id="hermes-session"
    )

    # 1. 检查服务健康状态
    print("=== 检查 PKOS 服务状态 ===")
    if client.check_health():
        print("✅ PKOS 服务运行正常")
    else:
        print("❌ PKOS 服务未运行，请先启动服务")
        print("   启动命令: cd /Users/weibeidong/Documents/pkos && bash scripts/start.sh")
        return

    # 2. 示例：保存笔记
    print("\n=== 示例 1: 保存笔记 ===")
    user_input = "今天读到一个关于AI自我意识的深刻观点"
    intent = client._detect_intent(user_input)
    prefixed = client._add_prefix(user_input, intent)
    print(f"用户输入: {user_input}")
    print(f"检测意图: {intent}")
    print(f"添加前缀: {prefixed}")

    response = client.save(user_input)
    formatted = client.format_response(response, intent)
    print(f"\nPKOS 响应: {json.dumps(response, ensure_ascii=False)}")
    print(f"\n给用户的回复:\n{formatted}")

    # 3. 示例：生成文章
    print("\n=== 示例 2: 生成文章 ===")
    user_input = "整理成文章：关于AI时代的产品经理如何平衡用户体验与商业化"
    intent = client._detect_intent(user_input)
    prefixed = client._add_prefix(user_input, intent)
    print(f"用户输入: {user_input}")
    print(f"检测意图: {intent}")
    print(f"添加前缀: {prefixed}")

    response = client.generate_article("AI时代的产品经理如何平衡用户体验与商业化")
    formatted = client.format_response(response, intent)
    print(f"\nPKOS 响应: {json.dumps(response, ensure_ascii=False)}")
    print(f"\n给用户的回复:\n{formatted}")

    # 4. 示例：发布到公众号
    print("\n=== 示例 3: 发布到公众号 ===")
    user_input = "发到公众号：深度解析夸克浏览器的商业化策略"
    intent = client._detect_intent(user_input)
    prefixed = client._add_prefix(user_input, intent)
    print(f"用户输入: {user_input}")
    print(f"检测意图: {intent}")
    print(f"添加前缀: {prefixed}")

    response = client.generate_article(
        "深度解析夸克浏览器的商业化策略",
        channel="wechat"
    )
    formatted = client.format_response(response, intent)
    print(f"\nPKOS 响应: {json.dumps(response, ensure_ascii=False)}")
    print(f"\n给用户的回复:\n{formatted}")

    # 5. 示例：重试任务
    print("\n=== 示例 4: 重试任务 ===")
    # 假设有一个失败的 inbox_id
    test_inbox_id = "20260425-143052"
    print(f"重试 inbox: {test_inbox_id}")
    retry_response = client.retry(test_inbox_id)
    print(f"重试响应: {json.dumps(retry_response, ensure_ascii=False)}")


if __name__ == "__main__":
    example_usage()
