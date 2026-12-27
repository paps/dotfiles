FROM mcr.microsoft.com/devcontainers/base:debian

RUN echo 'cache bust 5'

USER vscode

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN curl -fsSL 'https://raw.githubusercontent.com/paps/dotfiles/refs/heads/master/setup-via-curl/minimal.sh' | bash

RUN curl -fsSL https://claude.ai/install.sh | bash
RUN curl -fsSL https://chatgpt.com/codex/install.sh | bash

# QoL improvement, e.g. to land there when doing `podman exec -it ID zsh`
WORKDIR /workspaces/dotfiles
