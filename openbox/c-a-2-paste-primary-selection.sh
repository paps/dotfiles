#!/usr/bin/env bash

# Paste the PRIMARY selection (what middle click pastes) into the focused window,
# from the keyboard, in any app.
#
# Shift+Insert alone only pastes PRIMARY in terminals; GTK apps and Firefox paste
# the CLIPBOARD instead. So we temporarily put PRIMARY into the CLIPBOARD, send
# Shift+Insert (which then pastes the same text everywhere), and restore the
# previous CLIPBOARD content. Only text clipboard content is restored.

primary="$(xclip -o -selection primary 2>/dev/null)" || exit 0
[ -n "$primary" ] || exit 0

had_clipboard=false
if saved="$(xclip -o -selection clipboard 2>/dev/null)"; then
    had_clipboard=true
fi

printf '%s' "$primary" | xclip -i -selection clipboard
xdotool key --clearmodifiers "shift+Insert"

# The target app fetches the clipboard asynchronously after getting the key
# event, so give it a moment before restoring.
sleep 0.5
if $had_clipboard; then
    printf '%s' "$saved" | xclip -i -selection clipboard
fi
