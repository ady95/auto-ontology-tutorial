FROM mcr.microsoft.com/devcontainers/python:1-3.12-bookworm
# 기본 이미지의 yarn 저장소는 서명 키 만료로 apt-get update를 실패시킨다. 이 책은 yarn을 쓰지 않으므로 제거한다.
RUN rm -f /etc/apt/sources.list.d/yarn.list
