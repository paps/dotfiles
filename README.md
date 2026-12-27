Martin's dotfiles
=================

My Debian dotfiles, mostly intended for laptops (and in particular for Asahi macbooks at the time of writing).

### Quick setup via curl for debian/ubuntu remote hosts

* Minimal: `curl -fsSL "https://raw.githubusercontent.com/paps/dotfiles/refs/heads/master/setup-via-curl/minimal.sh?$(date +%s)" | bash`
* Minimal + RoyComputing dev workspace: `curl -fsSL "https://raw.githubusercontent.com/paps/dotfiles/refs/heads/master/setup-via-curl/roy-workspace.sh?$(date +%s)" | bash`

Commands use `?$(date +%s)` to bypass GitHub's CDN cache. Quick setup installs should be easily upgradable to full dotfiles later by following the [manual setup below](#suggested-initial-setup-procedure).

### Deskptop shortcuts

Once everything is configured correctly, these shortcuts are available:

Sound

* `Ctrl-Alt-[` to lower sound volume
* `Ctrl-Alt-]` to increase sound volume
* `Ctrl-Alt-\` to mute/unmute sound
* `WheelUp`/`WheelDown` with the cursor positionned at the top pixel row to lower/increase sound volume

Apps

* `Ctrl-Alt-y` to open calculator
* `Ctrl-Alt-s` to take a screenshot
* `Ctrl-Alt-t` to spawn a terminal

Desktop environment

* `Alt-F1` to open the window switcher
* `Alt-F2` to open rofi (app launcher)
* `Alt-F3` to open the Openbox menu
* `Ctrl-Alt-l` to lock

Window management

* `F10` to maximize/unmaximize the focused window
* `Alt-Space` to open the window contextual menu
* To go from one desktop to another:
	* `Ctrl-Alt-HorizontalWheelLeft`/`Ctrl-Alt-HorizontalWheelRight` or
	* `Ctrl-Alt-Left`/`Ctrl-Alt-Right` or
	* `Ctrl-Alt-j`/`Ctrl-Alt-k`

Tiling

* `Ctrl-Alt-Home` or `Ctrl-Alt-MousePrev`: vertical split, left side
* `Ctrl-Alt-End` or `Ctrl-Alt-MouseNext`: vertical split, right side
* `Ctrl-Alt-PageUp`: horizontal split, top side
* `Ctrl-Alt-PageDown`: horizontal split, bottom side

Text editing

* `Ctrl-Alt-f` to open the clipboard menu
* `Ctrl-Alt-g` to switch input method (e.g. EN/CN)
* `Ctrl-.` to insert an emoji (input field)
* `Super-H`/`Super-J`/`Super-K`/`Super-L` can be used instead of arrow keys
* `Ctrl-Alt-1` to insert current date and time
* `Ctrl-Alt-2` to paste the primary selection (like middle click)
* `Ctrl-Alt-3` to paste the clipboard as plain text (also strips the clipboard's formatting)
* `Ctrl-Alt-4` to upload the clipboard image to `/tmp` on the server of the focused ssh/mosh terminal and paste its path

### Installing from netinst (i.e. not Asahi)

Debian testing netinst from http://cdimage.debian.org/cdimage/weekly-builds/ (or even better, take one that includes non-free firmware: http://cdimage.debian.org/cdimage/unofficial/non-free/cd-including-firmware/weekly-builds/amd64/iso-cd/)

Easiest way to make a bootable usb disk: `sudo umount [...]` then `sudo cp debian.iso /dev/sdX`

Install settings: full disk encryption, no root password, user `paps` in sudoers, `en_US.utf8` locale, `American English` keyboard, no additionnal packages except `Standard system utilities`and optionally `SSH server` and `Laptop` (if available).

### Suggested initial setup procedure

* `sudo apt install neovim`
* `sudo nvim /etc/apt/sources.list`
  * `deb http://deb.debian.org/debian sid main contrib non-free non-free-firmware`
  * `deb http://deb.debian.org/debian experimental main contrib non-free non-free-firmware`
