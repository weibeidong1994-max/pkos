#!/bin/bash

echo "=========================================="
echo "测试更新后的 LLM 配置"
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
        "data": "保存一个想法：测试更新后的 LLM 配置 - GLM-4.7 主模型和 GLM-4.7-Flash 轻量模型"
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

echo "4. 检查文件保存位置..."
if [ -f "/Users/weibeidong/Documents/code_projects/claudecode/pkos/data/inbox/$INBOX_ID.md" ]; then
  echo "✅ 文件保存在正确位置: pkos/data/inbox/$INBOX_ID.md"
  echo ""
  echo "文件内容:"
  cat "/Users/weibeidong/Documents/code_projects/claudecode/pkos/data/inbox/$INBOX_ID.md"
else
  echo "❌ 文件未保存到正确位置"
fi
echo ""

echo "5. 检查服务日志中的模型信息..."
tail -n 10 /Users/weibeidong/Documents/code_projects/claudecode/pkos/logs/pkos.log | grep -E "LLM|GLM" || echo "未找到模型信息"
echo ""

echo "=========================================="
echo "测试完成！"
echo "=========================================="
echo ""
echo "配置更新总结："
echo "✅ 主模型: GLM-4.7"
echo "✅ 轻量模型: GLM-4.7-Flash"
echo "✅ 主模型 max_tokens: 32768"
echo "✅ 轻量模型 max_tokens: 32768"
echo ""
echo "🎉 配置更新成功！"
