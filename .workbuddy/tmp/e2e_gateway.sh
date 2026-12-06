#!/bin/bash
# 用旧系统的一条真实 API Key 走公网网关，验证密钥迁移与模型可用性
set -u
KEY=$(mysql -h127.0.0.1 -uunitokenhub -punitokenhub -N -e \
  "select k.key from unitokenhub.api_keys k join unitokenhub.users u on u.id=k.user_id \
   where k.is_active=1 and u.balance > 1 order by u.balance desc limit 1" 2>/dev/null)

if [ -z "$KEY" ]; then echo "没有可用的旧密钥"; exit 1; fi
echo "旧密钥前缀: ${KEY:0:10}…（长度 ${#KEY}）"

echo "--- /v1/models ---"
curl -s https://blazeai.m3it.cn/v1/models -H "Authorization: Bearer $KEY" | head -c 600
echo

echo "--- /v1/chat/completions (mimo-v2.5 → 上游 mimo-v2.6-flash) ---"
curl -s -w "\nstatus:%{http_code}\n" https://blazeai.m3it.cn/v1/chat/completions \
  -H "Authorization: Bearer $KEY" -H 'content-type: application/json' \
  -d '{"model":"mimo-v2.5","messages":[{"role":"user","content":"用一句话回答：1+1=?"}],"max_tokens":32}' \
  | head -c 700
echo

echo "--- 流式 ---"
curl -s -N https://blazeai.m3it.cn/v1/chat/completions \
  -H "Authorization: Bearer $KEY" -H 'content-type: application/json' \
  -d '{"model":"mimo-v2.5-pro","messages":[{"role":"user","content":"说三个字"}],"max_tokens":16,"stream":true}' \
  | tail -c 500
echo
