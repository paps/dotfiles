#!/usr/bin/env bash

# Paste the CLIPBOARD as plain text (no formatting) into the focused window, in any app.
#
# The CLIPBOARD's text is read and put back on its own, without any rich format
# (HTML...), so the clipboard itself is left as plain text afterwards. It's also put
# in the PRIMARY selection, then Shift+Insert is sent: terminals paste PRIMARY on
# Shift+Insert, while GTK apps and Firefox paste the CLIPBOARD, so it works
# everywhere. The previous PRIMARY selection is restored afterwards (text content only).

text="$(xclip -o -selection clipboard 2>/dev/null)" || exit 0
[ -n "$text" ] || exit 0

had_primary=false
if saved_primary="$(xclip -o -selection primary 2>/dev/null)"; then
    had_primary=true
fi

printf '%s' "$text" | xclip -i -selection clipboard
printf '%s' "$text" | xclip -i -selection primary
xdotool key --clearmodifiers "shift+Insert"

# The target app fetches the selection asynchronously after getting the key
# event, so give it a moment before restoring.
sleep 0.5
if $had_primary; then
    printf '%s' "$saved_primary" | xclip -i -selection primary
fi
