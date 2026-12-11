# GitHub Codespaces로 실습하기

내 컴퓨터에 Docker나 WSL2를 설치하지 않고, 브라우저에서 이 책의 4장 이후 실습을 따라 할 수 있는 환경입니다. Codespace를 만들면 Docker·Docker Compose·uv·Python 3.12가 준비된 Linux 환경이 열립니다.

## 사양과 비용

- 4코어·16GB 메모리·32GB 디스크 기계를 씁니다. Auto Ontology 이미지 빌드에 필요해서 더 작은 기계는 고를 수 없게 해 두었습니다.
- 비용은 **Codespace를 만든 사람의 계정**에서 차감됩니다. GitHub 개인 계정에는 매달 무료 사용량이 있습니다. 4코어 기계는 1시간에 4코어시간씩 차감됩니다. 최신 한도는 [GitHub 문서](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces)에서 확인하세요.
- 결제 수단을 등록하지 않은 계정은 무료 사용량을 다 쓰면 멈출 뿐, 자동으로 청구되지 않습니다.
- 첫 `docker compose up -d --build`는 약 8분 걸렸습니다(2026-11-29 시험).

## 시작하기

1. 저장소 화면의 **Code → Codespaces → Create codespace on main**을 누릅니다.
2. (권장) 만들기 전에 저장소의 Codespaces 비밀값 `NVIDIA_API_KEY`를 등록해 두면, 터미널에서 `$NVIDIA_API_KEY`로 쓸 수 있습니다. 개인 설정의 **Settings → Codespaces → Secrets**에서 이 저장소를 골라 등록합니다. 4-2에서 `.env`의 모델 키 항목에 이 값을 넣습니다.
3. 터미널이 열리면 책 4-1의 **실습 1**부터 따라 합니다. 저장소는 이미 받아져 있으므로 `git clone`은 건너뜁니다.

## APP_URL은 Codespaces 주소로

Codespaces에서는 웹 화면이 `localhost`가 아니라 `https://<codespace 이름>-3000.app.github.dev` 같은 주소로 열립니다. 로그인은 브라우저 주소와 `APP_URL`이 같아야 되므로(4-1), `.env`의 `APP_URL`에는 다음 명령이 출력하는 값을 넣습니다.

```bash
bash .devcontainer/show_app_url.sh
```

시험에서 이 값으로 맞췄을 때 로그인 요청은 200이었고, 출처가 `http://localhost:3000`이면 403이었습니다.

웹 화면은 VS Code 아래쪽 **포트** 탭에서 3000번의 주소를 눌러 엽니다. 포트는 기본으로 **비공개**라 내 GitHub 계정으로만 열립니다. 공개로 바꾸지 마세요.

## 터미널에서 API를 부를 때는 localhost

브라우저와 달리 **터미널의 curl·스크립트는 `http://localhost:3000`으로** 부릅니다. 비공개 포트의 전달 주소는 GitHub 로그인을 거쳐야 해서, 터미널에서 부르면 302(로그인 페이지로 이동)만 돌아옵니다. 책의 `AUTO_ONTOLOGY_URL`(4-3에서 설정, 5장 이후 예제 스크립트가 읽음)은 Codespaces에서 `http://localhost:3000`으로 둡니다. 14-1의 `AO_URL`처럼 로그인(Origin 검사)까지 스크립트로 하는 예제는 Codespaces에서 시험하지 않았습니다.

```bash
export AUTO_ONTOLOGY_URL=http://localhost:3000
```

정리하면 이렇습니다.

| 어디서 | 주소 |
|---|---|
| 브라우저(웹 화면, 로그인) | 전달 주소 (`.env`의 `APP_URL`과 같게) |
| 터미널(curl, 예제 스크립트) | `http://localhost:3000` |

## 끝낸 뒤

- 쓰지 않으면 30분 뒤(기본값) 자동으로 멈추지만, 멈춘 Codespace도 저장 공간 사용량을 씁니다.
- 실습을 마쳤으면 [github.com/codespaces](https://github.com/codespaces)에서 Codespace를 **삭제**하세요.
