#!/usr/bin/env python3
"""Upload the clipboard image to the server of the focused terminal, paste its path.

Bound to Ctrl-Alt-4 in rc.xml. Steps:
1. Read the clipboard image. image/png is preferred when the source app offers it,
   otherwise the first image/* format offered is used as is (jpeg, webp...).
2. Find the ssh, mosh-client or et process running under the focused window (e.g. an
   alacritty window running zsh running ssh). Its command line gives the
   destination and the ssh options needed to reach it (port, user, identity...).
3. Send the image over ssh to a new `mktemp /tmp/clip-XXXXXX.<ext>` file there.
   An open ssh session's ControlMaster socket (see ssh/config) makes this
   instant. For mosh and ET, ssh opens a fresh connection if needed.
   BatchMode is on since there is no terminal to answer a password prompt.
4. Put the remote path in the CLIPBOARD and PRIMARY selections and send
   Shift+Insert to paste it (see c-a-1-write-time-and-date.sh for why), unless
   the focus moved to another window in the meantime. PRIMARY is restored after.

The mouse pointer is grabbed during the upload so that the cursor theme's busy
spinner shows everywhere; clicks do nothing until it's done. Every outcome,
success or error, is reported with a 3 second notify-send notification.
"""

import ctypes
import getopt
import html
import os
import shlex
import subprocess
import time


APP_NAME = "Clipboard image upload"
SSH_TIMEOUT = 10  # seconds, for the whole upload, connection included
NOTIFICATION_MS = 3000
# Uploaded clips older than this are deleted from the host on each upload there.
CLIP_MAX_AGE_MINUTES = 7 * 24 * 60

# ssh(1) options taking a value, and the ones worth reusing for the upload.
# The rest (forwardings, -N, -f, -M, -O, -W...) would break or mess with it.
SSH_VALUE_OPTIONS = set("BbcDEeFIiJLlmOoPpQRSWw")
SSH_KEPT_VALUE_OPTIONS = set("BbcFiJlmoPpS")
SSH_KEPT_FLAGS = set("46C")

# mosh(1) options taking a value (when not given with `--option=value`).
MOSH_VALUE_OPTIONS = {"-p", "--port", "--client", "--server", "--ssh", "--predict",
                      "--bind-server", "--family", "--experimental-remote-ip"}

# ET 7.1: consume ET-only options too, so their values can't be mistaken for hosts.
ET_SHORT_OPTIONS = "u:r:j:k:D:W:F:o:p:l:c:txfNve:L:R:i:J:TMS:O:"
ET_LONG_OPTIONS = [
    "username=", "port=", "command=", "noexit", "terminal-path=", "tunnel=",
    "reversetunnel=", "jumphost=", "jport=", "jserverfifo=", "kill-other-sessions",
    "close-on-hangup", "disconnect-timeout=", "macserver", "verbose=", "keepalive=",
    "logdir=", "logtostdout", "silent", "no-terminal", "dynamic=", "stdio-forward=",
    "no-pty", "ctl", "ctl-socket=", "forward-ssh-agent", "ssh-socket=", "ssh-config=",
    "no-ssh-config", "telemetry", "name=", "no-persist", "attach=", "serverfifo=",
    "ssh-option=",
]

# Clipboard image MIME subtypes whose usual file extension differs.
EXTENSIONS = {"jpeg": "jpg", "svg+xml": "svg", "vnd.microsoft.icon": "ico", "x-icon": "ico"}


class Failure(Exception):
    def __init__(self, summary, body=""):
        super().__init__(summary)
        self.summary = summary
        self.body = body


class Session:
    def __init__(self, kind, destination, options):
        self.kind = kind
        self.destination = destination
        self.options = options

    def __str__(self):
        return f"{self.destination} ({self.kind})"


