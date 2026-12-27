#!/usr/bin/env bash
set -euo pipefail

# Run as roy on an Ubuntu Roy workspace.
# Usage: curl -fsSL "https://raw.githubusercontent.com/paps/dotfiles/refs/heads/master/setup-via-curl/roy-workspace.sh?$(date +%s)" | bash

# Start with the shared packages and dotfiles for Zsh, tmux and Neovim.
echo " Running minimal setup..."
curl -fsSL "https://raw.githubusercontent.com/paps/dotfiles/refs/heads/master/setup-via-curl/minimal.sh?$(date +%s)" | bash

# Stage the Neovim package and ET service files here. Clean up even on failure.
workdir=$(mktemp -d)
trap 'rm -rf -- "$workdir"' EXIT

# Fetch the stable Neovim build for this CPU. Use Debian version ordering
# to keep the installed version if it's already as new or newer.
echo " Checking for the latest stable Neovim..."
arch=$(dpkg --print-architecture)
case "$arch" in
    amd64) nvim_arch=x86_64 ;;
    arm64) nvim_arch=arm64 ;;
    *) echo " Unsupported Neovim architecture: $arch" >&2; exit 1 ;;
esac
nvim_deb="$workdir/nvim-linux-$nvim_arch.deb"
curl -fsSL "https://github.com/neovim/neovim-releases/releases/latest/download/nvim-linux-$nvim_arch.deb" -o "$nvim_deb"
latest=$(dpkg-deb -f "$nvim_deb" Version)
installed=$(dpkg-query -W -f='${Version}' neovim)
if dpkg --compare-versions "$installed" lt "$latest"; then
    echo " Upgrading Neovim from $installed to $latest..."
    # Upstream bundles the files owned by Ubuntu's separate runtime package.
    # Check dependencies before removing either package, then upgrade in place on later runs.
    if [[ $(dpkg-query -W -f='${db:Status-Status}' neovim-runtime 2>/dev/null) == installed ]]; then
        sudo dpkg --no-act --remove neovim neovim-runtime
        sudo dpkg --remove neovim neovim-runtime
    fi
    sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-remove "$nvim_deb"
fi
nvim --version | sed -n '1p'

# Run init.lua once without prompting. Neovim's -l mode exits with an
# error if vim.pack.add() fails to install a missing plugin.
echo " Installing Neovim plugins..."
NVIM_INSTALL_PLUGINS=1 nvim --headless -i NONE -l "$HOME/.config/nvim/init.lua" </dev/null

# Start Tailscale now and at boot. Leave sign-in to the user so the rest
# of setup can finish even on a workspace that hasn't joined a tailnet yet.
echo " Setting up Tailscale..."
if ! command -v tailscale >/dev/null; then
    curl -fsSL https://tailscale.com/install.sh | sh
fi
sudo systemctl enable --now tailscaled
# Let the workspace user sign in and manage Tailscale without sudo.
sudo tailscale set --operator="$(id -un)"

# Add Eternal Terminal's Ubuntu PPA if APT doesn't already see it.
echo " Setting up Eternal Terminal..."
if ! command -v add-apt-repository >/dev/null; then
    sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y software-properties-common
fi
if ! apt-cache policy et | grep -Fq '/jgmath2000/et/ubuntu'; then
    sudo add-apt-repository -y ppa:jgmath2000/et
fi

# The ET package starts its service during installation. Prepare a wrapper
# first that only launches the server once its IPv4 address is on tailscale0.
cat > "$workdir/et-tailscale" <<'BASH'
#!/bin/bash
set -euo pipefail

# Wait in the service, so neither the installer nor boot waits for sign-in.
/usr/bin/tailscale wait
ip=$(/usr/bin/tailscale ip -4)
if [[ -z $ip || $ip == 0.0.0.0 ]] ||
    ! /usr/sbin/ip -o -4 addr show dev tailscale0 scope global | grep -Fq " inet $ip/"; then
    echo " No local Tailscale IPv4 address to bind Eternal Terminal to." >&2
    exit 1
fi
exec /usr/bin/etserver --cfgfile=/etc/et.cfg --bindip="$ip" --telemetry=false
BASH

# Have systemd start the wrapper after tailscaled, disable ET telemetry
# and retry after five seconds if the wrapper or server fails.
cat > "$workdir/tailscale.conf" <<'UNIT'
[Unit]
After=tailscaled.service
Wants=tailscaled.service

