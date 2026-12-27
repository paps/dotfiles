#!/usr/bin/env bash
set -euo pipefail

# Minimal nice setup for Debian/Ubuntu (assumes passwordless sudo)
# curl-bash friendly, non-interactive, idempotent
# Meant to be used on distant hosts, new machines and containers, including dev containers
# All file downloads use cache-busted URLs to ensure fresh content is always fetched from GitHub

# Usage: curl -fsSL "https://raw.githubusercontent.com/paps/dotfiles/refs/heads/master/setup-via-curl/minimal.sh?$(date +%s)" | bash

export DEBIAN_FRONTEND=noninteractive

echo " Updating package lists..."
sudo apt-get update

echo ""
echo " Installing packages..."
sudo env DEBIAN_FRONTEND=noninteractive LC_ALL=C apt-get install -y zsh htop neovim git ripgrep tree tmux mosh file gh lazygit dialog locales

echo ""
echo " Configuring locales..."
# With all locales enabled, /etc/locale.gen can link to the full supported list.
if [[ -L /etc/locale.gen ]]; then
    sudo unlink /etc/locale.gen
fi
sudo tee /etc/locale.gen >/dev/null <<'EOF'
en_IE.UTF-8 UTF-8
en_US.UTF-8 UTF-8
fr_FR.UTF-8 UTF-8
EOF
# Rebuild from this list plus any locales supplied by Ubuntu language packs.
sudo locale-gen
sudo update-locale --reset LANG=en_IE.UTF-8

echo ""
echo " Downloading ~/.tmux.conf..."
curl -fsSL "https://raw.githubusercontent.com/paps/dotfiles/refs/heads/master/tmux/tmux.conf?$(date +%s)" -o ~/.tmux.conf

# Pick a color once to help distinguish remote hosts. Keep any local edits.
if [[ ! -e ~/.tmux.local.conf && ! -L ~/.tmux.local.conf ]]; then
    echo ""
    echo " Creating ~/.tmux.local.conf..."

    colors=(red green yellow magenta cyan brightblue brightred brightgreen brightyellow brightmagenta brightcyan)
    color=${colors[RANDOM % ${#colors[@]}]}

    cat > ~/.tmux.local.conf <<EOF
# Choose a color below and use it for the status bar's bg and the active border's fg.
# ${colors[*]}
set -g status-style 'bg=$color,fg=black'
set -g pane-active-border-style 'fg=$color'
EOF
fi

echo ""
echo " Setting up git aliases..."
git config --global alias.st status
git config --global alias.ci commit
git config --global alias.co checkout

echo ""
echo " Downloading ~/.zshrc..."
curl -fsSL "https://raw.githubusercontent.com/paps/dotfiles/refs/heads/master/zsh/zshrc?$(date +%s)" -o ~/.zshrc

echo ""
# Set zsh as default shell for current user
CURRENT_SHELL=$(getent passwd "$(whoami)" | cut -d: -f7)
ZSH_PATH=$(command -v zsh)
if [ "$CURRENT_SHELL" != "$ZSH_PATH" ]; then
    echo " Setting zsh as default shell..."
    sudo usermod -s "$ZSH_PATH" "$(whoami)"
else
    echo " zsh is already the default shell."
fi

echo ""
echo " Downloading ~/.config/nvim/init.lua..."
mkdir -p ~/.config/nvim
curl -fsSL "https://raw.githubusercontent.com/paps/dotfiles/refs/heads/master/nvim/init.lua?$(date +%s)" -o ~/.config/nvim/init.lua

# Tailscale hints
echo ""
if ! command -v tailscale &>/dev/null; then
    echo " Tailscale is not installed. To install:"
    echo "    curl -fsSL https://tailscale.com/install.sh | sh"
else
    if ! tailscale_status=$(tailscale status 2>/dev/null) || ! tailscale_ips=$(tailscale ip 2>/dev/null); then
        echo " Tailscale is installed but not running. To enable:"
        echo "    sudo tailscale up"
    else
        echo " Tailscale is running (nice!). IP:"
        echo "$tailscale_ips"
        echo ""
        echo " Tailscale status:"
        echo "$tailscale_status"
    fi

    current_user=$(id -un)
    operator=$(tailscale debug prefs 2>/dev/null | sed -n 's/.*"OperatorUser":[[:space:]]*"\([^"]*\)".*/\1/p') || operator=""
    if [[ $operator != "$current_user" ]]; then
        echo ""
        echo " To manage Tailscale without sudo, run:"
        printf '    sudo tailscale set --operator=%q\n' "$current_user"
    fi
fi

echo ""
echo " Done :)"
