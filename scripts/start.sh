#!/bin/bash

# PKOS 服务启动脚本

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PKOS_DIR="$(dirname "$SCRIPT_DIR")"
LOGS_DIR="$PKOS_DIR/logs"

mkdir -p "$LOGS_DIR"

echo "=========================================="
echo "PKOS 服务启动"
echo "=========================================="
echo ""

cd "$PKOS_DIR"

if [ ! -d "venv" ]; then
    echo "⚠️  虚拟环境不存在，正在创建..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -q fastapi uvicorn openai python-frontmatter pyyaml httpx
else
    source venv/bin/activate
fi

echo "🔵 启动 PKOS 服务 (端口 8001)..."
nohup python -m src.api.main > "$LOGS_DIR/pkos.log" 2>&1 &
echo $! > "$LOGS_DIR/pkos.pid"

sleep 2

if curl -s http://localhost:8001/health > /dev/null; then
    echo "✅ PKOS 服务已启动 (PID: $(cat $LOGS_DIR/pkos.pid))"
else
    echo "❌ PKOS 服务启动失败，请查看日志: $LOGS_DIR/pkos.log"
fi

echo ""
echo "=========================================="
echo "服务已启动"
echo "=========================================="
echo "API 地址: http://localhost:8001"
echo "健康检查: http://localhost:8001/health"
echo "日志文件: $LOGS_DIR/pkos.log"
echo ""
