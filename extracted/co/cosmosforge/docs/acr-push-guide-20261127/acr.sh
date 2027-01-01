#!/usr/bin/env bash
# ACR 镜像仓库推送/拉取工具（阿里云容器镜像服务 企业版）
# 不依赖 aliyun CLI，只用系统自带的 curl / openssl / jq / python3 / docker。
#
# 用法:
#   ./acr.sh login                 换取临时密码并登录（有效期 60 分钟）
#   ./acr.sh push  <本地镜像:标签> <仓库内镜像名:标签>
#                                  例: ./acr.sh push myimg:v1 cosmosforge/myimg:v1
#   ./acr.sh pull  <仓库内镜像名:标签>
#                                  例: ./acr.sh pull cosmosforge/myimg:v1
#   ./acr.sh list  <仓库内镜像名>   列出某仓库的所有标签
#   ./acr.sh logout
#
# 凭证文件: 同目录下 credentials（权限须为 600），格式:
#   AC_ACCESS_KEY_ID=...
#   AC_ACCESS_KEY_SECRET=...
set -euo pipefail

AC_INSTANCE_ID="cri-x6wvn6yc1b7164sr"
AC_REGION="cn-beijing"
# 推送走公网入口（需来源 IP 在白名单内）
AC_HOST="sci-registry-bj-registry.cn-beijing.cr.aliyuncs.com"
# 集群内拉取走 VPC 入口（仅阿里云同 VPC 内可达）
AC_HOST_VPC="sci-registry-bj-registry-vpc.cn-beijing.cr.aliyuncs.com"

AC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AC_CRED="${AC_DIR}/credentials"
AC_TOKEN_CACHE="${AC_DIR}/.token.json"

ac_die() { echo "错误: $*" >&2; exit 1; }

ac_load_cred() {
  [ -f "${AC_CRED}" ] || ac_die "找不到凭证文件 ${AC_CRED}"
  local perm; perm="$(stat -c '%a' "${AC_CRED}" 2>/dev/null || echo 000)"
  [ "${perm}" = "600" ] || ac_die "凭证文件权限须为 600（当前 ${perm}）。执行: chmod 600 ${AC_CRED}"
  set -a
  # shellcheck disable=SC1090
  . "${AC_CRED}"
  set +a
  : "${AC_ACCESS_KEY_ID:?凭证文件缺少 AC_ACCESS_KEY_ID}"
  : "${AC_ACCESS_KEY_SECRET:?凭证文件缺少 AC_ACCESS_KEY_SECRET}"
}

# 用 AK/SK 换临时密码；结果写缓存文件（600），不打印
ac_fetch_token() {
  local action host smethod sversion snonce ts cq sts sig resp
  action=GetAuthorizationToken
  host="cr.${AC_REGION}.aliyuncs.com"
  smethod=HMAC-SHA1; sversion=1.0
  snonce="$(python3 -c 'import uuid;print(uuid.uuid4())')"
  ts="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  local params=(
    "Format=JSON" "Version=2018-12-01" "AccessKeyId=${AC_ACCESS_KEY_ID}"
    "SignatureMethod=${smethod}" "Timestamp=${ts}" "SignatureVersion=${sversion}"
    "SignatureNonce=${snonce}" "Action=${action}" "RegionId=${AC_REGION}"
    "InstanceId=${AC_INSTANCE_ID}"
  )
  cq="$(printf '%s\n' "${params[@]}" | LC_ALL=C sort | python3 -c '
import sys, urllib.parse
enc=lambda s: urllib.parse.quote(str(s), safe="-_.~")
print("&".join(f"{enc(k)}={enc(v)}" for k,v in (l.rstrip("\n").split("=",1) for l in sys.stdin if l.strip())))
')"
  sts="GET&%2F&$(python3 -c 'import sys,urllib.parse; print(urllib.parse.quote(sys.argv[1], safe="-_.~"))' "${cq}")"
  sig="$(printf '%s' "${sts}" | openssl dgst -sha1 -hmac "${AC_ACCESS_KEY_SECRET}&" -binary | base64 | tr -d '\n')"
  sig="$(python3 -c 'import sys,urllib.parse; print(urllib.parse.quote(sys.argv[1], safe="-_.~"))' "${sig}")"
  resp="$(curl -sS --max-time 20 "https://${host}/?${cq}&Signature=${sig}")" || ac_die "连接阿里云接口失败（检查网络）"
  echo "${resp}" | jq -e '.AuthorizationToken' >/dev/null 2>&1 \
    || ac_die "换取临时密码失败: $(echo "${resp}" | jq -c '{Code,Message}' 2>/dev/null || echo "${resp:0:200}")"
  ( umask 077; echo "${resp}" | jq -c '{u:.TempUsername,p:.AuthorizationToken,e:.ExpireTime}' > "${AC_TOKEN_CACHE}" )
}

# 缓存还剩 >=120 秒就复用，否则重新换取
ac_token() {
  local now exp
  now="$(date +%s)"
  if [ -f "${AC_TOKEN_CACHE}" ]; then
    exp="$(jq -r '.e // 0' "${AC_TOKEN_CACHE}" 2>/dev/null || echo 0)"
    [ $(( exp / 1000 - now )) -ge 120 ] && return 0
  fi
  ac_fetch_token
}

# docker 登录态文件（700 目录下，脚本结束即清除，不长期留存）
AC_DOCKER_CFG="${AC_DIR}/.docker-auth"

