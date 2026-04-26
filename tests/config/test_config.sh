#!/bin/bash

echo "=========================================="
echo "测试新的 PKOS 服务配置"
echo "=========================================="
echo ""

echo "1. 检查 PKOS 服务状态..."
curl -s http://localhost:8001/health | python3 -m json.tool
echo ""

echo "2. 测试消息接收接口..."
TEST_RESPONSE=$(curl -s -X POST http://localhost:8001/agent/receive \
  -H "Content-Type: application/json" \
  -d '{
    "msg_id": "test-'$(date +%s)'",
    "user_id": "test-user",
    "chat_id": "test-chat",
    "timestamp": '$(date +%s)',
    "content": [
      {
        "type": "text",
        "data": "测试消息：这是一条测试消息"
      }
    ]
  }')

echo "$TEST_RESPONSE" | python3 -m json.tool
echo ""

echo "3. 解析响应..."
INBOX_ID=$(echo "$TEST_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('inbox_id', 'N/A'))")
MSG_TYPE=$(echo "$TEST_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('msg_type', 'N/A'))")

echo "✅ Inbox ID: $INBOX_ID"
echo "✅ 消息类型: $MSG_TYPE"
echo ""

echo "=========================================="
echo "测试完成！"
echo "=========================================="
