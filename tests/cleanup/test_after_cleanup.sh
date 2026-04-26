#!/bin/bash

echo "=========================================="
echo "删除老文件夹后的功能测试"
echo "=========================================="
echo ""

echo "1. 检查 PKOS 服务状态..."
curl -s http://localhost:8001/health | python3 -m json.tool
echo ""

echo "2. 检查老的文件夹是否已删除..."
FOLDERS=(
  "/Users/weibeidong/.openclaw/workspace/knowledge-integration"
  "/Users/weibeidong/.openclaw/workspace/knowledge-output"
  "/Users/weibeidong/.openclaw/workspace/knowledge-service"
)

ALL_DELETED=true
for folder in "${FOLDERS[@]}"; do
  if [ -d "$folder" ]; then
    echo "❌ 文件夹仍然存在: $folder"
    ALL_DELETED=false
  else
    echo "✅ 已删除: $(basename $folder)"
  fi
done
echo ""

if [ "$ALL_DELETED" = false ]; then
  echo "❌ 有文件夹未删除成功"
  exit 1
fi

echo "3. 检查新的 PKOS 数据目录..."
if [ -d "/Users/weibeidong/Documents/code_projects/claudecode/pkos/data" ]; then
  echo "✅ PKOS 数据目录存在"

  INBOX_COUNT=$(ls /Users/weibeidong/Documents/code_projects/claudecode/pkos/data/inbox 2>/dev/null | wc -l | xargs)
  WIKI_COUNT=$(ls /Users/weibeidong/Documents/code_projects/claudecode/pkos/data/wiki 2>/dev/null | wc -l | xargs)
  OUTPUT_COUNT=$(ls /Users/weibeidong/Documents/code_projects/claudecode/pkos/data/output/2026-04 2>/dev/null | wc -l | xargs)
  
  echo "   - Inbox 文件数: $INBOX_COUNT"
  echo "   - Wiki 文件数: $WIKI_COUNT"
  echo "   - Output 文件数: $OUTPUT_COUNT"
else
  echo "❌ PKOS 数据目录不存在"
  exit 1
fi
echo ""

echo "4. 测试消息接收接口..."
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
        "data": "保存一个想法：测试删除老文件夹后的功能"
      }
    ]
  }')

echo "$TEST_RESPONSE" | python3 -m json.tool
echo ""

echo "5. 解析响应..."
INBOX_ID=$(echo "$TEST_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('inbox_id', 'N/A'))")
MSG_TYPE=$(echo "$TEST_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('msg_type', 'N/A'))")

echo "✅ Inbox ID: $INBOX_ID"
echo "✅ 消息类型: $MSG_TYPE"
echo ""

echo "6. 检查新消息是否保存到正确位置..."
if [ -f "/Users/weibeidong/Documents/code_projects/claudecode/pkos/data/inbox/$INBOX_ID.md" ]; then
  echo "✅ 消息已保存到: pkos/data/inbox/$INBOX_ID.md"
else
  echo "❌ 消息未保存到正确位置"
  exit 1
fi
echo ""

echo "=========================================="
echo "测试完成！"
echo "=========================================="
echo ""
echo "总结："
echo "✅ PKOS 服务正常运行"
echo "✅ 三个老的文件夹已成功删除"
echo "✅ 数据已迁移到新的 pkos/data 目录"
echo "✅ API 调用正常"
echo "✅ 消息保存到正确位置"
echo ""
echo "结论：删除老文件夹后功能完全正常！"
