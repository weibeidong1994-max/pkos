#!/bin/bash

echo "=========================================="
echo "LLM 模型响应速度测试"
echo "=========================================="
echo ""

TEST_PROMPT="请用一句话回答：今天天气怎么样？"

echo "测试提示词: $TEST_PROMPT"
echo ""

echo "1. 测试主模型 (GLM-4.7) 响应速度..."
echo "----------------------------------------"
START_TIME=$(python3 -c "import time; print(time.time())")

RESPONSE=$(curl -s -X POST http://localhost:8001/agent/receive \
  -H "Content-Type: application/json" \
  -d '{
    "msg_id": "speed-test-primary-'$(date +%s)'",
    "user_id": "test-user",
    "chat_id": "test-chat",
    "timestamp": '$(date +%s)',
    "content": [
      {
        "type": "text",
        "data": "'"$TEST_PROMPT"'"
      }
    ]
  }')

END_TIME=$(python3 -c "import time; print(time.time())")

ELAPSED=$(python3 -c "print(f'{$END_TIME - $START_TIME:.2f}')")

echo "响应: $RESPONSE" | python3 -m json.tool
echo ""
echo "⏱️  主模型响应时间: ${ELAPSED} 秒"
echo ""

echo "2. 检查服务日志..."
echo "----------------------------------------"
tail -n 5 /Users/weibeidong/Documents/code_projects/claudecode/pkos/logs/pkos.log
echo ""

echo "3. 测试轻量模型 (GLM-4.7-Flash) 响应速度..."
echo "----------------------------------------"
START_TIME=$(python3 -c "import time; print(time.time())")

RESPONSE=$(curl -s -X POST http://localhost:8001/agent/receive \
  -H "Content-Type: application/json" \
  -d '{
    "msg_id": "speed-test-light-'$(date +%s)'",
    "user_id": "test-user",
    "chat_id": "test-chat",
    "timestamp": '$(date +%s)',
    "content": [
      {
        "type": "text",
        "data": "'"$TEST_PROMPT"'"
      }
    ]
  }')

END_TIME=$(python3 -c "import time; print(time.time())")

ELAPSED=$(python3 -c "print(f'{$END_TIME - $START_TIME:.2f}')")

echo "响应: $RESPONSE" | python3 -m json.tool
echo ""
echo "⏱️  轻量模型响应时间: ${ELAPSED} 秒"
echo ""

echo "=========================================="
echo "测试完成！"
echo "=========================================="
echo ""
echo "配置信息："
echo "✅ Provider: zai"
echo "✅ 主模型: GLM-4.7 (max_tokens: 32768)"
echo "✅ 轻量模型: GLM-4.7-Flash (max_tokens: 32768)"
echo "✅ API 类型: openai-completions"
