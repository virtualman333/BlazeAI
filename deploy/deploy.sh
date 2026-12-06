#!/bin/bash
# BlazeAI 生产部署脚本（在服务器 /www/wwwroot/blazeai.m3it.cn 下执行）
set -e

DOMAIN="blazeai.m3it.cn"
ROOT="/www/wwwroot/${DOMAIN}"
# 服务器直连 GitHub 常年超时：把 `git archive HEAD | gzip` 的包放到这个路径，
# 脚本就用它覆盖代码，而不是去 fetch。
SRC_TARBALL="${SRC_TARBALL:-/tmp/blazeai-src.tar.gz}"
# 前端已在本地构建并上传到 web-dist 时，跳过服务器端 pnpm 构建
SKIP_WEB_BUILD="${SKIP_WEB_BUILD:-0}"

echo "=== 1/6 更新代码 ==="
cd "${ROOT}"
if [ -f "${SRC_TARBALL}" ]; then
  echo "使用源码包 ${SRC_TARBALL}（保留 .git / .env.prod / data / world-assets）"
  tar -xzf "${SRC_TARBALL}" -C "${ROOT}"
elif [ -d .git ]; then
  git fetch origin main
  git reset --hard origin/main
else
  echo "既没有源码包也没有 .git，请先上传代码"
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

echo "=== 6/6 前端 ==="
if [ "${SKIP_WEB_BUILD}" = "1" ]; then
  echo "跳过（web-dist 已由本地构建上传）"
else
  cd "${ROOT}/apps/web"
  pnpm install --frozen-lockfile
  VITE_API_BASE_URL="https://${DOMAIN}/api/v1" pnpm build
  rm -rf "${ROOT}/web-dist"
  cp -r dist "${ROOT}/web-dist"
fi

echo "=== 完成 ==="
echo "API: http://127.0.0.1:8001/docs"
echo "前端: ${ROOT}/web-dist"
echo "nginx 配置模板: deploy/nginx-blazeai.conf（需含 ^~ /api/ 与 ^~ /v1/）"
