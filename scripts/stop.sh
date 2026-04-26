#!/bin/bash

# PKOS 服务停止脚本

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PKOS_DIR="$(dirname "$SCRIPT_DIR")"
LOGS_DIR="$PKOS_DIR/logs"

echo "=========================================="
echo "PKOS 服务停止"
echo "=========================================="
echo ""

if [ -f "$LOGS_DIR/pkos.pid" ]; then
    PID=$(cat "$LOGS_DIR/pkos.pid")
    if kill -0 "$PID" 2>/dev/null; then
        echo "🛑 停止 PKOS 服务 (PID: $PID)..."
        kill "$PID"
        rm "$LOGS_DIR/pkos.pid"
        echo "✅ 已停止"
    else
        echo "⚠️  进程不存在"
        rm "$LOGS_DIR/pkos.pid"
    fi
else
    echo "⚠️  未找到 PID 文件"
fi

echo ""
echo "=========================================="
echo "服务已停止"
echo "=========================================="
