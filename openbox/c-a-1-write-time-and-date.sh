#!/usr/bin/env bash

# Type the current date and time into the focused window, in any app.
#
# Doing this selection trick instead of directly writing the date with `xdotool type`
# because xdotool cannot type any key that is being held down while it runs, such
# as '1' in the Ctrl-Alt-1 binding used to run this script, which is super annoying.
#
# The date is put in both the CLIPBOARD and the PRIMARY selection, then Shift+Insert
# is sent: terminals paste PRIMARY on Shift+Insert, while GTK apps and Firefox paste
# the CLIPBOARD, so it works everywhere. Ctrl+V would not work in terminals. The
# previous selections are restored afterwards (text content only).

text="$(date +'%a, %b %d, %Y, %H:%M')"

had_clipboard=false
if saved_clipboard="$(xclip -o -selection clipboard 2>/dev/null)"; then
    had_clipboard=true
fi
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
if $had_clipboard; then
    printf '%s' "$saved_clipboard" | xclip -i -selection clipboard
fi
if $had_primary; then
    printf '%s' "$saved_primary" | xclip -i -selection primary
fi