def notify(summary, body, error=False):
    icon = "dialog-error" if error else "image-x-generic"
    command = ["notify-send", f"--app-name={APP_NAME}", f"--icon={icon}",
               f"--expire-time={NOTIFICATION_MS}", summary]
    if body:
        command.append(html.escape(body))
    try:
        subprocess.run(command, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def run(command, **kwargs):
    kwargs.setdefault("capture_output", True)
    kwargs.setdefault("timeout", 10)
    return subprocess.run(command, **kwargs)


def human_size(size):
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return f"{size:.0f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


# Clipboard

def clipboard_image():
    """Return (MIME type, bytes) of the clipboard image."""
    result = run(["xclip", "-o", "-selection", "clipboard", "-t", "TARGETS"])
    targets = result.stdout.decode(errors="replace").split() if result.returncode == 0 else []
    images = [target for target in targets if target.startswith("image/")]
    if not images:
        raise Failure("No image in the clipboard")
    mime = "image/png" if "image/png" in images else images[0]
    data = run(["xclip", "-o", "-selection", "clipboard", "-t", mime]).stdout
    if not data:
        raise Failure("Clipboard image is empty", f"The {mime} content of the clipboard is empty.")
    return mime, data


def extension(mime):
    subtype = mime.partition("/")[2].partition(";")[0].strip().lower()
    subtype = EXTENSIONS.get(subtype, subtype.removeprefix("x-"))
    return "".join(char for char in subtype if char.isalnum()) or "img"


def set_selection(selection, data):
    # xclip forks to serve the selection: no pipes for its output, or we'd wait forever.
    subprocess.run(["xclip", "-i", "-selection", selection], input=data,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10, check=True)


# Focused window and its SSH, mosh or ET session

def active_window():
    result = run(["xdotool", "getactivewindow"])
    if result.returncode != 0 or not result.stdout.strip():
        raise Failure("No focused window", "Focus the terminal connected to the server.")
    return result.stdout.decode().strip()


def window_pid(window):
    result = run(["xdotool", "getwindowpid", window])
    if result.returncode != 0 or not result.stdout.strip():
        raise Failure("Can't tell which program owns the focused window",
                      "The window has no _NET_WM_PID property.")
    return int(result.stdout)


def process_children():
    """Return {pid: [(child pid, child name)]} for all processes."""
    children = {}
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            with open(f"/proc/{entry}/stat") as file:
                stat = file.read()
        except OSError:
            continue
        # Format: pid (name) state ppid ...; the name itself may contain parentheses.
        name = stat[stat.index("(") + 1:stat.rindex(")")]
        ppid = int(stat[stat.rindex(")") + 2:].split()[1])
        children.setdefault(ppid, []).append((int(entry), name))
    return children


def take_ssh_options(words):
    """Parse the ssh options at the start of words. Return (kept options, words used)."""
    kept, used = [], 0
    while used < len(words):
        word = words[used]
        if not word.startswith("-") or word == "-" or word.startswith("--"):
            break
        used += 1
        for index, letter in enumerate(word[1:], start=1):
            if letter in SSH_VALUE_OPTIONS:
                value = word[index + 1:]
                if not value and used < len(words):
                    value = words[used]
                    used += 1
                if letter in SSH_KEPT_VALUE_OPTIONS:
                    kept += [f"-{letter}", value]
                break
            if letter in SSH_KEPT_FLAGS:
                kept.append(f"-{letter}")
    return kept, used


def parse_ssh(argv):
    """ssh [options] destination [options] [command] -> Session, or None."""
    args, options, destination, index = argv[1:], [], None, 0
    while index < len(args):
        kept, used = take_ssh_options(args[index:])
        options += kept
        index += used
        if index >= len(args):
            break
        if args[index] == "--":
            if destination is None and index + 1 < len(args):
                destination = args[index + 1]
            break
        if destination is not None:
            break  # the remote command starts here
        destination = args[index]
        index += 1
    return Session("ssh", destination, options) if destination else None


def parse_mosh(argv):
    """Parse a running mosh-client's command line -> Session, or None.

    The mosh wrapper execs mosh-client with argv[1] set to
    "-# <mosh's own arguments joined with spaces> |", e.g.
    "-# --ssh=ssh -p 2222 agent@host |", so --ssh's value is split into words.
    """
    if len(argv) < 2 or not argv[1].startswith("-#"):
        return None
    words = argv[1][2:].strip().removesuffix("|").split()
    options, index = [], 0
    while index < len(words):
        word = words[index]
        if word == "--":
            index += 1
            break
        if not word.startswith("-"):
            break
        name, has_value, value = word.partition("=")
        index += 1
        if name == "--ssh":
            if not has_value and index < len(words):
                value = words[index]
                index += 1
            # The --ssh command's options were split into the following words.
            extra = value.split()[1:]
            kept, used = take_ssh_options(extra + words[index:])
            options += kept
            index += max(0, used - len(extra))
        elif name in MOSH_VALUE_OPTIONS and not has_value:
            index += 1
    destination = words[index] if index < len(words) else None
    return Session("mosh", destination, options) if destination else None


def parse_et(argv):
    """ET 7.1: et [options] [user@]host[:etport] [command...] -> SSH upload target."""
    # getopt stops at the host. ET also accepts an explicit boolean for telemetry.
    words = ["--telemetry" if word in ("--telemetry=false", "--telemetry=true") else word
             for word in argv[1:]]
    try:
        flags, args = getopt.getopt(words, ET_SHORT_OPTIONS, ET_LONG_OPTIONS)
    except getopt.GetoptError as error:
        raise Failure("Can't determine the ET destination", str(error)) from error

    options, username, login, jump = [], None, None, None
    for flag, value in flags:
        if flag == "--attach":
            raise Failure("Can't upload to a reattached ET session",
                          "et --attach doesn't specify the SSH destination.")
        if flag in ("-u", "--username"):
            username = value
        elif flag == "-l":
            login = value
        elif flag in ("-j", "-J", "--jumphost"):
            jump = value
        elif flag == "--no-ssh-config":
            options += ["-F", "none"]
        elif flag in ("-F", "--ssh-config"):
            options += ["-F", value]
        elif flag in ("-o", "--ssh-option"):
            options += ["-o", value]
        elif flag in ("-p", "-i", "-c"):
            options += [flag, value]

    if not args:
        return None
    # Both :port and --port select etserver. Only -p selects the SSH port.
    user, at, host = args[0].rpartition("@")
    port = None
    if host.startswith("["):
        host, close, suffix = host[1:].partition("]")
        if not close or (suffix and not suffix.startswith(":")):
            raise Failure("Can't determine the ET destination")
        if suffix:
            port = suffix[1:]
    elif host.count(":") in (1, 8) and "::" not in host:
        # A hostname/IPv4 or a full eight-group IPv6 address with a port.
        host, port = host.rsplit(":", 1)
    if not host or host.startswith("-") or (port is not None and not port.isdecimal()):
        raise Failure("Can't determine the ET destination")
    # ET gives -l priority over user@host, which in turn overrides -u.
    if login or (username and not at):
        options += ["-l", login or username]
    if jump:
        options += ["-J", jump]
    return Session("et", user + at + host, options)


def read_argv(pid):
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as file:
            return [arg.decode(errors="replace") for arg in file.read().split(b"\0")[:-1]]
    except OSError:
        return []


def find_session(window):
    """Find the SSH, mosh or ET session running in the window's process tree."""
    root = window_pid(window)
    children = process_children()
    found, queue = [], [root]
    while queue:
        for pid, name in children.get(queue.pop(), []):
            parser = {"ssh": parse_ssh, "mosh-client": parse_mosh, "et": parse_et}.get(name)
            if parser is None:
                queue.append(pid)
            else:
                # No need to look below: that would be ssh's ProxyCommand and such.
                session = parser(read_argv(pid))
                if session:
                    found.append(session)
    if not found:
        raise Failure("No SSH, mosh or ET session in the focused window",
                      "Focus the terminal connected to the server.")
    if len(found) > 1:
        raise Failure("Several SSH/mosh/ET sessions in the focused window",
                      "\n".join(str(session) for session in found))
    return found[0]


# Upload

def upload(session, data, ext):
    """Write data to a new /tmp file on the session's host.

    Also delete this user's old clips there. Return (path, number of clips deleted).
    """
    # The cleanup only runs once the new path is printed, and it can't fail the upload.
    # -delete before -print: only clips actually deleted are counted.
    script = (f'f=$(mktemp /tmp/clip-XXXXXX.{ext}) && cat > "$f" && printf "%s\\n" "$f" && '
              f'{{ find /tmp -maxdepth 1 -type f -name "clip-??????.*" -user "$(id -u)" '
              f'-mmin +{CLIP_MAX_AGE_MINUTES:g} -delete -print 2>/dev/null | wc -l; }}')
    command = ["ssh", "-T", "-o", "BatchMode=yes", *session.options, "--", session.destination, "sh -c " + shlex.quote(script)]
    try:
        result = run(command, input=data, timeout=SSH_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise Failure(f"Upload to {session} timed out", f"No answer after {SSH_TIMEOUT} s.")
    lines = result.stdout.decode(errors="replace").split()
    path = lines[0] if lines else ""
    deleted = int(lines[1]) if len(lines) > 1 and lines[1].isdigit() else 0
    if result.returncode != 0 or not path.startswith("/tmp/clip-"):
        errors = [line for line in result.stderr.decode(errors="replace").splitlines() if line.strip()]
        raise Failure(f"Upload to {session} failed",
                      errors[-1] if errors else f"ssh exited with status {result.returncode}.")
    return path, deleted


class BusyCursor:
    """Grab the pointer with the cursor theme's busy cursor, everywhere on screen.

    The X server drops the grab if this process dies, so it can't get stuck.
    Failing to grab (e.g. while another app holds the pointer) is not an error.
    """

    def __enter__(self):
        self.display = self.cursor = None
        self.grabbed = False
        try:
            self.x11 = ctypes.CDLL("libX11.so.6")
            xcursor = ctypes.CDLL("libXcursor.so.1")
        except OSError:
            return self
        x11 = self.x11
        x11.XOpenDisplay.restype = ctypes.c_void_p
        x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x11.XDefaultRootWindow.restype = ctypes.c_ulong
        x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        x11.XCreateFontCursor.restype = ctypes.c_ulong
        x11.XCreateFontCursor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        x11.XGrabPointer.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_uint,
                                     ctypes.c_int, ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong,
                                     ctypes.c_ulong]
        x11.XUngrabPointer.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        x11.XFreeCursor.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        x11.XFlush.argtypes = [ctypes.c_void_p]
        x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
        xcursor.XcursorLibraryLoadCursor.restype = ctypes.c_ulong
        xcursor.XcursorLibraryLoadCursor.argtypes = [ctypes.c_void_p, ctypes.c_char_p]

        self.display = x11.XOpenDisplay(None)
        if not self.display:
            return self
        # Themed (animated) cursor from Xcursor.theme/size, else the core X font's watch.
        for name in (b"watch", b"wait", b"left_ptr_watch"):
            self.cursor = xcursor.XcursorLibraryLoadCursor(self.display, name)
            if self.cursor:
                break
        else:
            self.cursor = x11.XCreateFontCursor(self.display, 150)  # XC_watch
        root = x11.XDefaultRootWindow(self.display)
        # No event mask, async modes, no confine window, CurrentTime; 0 is GrabSuccess.
        self.grabbed = x11.XGrabPointer(self.display, root, False, 0, 1, 1, 0, self.cursor, 0) == 0
        x11.XFlush(self.display)
        return self

    def __exit__(self, *exc_info):
        if self.display:
            if self.grabbed:
                self.x11.XUngrabPointer(self.display, 0)
            if self.cursor:
                self.x11.XFreeCursor(self.display, self.cursor)
            self.x11.XCloseDisplay(self.display)
        return False


# Paste

def paste(text, window):
    """Put text in CLIPBOARD and PRIMARY and paste it in window if still focused."""
    saved = run(["xclip", "-o", "-selection", "primary"])
    data = text.encode()
    set_selection("clipboard", data)
    set_selection("primary", data)
    if active_window() != window:
        return False
    run(["xdotool", "key", "--clearmodifiers", "shift+Insert"])
    # The target app fetches the selection asynchronously after getting the key
    # event, so give it a moment before restoring.
    time.sleep(0.5)
    if saved.returncode == 0:
        set_selection("primary", saved.stdout)
    return True


def main():
    try:
        window = active_window()
        mime, data = clipboard_image()
        session = find_session(window)
        ext = extension(mime)
        started = time.monotonic()
        with BusyCursor():
            path, deleted = upload(session, data, ext)
        elapsed = time.monotonic() - started
        pasted = paste(path, window)
    except Failure as failure:
        notify(failure.summary, failure.body, error=True)
        return 1
    except Exception as error:
        notify("Clipboard image upload crashed", f"{type(error).__name__}: {error}", error=True)
        raise
    lines = [path, f"{ext}, {human_size(len(data))}, {elapsed:.1f} s",
             "Pasted" if pasted else "Not pasted, the focus moved: the path is in the clipboard"]
    if deleted:
        lines.append(f"Deleted {deleted} old clip{'s' if deleted > 1 else ''}")
    notify(f"Image uploaded to {session}", "\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