* `sudo apt update`
* `sudo apt dist-upgrade`
* `sudo apt install xinit openbox alacritty`
* `exec startx`
* `sudo apt install htop chromium firefox geany`
* `cd ~ ; rm -fr Videos Pictures Music Documents Desktop Public Templates`
* `sudo rm /etc/fonts/conf.d/70-no-bitmaps.conf` (allows bitmap fonts in the standard font list)

### Packages

* Install base packages: `ripgrep bc psmisc htop xauth git zsh tmux tree curl inotify-tools trash-cli wget dnsutils apache2-utils p7zip-full unrar tig pv pydf nmap whiptail obconf firefox suckless-tools feh numlockx conky-all x11-xserver-utils acpi acpid alsa-utils stalonetray fontconfig gitk lazygit libx11-dev build-essential xclip python3 python-is-python3 libdatetime-perl zenity thunar thunar-volman thunar-archive-plugin thunar-media-tags-plugin thunar-gtkhash file-roller unar arj lhasa lzip lzop ncompress rzip unace unalz libnotify-bin ssh-askpass evince zip unzip cmake xdotool pavucontrol rsync network-manager network-manager-gnome e2fsprogs logsave arandr dbus-x11 apt-transport-https ca-certificates gnupg2 software-properties-common ibus-libpinyin lemonbar rofi xss-lock xsecurelock polybar mosh file`
* Install fonts: `xfonts-terminus fonts-croscore ttf-mscorefonts-installer fonts-inter fonts-inter-variable fonts-hack fonts-open-sans fonts-material-design-icons-iconfont fonts-font-awesome fonts-weather-icons fonts-jetbrains-mono fonts-noto fonts-noto-color-emoji fonts-dejavu fonts-mona fonts-inconsolata fonts-nerd-symbols`
* Install themes: `mate-themes gtk2-engines greybird-gtk-theme elementary-xfce-icon-theme`
* Install utilities: `parcellite gnome-screenshot peek gpicview ansible scrot vlc mplayer gparted transmission-remote-gtk gimp gsimplecal qalculate geany gh`
* Recommended: `intel-microcode amd64-microcode firmware-linux` (other firmware packages might be necessary)
* Remove: `notification-daemon xsel`

### SSH key

* `ssh-keygen -t rsa -C "paps@[machine_name]"` (default location, strong passphrase)
* Add key to GitHub: https://github.com/settings/ssh
* (Now is a good time to remove old keys from GitHub.)

**Deploying the new SSH key**