ac_login() {
  ac_load_cred; ac_token
  # 用独立的 docker 配置目录：临时密码只落在本目录的 600 文件里，
  # 不写 ~/.docker/config.json；用完由 ac_cleanup 清除。
  mkdir -p "${AC_DOCKER_CFG}"; chmod 700 "${AC_DOCKER_CFG}"
  jq -r '.p' "${AC_TOKEN_CACHE}" | DOCKER_CONFIG="${AC_DOCKER_CFG}" docker login --username "$(jq -r '.u' "${AC_TOKEN_CACHE}")" --password-stdin "${AC_HOST}" >/dev/null 2>&1 \
    || ac_die "docker login 失败"
  export DOCKER_CONFIG="${AC_DOCKER_CFG}"
  echo "已登录 ${AC_HOST}（临时密码有效期至 $(date -d "@$(( $(jq -r '.e' "${AC_TOKEN_CACHE}") / 1000 ))" '+%Y-%m-%d %H:%M:%S')）"
}

ac_cleanup() { rm -rf "${AC_DOCKER_CFG}"; }
trap ac_cleanup EXIT

# 用临时密码向认证服务换取访问令牌（service/realm 从仓库响应头动态读取）
ac_bearer() {  # $1=仓库内镜像名  $2=权限(pull/push)
  local svc realm
  realm="$(curl -sS --max-time 15 -o /dev/null -D - "https://${AC_HOST}/v2/" | tr -d '\r' | sed -nE 's/^[Ww]ww-[Aa]uthenticate:.*realm="([^"]+)".*/\1/p' | head -1)"
  svc="$(curl -sS --max-time 15 -o /dev/null -D - "https://${AC_HOST}/v2/" | tr -d '\r' | sed -nE 's/^[Ww]ww-[Aa]uthenticate:.*service="([^"]+)".*/\1/p' | head -1)"
  [ -n "${realm}" ] && [ -n "${svc}" ] || ac_die "读取仓库认证服务地址失败"
  curl -sS --max-time 20 -u "$(jq -r '.u' "${AC_TOKEN_CACHE}"):$(jq -r '.p' "${AC_TOKEN_CACHE}")" \
    "${realm}?service=${svc}&scope=repository:${1}:${2}" | jq -r '.token // .access_token // empty'
}

case "${1:-}" in
  token)
    [ $# -eq 2 ] || ac_die "Usage: acr.sh token <repository>"
    ac_load_cred
    ac_token
    bearer="$(ac_bearer "$2" pull,push)"
    [ -n "$bearer" ] || ac_die "Could not obtain a repository token"
    printf '%s\n' "$bearer" | jq -Rnc --slurpfile auth "${AC_TOKEN_CACHE}" \
      '$auth[0] | {u,p} + {bearer:input}'
    ;;
  login)  ac_login ;;
  logout) rm -rf "${AC_DOCKER_CFG}"; rm -f "${AC_TOKEN_CACHE}"; echo "已清除本目录下的登录态与临时密码缓存" ;;
  push)
    [ $# -eq 3 ] || ac_die "用法: ./acr.sh push <本地镜像:标签> <仓库内镜像名:标签>"
    ac_login
    docker tag "${2}" "${AC_HOST}/${3}"
    # 该仓库不允许覆盖已存在的标签；单独识别这条错误，给出可操作的提示
    if ! out="$(docker push "${AC_HOST}/${3}" 2>&1)"; then
      if echo "${out}" | grep -qi "cannot be overwritten\|already existed"; then
        echo "${out}" | grep -vE "^[0-9a-f]{12}: " >&2
        ac_die "标签 ${3#*:} 在仓库里已存在，不能覆盖。请换一个新标签再推（例如加日期或版本号）。"
      fi
      echo "${out}" >&2
      ac_die "docker push 失败"
    fi
    echo "${out}" | grep -E "digest:|size:" >&2 || true
    echo "推送完成: ${AC_HOST}/${3}"
    ;;
  pull)
    [ $# -eq 2 ] || ac_die "用法: ./acr.sh pull <仓库内镜像名:标签>"
    ac_login
    docker pull "${AC_HOST}/${2}"
    docker tag  "${AC_HOST}/${2}" "${2}"
    echo "拉取完成: ${2}（同时保留带仓库地址的标签 ${AC_HOST}/${2}）"
    ;;
  list)
    [ $# -eq 2 ] || ac_die "用法: ./acr.sh list <仓库内镜像名>"
    ac_load_cred; ac_token
    bearer="$(ac_bearer "${2}" pull)"
    [ -n "${bearer}" ] || ac_die "换取访问令牌失败"
    resp="$(curl -sS --max-time 20 -H "Authorization: Bearer ${bearer}" "https://${AC_HOST}/v2/${2}/tags/list")"
    echo "${resp}" | jq -e '.tags' >/dev/null 2>&1 || ac_die "读取标签列表失败: $(echo "${resp}" | jq -c '{errors}' 2>/dev/null || echo "${resp:0:200}")"
    n="$(echo "${resp}" | jq -r '.tags | length')"
    [ "${n}" -gt 0 ] || { echo "（仓库 ${2} 存在，但没有标签）"; exit 0; }
    echo "${resp}" | jq -r '.tags[]'
    ;;
  *) sed -n '2,/^set -euo/p' "${BASH_SOURCE[0]}" | sed '$d' | sed 's/^# \{0,1\}//' ;;
esac
