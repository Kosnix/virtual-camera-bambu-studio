#!/bin/bash
# Installs or updates Virtual Camera Bambu Studio on macOS and Linux, adds a shortcut and starts it.
# Your history and access code are kept.
set -euo pipefail
URL=https://github.com/Kosnix/virtual-camera-bambu-studio/archive/refs/heads/main.tar.gz
NAME="Virtual Camera Bambu Studio"

main() {
  if [ "$(uname)" = Darwin ]; then
    dir="$HOME/Library/Application Support/SuiviBambu"
    # /usr/bin/python3 is only a stub until Apple's command line tools are installed
    if xcode-select -p >/dev/null 2>&1; then python=/usr/bin/python3; else python=$(command -v python3 || true); [ "$python" = /usr/bin/python3 ] && python=; fi
    hint="xcode-select --install"
  else
    dir="$HOME/.local/share/SuiviBambu"
    python=$(command -v python3 || true)
    hint="sudo apt install python3   (or your distribution's equivalent)"
  fi
  if [ -z "$python" ] || ! "$python" -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
    echo "Python 3.9 or later is needed. Install it, then run this again:"; echo "  $hint"; exit 1
  fi

  echo "Installing in $dir"
  tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
  curl -fsSL "$URL" | tar -xz -C "$tmp" --strip-components 1
  mkdir -p "$dir"
  cp "$tmp"/suivi.py "$tmp"/page.html "$tmp"/langues.json "$tmp"/printer.cer "$dir"/

  if [ "$(uname)" = Darwin ]; then
    shortcut="$HOME/Desktop/$NAME.command"
    printf '#!/bin/zsh\n%q %q || read -k 1 "?Press any key to close."\n' "$python" "$dir/suivi.py" > "$shortcut"
    chmod +x "$shortcut"
  else
    shortcut="$HOME/.local/share/applications/virtual-camera-bambu-studio.desktop"
    mkdir -p "$(dirname "$shortcut")"
    printf '[Desktop Entry]\nType=Application\nName=%s\nExec="%s" "%s"\nTerminal=true\nCategories=Graphics;\n' "$NAME" "$python" "$dir/suivi.py" > "$shortcut"
  fi
  echo "Shortcut: $shortcut"
  [ -n "${NO_START:-}" ] || "$python" "$dir/suivi.py" < /dev/tty
}
main  # last line: a download cut halfway runs nothing