First of all, make sure all keys stored on GitHub are still valid and that each one corresponds to a known, live, accessible, owned device. Beware of keys added by tools (e.g. CircleCI) — these MUST be moved to a [GitHub machine user](https://docs.github.com/en/developers/overview/managing-deploy-keys#machine-users), we don't want to give tools access to all our machines.

Then, proceed by SSHing into all relevant managed machines and execute `curl 'https://github.com/paps.keys' > ~/.ssh/authorized_keys && cat ~/.ssh/authorized_keys` on each. (The `cat` command is added to visually confirm we're not losing access to the machine by mistake.)

### SSH server (if present)

**Important:** Set `PasswordAuthentication` to `no` in `/etc/ssh/sshd_config`.

### Install the dotfiles

* `git clone git@github.com:paps/dotfiles.git`
* `cd dotfiles`
* Create all the required links: `./setup.sh [absolute-path-to-dotfiles]`

### Shell

* `whereis zsh`
* `chsh -s [absolute-path-to-shell]`

### Neovim

* Set Neovim as the "default editor": `sudo update-alternatives --config editor` then select nvim

### Solaar

If using a wireless device of the "Logitech unifying" type, it's a good idea to install `solaar`, at least to be aware of the device battery level.

Run `sudo apt install solaar`.

`solaar` is automatically started by openbox's `autostart.sh` when it is detected as installed.

### Node & NPM

If needed, install Node from a Nodesource Debian distribution: https://github.com/nodesource/distributions

Great to have globally: `sudo npm install -g jsonlint typescript uglify-js http-server eslint neovim phantombuster-sdk`

After having installed TypeScript, for completion support, do this: `cd ~/.vim/bundle/nvim-typescript ; ./install.sh`

If you want to have a Node binary from Nodesource of a lower version than what's available in the Debian unstable repos, use pinning, e.g. edit `/etc/apt/preferences.d/99priority-to-nodesource` with this:

```
Package: *
Pin: origin deb.nodesource.com
Pin-Priority: 1001
```

### Local binaries

Add local binaries in `~/.paps/bin` (it's in $PATH).

### Firefox

* Install Bitwarden: https://bitwarden.com/download/
* Bitwarden configuration (most defaults are fine except these):
	* Set "Clear clipboard" to 5 minutes
	* Don't show cards on tag page
	* Don't show identities on tab page
	* Disable context menu otions
* Synchronize Firefox
* Go into the default profile folder `~/.mozilla/firefox/XXXX.default-release` then:
	* `mkdir chrome`
	* `ln -s ~/.paps/firefox/userChrome.css chrome/`
	* `ln -s ~/.paps/firefox/userContent.css chrome/`
	* `ln -s ~/.paps/firefox/user.js .`
	* Firefox needs to be restarted for these to be taken into account
* In "customize mode", remove URL bar spacers, enable Solarized fox theme, etc
	* Select compact density (this is only possible after applying `user.js`)
* Stylus configuration:
	* Go to options and enable `Sync to cloud` with personal Google Drive
* uBlock configuration:
	* In the "Settings" tab:
		* Tick "Enable cloud storage support"
		* Untick "Make use of context menu where appropriate"
	* In the "Filter lists" tab:
		* Set the machine's name (top-right cogwheel)
		* Pull the lists from cloud storage

### Configure openbox & conky

I will continue having a single machine in the future, so there is reference file to copy anymore. What is versioned is my current configuration and that's it.

### Desktop notifications

* `apt install xfce4-notifyd`
* `xfce4-notifyd-config`
	* Theme: Default
	* Default position: Bottom right
	* Disappear after: 10s
	* Opacity: 100%

### Startup script

**As root:** Edit `~/.paps/scripts/root-boot.sh` as needed, then run `sudo crontab -e` and add this line `@reboot sleep 5 && /home/paps/.paps/scripts/root-boot.sh` (assuming `paps` is the current user) (a sleep is added as a cheap workaround to wait for most things to be ready, daemons to be loaded, etc).

Note: when using a home directory encrypted with fscrypt, this file needs to be moved outside of the home directory (because it will be run before the user logs in, therefore before home directory decryption).

### Locales

`sudo dpkg-reconfigure locales`, add `en_IE.UTF-8`, `en_US.UTF-8` and `fr_FR.UTF-8` if not present, **make sure the default locale is `en_IE.UTF-8`**.

`en_IE.ut8` is set as default because we want English language non-American date formats (i.e. dd/mm/yyyy) and don't mind the other European-side conventions (24-hour clock, Monday week starts, A4 paper, metric, etc). `en_GB` is **not** chosen because we prefer EUR as default currency over GBP.

`en_US.UTF-8` is kept because many programs assume it is present on the system by default.

`fr_FR.UTF-8` is kept because as a French language speaker it could come handy sometimes.

### Timezone

Use `sudo dpkg-reconfigure tzdata` to change timezone.

### Accurate clock

```
sudo apt install systemd-timesyncd
sudo systemctl enable systemd-timesyncd
sudo systemctl start systemd-timesyncd
```

### Select default browser

* `sudo update-alternatives --config x-www-browser` and select Firefox
* `xdg-settings set default-web-browser firefox.desktop`

### Select default terminal

* `sudo update-alternatives --config x-terminal-emulator` and select Alacritty or Ghostty.

(At the time of writing, Ghostty is installed via the onliner found at https://github.com/mkasberg/ghostty-ubuntu)

### IBus input methods

By default ibus-daemon comes with `Super-Space` as a shortcut to switch between input methods (e.g. between EN and CN). This doesn't work because it conflicts with the xmodmap settings.

To fix, go into IBus preferences, and changes the "Next input method" setting to `<Control><Alt>g`.

In the Emoji tab, change the keyboard shortcut to `<Control>period`.

For Chinese input support:
* Add the Intelligent Pinyin input method
* Change Simplified to Traditional
* Change number of candidates to 6, and orientation to Vertical
* Enable dynamic adjustment of candidates order
* Sort candidates by frequency
* Important: in the Pinyin mode tab, enable Cloud Input with Baidu source

### Obsidian

Get it from https://obsidian.md/ (Asahi: get the AppImage because they don't have an ARM deb). Once installed, enable sync.

**Important:** in the settings, go to 'Sync' and check all the boxes (sync files of all types, sync all configuration), and then restart Obsidian.

Other settings to change in 'Appearance': do use 'Native menus', do use 'Native frame'. And in 'Editor': add 'French (France)' to the spellchecker.

### Network, DNS, Tailscale

First of all, replace the contents of `/etc/NetworkManager/NetworkManager.conf` with this:
```
[main]
plugins=ifupdown,keyfile

# Do not handle DNS, in particular:
#  - do not update /etc/resolv.conf or others with servers received via DHCP,
#  - and do not influence the config/behavior of any local DNS server daemon that might be present (in our case, systemd-resolved)
dns=none
# And just to make sure: don't send DNS information to systemd-resolved
# (i.e. leave it alone with its own config, meaning the managed gateway (e.g. Cloudflare) we provide)
systemd-resolved=false

[ifupdown]
# Make NetworkManager manage interfaces, including wired
managed=true
```

Then install `systemd-resolved` and configure `/etc/systemd/resolved.conf` with the following (replace `ENDPOINT` with the unique Cloudflare Gateway location name):
```
[Resolve]
# Cloudflare Gateway DoT endpoints. IPs to Cloudflare's edge, #hostname selects the config's policies.
# IPv4 first so IPv4-only networks don't time out on AAAA before falling through.
# The raw IPs were obtained with `dig +short ENDPOINT.cloudflare-gateway.com A` and
# `dig +short ENDPOINT.cloudflare-gateway.com AAAA`.
DNS=162.159.36.5#ENDPOINT.cloudflare-gateway.com
DNS=162.159.36.20#ENDPOINT.cloudflare-gateway.com
DNS=2606:4700:5c::a29f:2e07#ENDPOINT.cloudflare-gateway.com
DNS=2606:4700:54::a29f:2407#ENDPOINT.cloudflare-gateway.com

# empty: disables systemd's built-in public resolvers, which would silently bypass our Cloudflare Gateway if the above fail
FallbackDNS=

# Route all DNS queries here (meaning, the DNS server set above) rather than to per-link DNS.
# Per-link DNS typically happens when we receive a DNS server via DHCP. This should not happen because we have disabled
# that behavior in /etc/NetworkManager/NetworkManager.conf, but let's keep this setting here anyway.
#
# (This setting only applies when no more specific domain is set. Tailscale is configured not to touch
# systemd-resolved (--accept-dns=false, see below), so everything goes to the Gateway.)
Domains=~.

# strict TLS, fail rather than fall back to plaintext
DNSOverTLS=yes

# Cloudflare Gateway already validates upstream, local validation would fights its 0.0.0.0 block responses
DNSSEC=no

# no local peer-to-peer name resolution (an old Microsoft-related protocol that's being phased out)
LLMNR=no
```

Then run `sudo systemctl restart systemd-resolved` to have the configuration take effect.

Then make sure the NetworkManager service is enabled (which is apparently not the case on Debian by default?): run `sudo systemctl enable NetworkManager` (and `sudo systemctl start NetworkManager` the first time). In any case, after the config change, make sure the service is restarted.

To observe the current DNS configuration, simply run `resolvectl`.

**Tailscale**

Make sure Tailscale's "Global nameservers" / "Override DNS servers" setting is disabled (from the account's main admin panel), otherwise it will mess with / compete with the DNS configuration set above.

Also run `sudo tailscale set --accept-dns=false`. This setting is saved and survives reboots. When an exit node is on (e.g. Mullvad), Tailscale otherwise gives `tailscale0` a catch-all DNS route (`~.`). systemd-resolved then sends each query to both Tailscale and the Gateway and uses whichever answer arrives first, so blocked domains sometimes resolve. Tailscale's encrypted-DNS support only covers a few built-in providers, and Cloudflare Gateway isn't one of them, so Tailscale can't be pointed at the Gateway either.

MagicDNS stays enabled for the tailnet, so other devices are unaffected. On this machine, tailnet names are resolved through Cloudflare Gateway DNS policies with the **Override** action, one per name: `device.tailnet-name.ts.net` → its Tailscale IP (`tailscale ip -4 device`). Full names are needed, because short names like `device` no longer resolve. HTTPS from `tailscale serve` still validates, because its certificate is for that full name.

To manage Tailscale without `sudo`, make your current user the Tailscale operator:

```bash
sudo tailscale set --operator="$USER"
```

**Easy DNS cache flushing**

Add this policy in `/etc/polkit-1/rules.d/49-resolved-flush-cache.rules` (it's a new file) to enable cache flushing as a non-root user (assuming `paps` is the user name):
```
polkit.addRule(function(action, subject) {
	if (action.id == "org.freedesktop.resolve1.flush-caches" &&
		subject.user == "paps") {
		return polkit.Result.YES;
	}
});
```

Run `resolvectl flush-caches` to clear the local systemd-resolved DNS cache. But a better alternative is to use the dedicated Openbox menu entry!

**Firefox**

`firefox/user.js` contains settings that prevent Firefox from using its own DNS cache and its own DoH. It will use our local systemd-resolved server instead, which maintains its own cache and exclusively uses DoT, so equivalent, basically. The benefit of this approach is that we control cache flushing from one single place (`resolvectl flush-caches`) and its effective for the browser as well.

**Chromium**

Chromium can be quite aggressive in using its own DNS mechanism. Run this:

```bash
sudo mkdir -p /etc/chromium/policies/managed
sudo tee /etc/chromium/policies/managed/system-dns.json >/dev/null <<'EOF'
{
  "DnsOverHttpsMode": "off",
  "BuiltInDnsClientEnabled": false
}
EOF
```

And then go into `chrome://policy/` and click 'Reload policies'.

**Switching off the DNS setup**

In some cases (such as wifi portals), it might be necessary to disable this great DNS setup:
1. Comment out `dns=none` and `systemd-resolved=false` in `/etc/NetworkManager/NetworkManager.conf`
2. Comment out everything in `/etc/systemd/resolved.conf` (`Cache=no` could also be added)
3. Restart systemd-resolved: `sudo service systemd-resolved restart`
4. Restart NetworkManager: `sudo service NetworkManager restart`

To go back to using the DNS setup, do the reverse.

### Eternal Terminal (ET) client

[Eternal Terminal](https://github.com/MisterTea/EternalTerminal#using) keeps a remote shell connected across network changes, e.g. when switching from wifi to a phone hotspot.

On Debian sid (amd64 or arm64), add [ET's Debian repository](https://github.com/MisterTea/EternalTerminal#debian) once. Use `forky` because upstream doesn't publish a `sid` suite.

```bash
sudo curl -fsSL https://raw.githubusercontent.com/MisterTea/debian-et/master/et.gpg -o /etc/apt/keyrings/et.gpg
echo 'deb [signed-by=/etc/apt/keyrings/et.gpg] https://mistertea.github.io/debian-et/debian-source/ forky main' | sudo tee /etc/apt/sources.list.d/et.list
sudo apt update
```

The package also starts a local server during installation, so on a laptop used only as a client, stop the server and disable it at boot:

```bash
sudo apt install et
sudo systemctl disable --now et
```

### Bluetooth

Install `bluetooth bluez-firmware blueman` and restart. `blueman-applet` will be automatically run on session start by `openbox/autostart.sh`.

**"Fixing" bluetooth on Asahi (sometimes needed after a sleep-wake cycle as of September 2026):**

`scripts/attempt-asahi-bluetooth-fix.sh` is a GPT-6-astra-high generated script that attempts a recovery by completely reloading the driver. It worked at least once! ;)

### Mouse acceleration

Before `libinput` existed, the `xset m` command found in `x/input-config.sh` had an effect. Now, as I understand it, it's a no-op.

To disable mouse acceleration for standard mice (i.e. not touchpads), copy `x/configs/40-mouse.conf` to `/etc/X11/xorg.conf.d/`.

### Asahi touchpad

Copy `x/configs/30-asahi-touchpad.conf` to `/etc/X11/xorg.conf.d/`.


### Laptop screen backlight and keyboard light control

* Install `brightnessctl brightness-udev`
* Run `sudo usermod -a -G video paps` (assuming `paps` is the current user)
* Run `sudo usermod -a -G input paps` (assuming `paps` is the current user)
* Logout/login as a group membership was changed
* Screen backlight and keyboard light controls should now be working

### High DPI

* `touch ~/.paps/x/dpi144` then restart X for 50% more pixels
* `touch ~/.paps/x/dpi168` then restart X for 75% more pixels (good for 16" M2 Macbook)
* `touch ~/.paps/x/dpi192` then restart X for 100% more pixels

The `xsession` defines a `$dpi` variable according to the precense of this file, which is then passed to `Xresources`.

### Apple keyboards

* Respect standard layout: `# echo 0 > /sys/module/hid_apple/parameters/iso_layout`
* Have ctrl & alt were it's expected: `# echo 1 > /sys/module/hid_apple/parameters/swap_opt_cmd`
* F keys are F keys: `# echo 2 > /sys/module/hid_apple/parameters/fnmode`

If such a keyboard is present at boot (e.g. it's not a bluetooth keyboard), these options should already be set by `scripts/root-boot.sh` — no intervention required, provided the script is correctly launched by cron on @reboot.

### Linux kernel config

Add the following lines to `/etc/sysctl.conf`:
```
# --- Personal dotfiles settings below ---
# Debian's default of 8192 is easily hit, we want to be able to watch more files
fs.inotify.max_user_watches=524288
# Much more aggresive TCP "link down" detection (~30s instead of 1+h)
net.ipv4.tcp_keepalive_time=10
net.ipv4.tcp_keepalive_intvl=10
net.ipv4.tcp_keepalive_probes=2
net.ipv4.tcp_retries2=6
```

### Notification of jack plugged in/plugged out

In `/etc/acpi/events/notify-jack` (this is a new file), put the following:
```
event=jack/.*
action=su paps -c 'bash /home/paps/.paps/openbox/publish-notification.sh "%%{r}%e"'
```
There are ways to make the daemon take this change into account, but a reboot should do the trick.

### Notification of AC adapter plugged in/plugged out

In `/etc/udev/rules.d/99-ac-adapter.rules` (this is a new file), put the following:
```
SUBSYSTEM=="power_supply", ATTR{type}=="Mains", ATTR{online}=="1", ACTION=="change", RUN+="/usr/bin/su paps -c 'bash /home/paps/.paps/openbox/publish-notification.sh %%{c}Plugged-in'"
SUBSYSTEM=="power_supply", ATTR{type}=="Mains", ATTR{online}=="0", ACTION=="change", RUN+="/usr/bin/su paps -c 'bash /home/paps/.paps/openbox/publish-notification.sh %%{c}Unplugged'"
```
There are ways to make the daemon take this change into account, but a reboot should do the trick. Note that `ATTR{type}=="Mains"` is a filter to better target the AC adapter, this will not work for all hardware types, but it does work for a 16" M2 MBP.

### Detection of keyboard hotplug for auto config

In `/etc/udev/rules.d/98-xmodmap-hotplug.rules` (this is a new file), put the following:
```
ACTION=="add|change", SUBSYSTEM=="input", ENV{ID_INPUT_KEYBOARD}=="1", RUN+="/usr/bin/su paps -c 'bash /home/paps/.paps/x/apply-input-config.sh'"
```
There are ways to make the daemon take this change into account, but a reboot should do the trick.

### Power button configuration

Run `sudo vim /etc/systemd/logind.conf` and do the following:
* Find `HandlePowerKey`, uncomment it and set it to `lock` - resulting line: `HandlePowerKey=lock` (thanks to `xss-lock` in `openbox/autostart.sh`, this has the correct intended effect of locking the laptop on key press)
* Find `HandlePowerKeyLongPress`, uncomment it and set it to `poweroff` - resulting line: `HandlePowerKeyLongPress=poweroff`

### Run a script on laptop suspend

Copy `systemd/before-suspend.service` to `/etc/systemd/system/`, then run `sudo systemctl daemon-reload`, then run `sudo systemctl enable before-suspend`.
