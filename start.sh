#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
nohup uvicorn main:app --host 0.0.0.0 --port 8000 --reload > server.log 2>&1 &
echo "✅ 服务已启动: http://127.0.0.1:8000"
echo "   日志: server.log"
