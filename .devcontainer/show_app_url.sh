#!/usr/bin/env bash
# Codespaces에서 웹 화면이 열리는 주소를 출력합니다. 4-1의 APP_URL에 이 값을 넣습니다.
SHARED=/workspaces/.codespaces/shared/.env
if [ -z "${CODESPACE_NAME:-}" ] && [ -f "$SHARED" ]; then
  CODESPACE_NAME=$(grep '^CODESPACE_NAME=' "$SHARED" | head -n1 | cut -d= -f2- | tr -d '\r')
  GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN=$(grep '^GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN=' "$SHARED" | head -n1 | cut -d= -f2- | tr -d '\r')
fi
if [ -n "${CODESPACE_NAME:-}" ]; then
  echo "APP_URL=https://${CODESPACE_NAME}-3000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"
else
  echo "APP_URL=http://localhost:3000"
fi
