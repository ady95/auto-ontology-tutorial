"""14-1 실습: 브라우저 없이 Auto Ontology MCP 서버의 OAuth 토큰을 받는다 (자동 시험용).

사람이 쓸 때는 MCP 클라이언트(Claude Desktop, Cursor 등)가 브라우저 로그인으로 이 과정을 대신한다.
서버에서 자동 시험을 돌릴 때만 이 스크립트를 쓴다.

    export AO_URL=http://localhost:3000            # Auto Ontology 웹 앱 (인가 서버). .env의 APP_URL과 같은 값
                                                   # (로그인·토큰 요청의 Origin 검사, 세션 쿠키 호스트 때문)
    export MCP_URL=http://localhost:3003/mcp       # MCP 서버 엔드포인트
    export AO_EMAIL=... AO_PASSWORD=...            # 로그인할 계정 (출력하지 않는다)
    python mcp_headless_login.py token.json        # 토큰을 파일로 저장 (권한 600)

흐름: 보호 리소스 메타데이터 → 인가 서버 메타데이터 → 동적 클라이언트 등록 → 이메일 로그인(세션 쿠키)
      → /oauth2/authorize (PKCE) → (동의 화면이면 동의) → 승인 코드 → /oauth2/token
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import sys
import urllib.parse as up

import httpx

REDIRECT = "http://localhost:8765/callback"


def main(out: str) -> None:
    ao, mcp = os.environ["AO_URL"].rstrip("/"), os.environ["MCP_URL"]
    c = httpx.Client(follow_redirects=False, timeout=60)
    meta = c.get(ao + "/.well-known/oauth-authorization-server").json()
    client_id = c.post(meta["registration_endpoint"], json={
        "client_name": "headless-test", "redirect_uris": [REDIRECT],
        "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
        "token_endpoint_auth_method": "none"}).json()["client_id"]

    r = c.post(ao + "/api/auth/sign-in/email", headers={"Origin": ao},
               json={"email": os.environ["AO_EMAIL"], "password": os.environ["AO_PASSWORD"]})
    print("login", r.status_code)
    r.raise_for_status()

    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    params = {"response_type": "code", "client_id": client_id, "redirect_uri": REDIRECT,
              "scope": "openid profile email offline_access", "state": state, "resource": mcp,
              "code_challenge": challenge, "code_challenge_method": "S256"}
    r = c.get(meta["authorization_endpoint"], params=params)
    loc = r.headers.get("location", "")
    print("authorize", r.status_code, up.urlsplit(loc).path)
    if "consent" in loc:  # 동의 화면: 동의 요청을 보낸다
        q = dict(up.parse_qsl(up.urlsplit(loc).query))
        r = c.post(ao + "/api/auth/oauth2/consent", headers={"Origin": ao},
                   json={"accept": True, "consent_code": q.get("consent_code"), "oauth_query": up.urlsplit(loc).query})
        body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        loc = body.get("redirectURI") or body.get("redirect_uri") or body.get("url") or r.headers.get("location", "")
        print("consent", r.status_code, up.urlsplit(loc).path)
    q = dict(up.parse_qsl(up.urlsplit(loc).query))
    if q.get("state") != state or "code" not in q:
        sys.exit(f"no code: {up.urlsplit(loc).path} {sorted(q)}")

    r = c.post(meta["token_endpoint"], headers={"Origin": ao}, data={  # 토큰 교환도 Origin 검사를 한다
        "grant_type": "authorization_code", "code": q["code"], "redirect_uri": REDIRECT,
        "client_id": client_id, "code_verifier": verifier, "resource": mcp})
    print("token", r.status_code, "" if r.status_code < 400 else r.text[:200])
    r.raise_for_status()
    tok = r.json()
    with open(out, "w", encoding="utf-8") as f:
        json.dump(tok, f)
    os.chmod(out, 0o600)
    print("saved", out, "expires_in", tok.get("expires_in"), "scope", tok.get("scope"))


if __name__ == "__main__":
    main(sys.argv[1])