[Service]
Type=simple
Environment=ET_NO_TELEMETRY=1
ExecStartPre=
ExecStart=
ExecStart=/usr/local/libexec/et-tailscale
Restart=on-failure
RestartSec=5s
UNIT

# Only reload systemd and restart a running ET server when its files change.
# This keeps existing terminal sessions open on an unchanged rerun.
wrapper=/usr/local/libexec/et-tailscale
override=/etc/systemd/system/et.service.d/tailscale.conf
if ! sudo cmp -s "$workdir/et-tailscale" "$wrapper" ||
    ! sudo cmp -s "$workdir/tailscale.conf" "$override"; then
    sudo install -Dm755 "$workdir/et-tailscale" "$wrapper"
    sudo install -Dm644 "$workdir/tailscale.conf" "$override"
    sudo systemctl daemon-reload
    if systemctl is-active --quiet et; then
        sudo systemctl restart et
    fi
fi

# Install ET with the override in place and enable it for future boots.
sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y et
sudo systemctl enable --now et

# Run the official Claude Code and Codex installers as the workspace user.
# Include their install directory in this shell's PATH immediately.
export PATH="$HOME/.local/bin:$PATH"
echo " Installing Claude Code..."
curl -fsSL https://claude.ai/install.sh | bash
# Skip the prompt to launch Codex before its configuration is ready.
echo " Installing OpenAI Codex..."
curl -fsSL https://chatgpt.com/codex/install.sh | CODEX_NON_INTERACTIVE=1 sh

# Create a private Codex config only on first setup. Preserve existing
# settings and symlinks, including links whose targets are currently missing.
# Use high reasoning effort and full access without approval prompts.
# Keep activity animations on and disable the starfield and welcome effects.
codex_config="$HOME/.codex/config.toml"
if [[ -e $codex_config || -L $codex_config ]]; then
    echo " Keeping existing Codex config at $codex_config"
else
    echo " Configuring Codex with full access and no approval prompts..."
    (
        umask 077
        set -o noclobber
        mkdir -p "$HOME/.codex"
        cat > "$codex_config" <<'TOML'
model_reasoning_effort = "high"
default_permissions = ":danger-full-access"
approval_policy = "never"

[tui]
vim_mode_default = true
# Keep animations enabled even if Codex detects a screen reader.
animations = true

[tui.effects]
effort = true
progress = true
title = true
shimmer = true
starfield = false
welcome = false
TOML
    )
fi

# Install the global secrets skill once. Leave local edits and secret files alone.
secrets_dir="$HOME/.agents/skills/secrets"
if [[ -e "$secrets_dir/SKILL.md" || -L "$secrets_dir/SKILL.md" ]]; then
    echo " Keeping existing secrets skill at $secrets_dir/SKILL.md"
else
    echo " Installing the secrets skill..."
    (
        umask 077
        set -o noclobber
        mkdir -p "$secrets_dir"
        cat > "$secrets_dir/SKILL.md" <<'MARKDOWN'
---
name: secrets
description: Find and use locally stored secrets such as PostgreSQL credentials, Cloudflare API tokens, Stripe keys and other service credentials.
---

# Secrets

Secrets are stored in `.secret.*` files alongside this skill,
in `~/.agents/skills/secrets/`. Their filenames indicate what
they are for.

When you need a secret, look in this directory.

Treat these values as sensitive throughout your work. Be careful
to avoid exposing them in conversation, terminal output, logs,
commits or other places where they shouldn't appear.
MARKDOWN
    )
fi

# Check the actual ET listener. The service can be active while its
# wrapper is still waiting for Tailscale sign-in or an IPv4 address.
echo " Roy workspace setup complete."
if ! tailscale wait --timeout=2s >/dev/null 2>&1; then
    echo " Eternal Terminal is waiting for Tailscale. To connect, run: tailscale up"
elif ! ip=$(tailscale ip -4) || [[ -z $ip ]]; then
    echo " Eternal Terminal needs a Tailscale IPv4 address. Check tailscale status."
elif ss -H -ltn 'sport = :2022' | grep -Fq " $ip:2022 "; then
    echo " Eternal Terminal is listening on $ip:2022."
else
    echo " Eternal Terminal is not listening on $ip:2022 yet. Check: systemctl status et"
fi
