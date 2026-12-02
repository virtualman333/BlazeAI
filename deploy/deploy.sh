#!/bin/bash
# BlazeAI 生产部署脚本（在服务器 /www/wwwroot/blazeai.m3it.cn 下执行）
set -e

DOMAIN="blazeai.m3it.cn"
REPO="https://github.com/virtualman333/BlazeAI.git"
ROOT="/www/wwwroot/${DOMAIN}"

echo "=== 1/6 拉取代码 ==="
cd "${ROOT}"
if [ -d .git ]; then
  git fetch origin main
  git reset --hard origin/main
else
  echo "请先手动 clone 仓库到 ${ROOT}"
  exit 1
fi

echo "=== 2/6 准备环境变量 ==="
if [ ! -f .env.prod ]; then
  cp deploy/.env.prod.example .env.prod
  echo "已生成 .env.prod 模板，请修改密码后重新运行！"
  exit 1
fi

echo "=== 3/6 构建并启动后端 ==="
cd deploy
docker compose --env-file ../.env.prod -f docker-compose.prod.yml up -d --build

echo "=== 4/6 等待服务就绪 ==="
sleep 15
docker compose --env-file ../.env.prod -f docker-compose.prod.yml ps

echo "=== 5/6 数据库迁移 ==="
docker exec blazeai-api alembic upgrade head || echo "迁移失败请检查日志"

echo "=== 6/6 构建前端 ==="
cd "${ROOT}/apps/web"
pnpm install --frozen-lockfile
VITE_API_BASE_URL="https://${DOMAIN}/api/v1" pnpm build
rm -rf "${ROOT}/web-dist"
cp -r dist "${ROOT}/web-dist"

echo "=== 完成 ==="
echo "API: http://127.0.0.1:8001/docs"
echo "前端: ${ROOT}/web-dist"
echo "请确认 nginx 配置已启用并申请 SSL 证书"
