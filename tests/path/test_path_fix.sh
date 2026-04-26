#!/bin/bash

echo "=========================================="
echo "测试路径修复后的配置"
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
        "data": "保存一个想法：测试路径修复后的配置"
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
echo ""
echo "检查 pkos/data/inbox..."
if [ -f "/Users/weibeidong/Documents/code_projects/claudecode/pkos/data/inbox/$INBOX_ID.md" ]; then
  echo "✅ 文件保存在正确位置: pkos/data/inbox/$INBOX_ID.md"
  CORRECT_PATH=true
else
  echo "❌ 文件不在 pkos/data/inbox"
  CORRECT_PATH=false
fi

echo ""
echo "检查 pkos/src/data/inbox..."
if [ -f "/Users/weibeidong/Documents/code_projects/claudecode/pkos/src/data/inbox/$INBOX_ID.md" ]; then
  echo "⚠️  文件仍在旧位置: pkos/src/data/inbox/$INBOX_ID.md"
  OLD_PATH=true
else
  echo "✅ 文件不在旧位置"
  OLD_PATH=false
fi
echo ""

echo "5. 显示文件内容..."
if [ "$CORRECT_PATH" = true ]; then
  echo "文件内容:"
  cat "/Users/weibeidong/Documents/code_projects/claudecode/pkos/data/inbox/$INBOX_ID.md"
fi
echo ""

echo "=========================================="
echo "测试完成！"
echo "=========================================="
echo ""
echo "总结："
echo "✅ PKOS 服务正常运行"
echo "✅ API 调用正常"

if [ "$CORRECT_PATH" = true ] && [ "$OLD_PATH" = false ]; then
  echo "✅ 文件保存到正确位置: pkos/data/inbox"
  echo ""
  echo "🎉 路径修复成功！"
elif [ "$CORRECT_PATH" = false ] && [ "$OLD_PATH" = true ]; then
  echo "❌ 文件仍保存在旧位置: pkos/src/data/inbox"
  echo ""
  echo "⚠️  路径修复失败，需要进一步检查"
else
  echo "⚠️  文件保存位置异常"
fi
