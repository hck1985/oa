# 找到占用 8000 端口的进程并杀掉它
lsof -i:8000 | awk 'NR==2{print $2}' | xargs kill -9
echo "后端服务已关闭"