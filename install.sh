#!/usr/bin/env bash
set -euo pipefail

if ! grep -qi microsoft /proc/version 2>/dev/null; then
  echo "This installer is intended for Codex CLI running inside WSL2." >&2
  exit 1
fi

if ! command -v powershell.exe >/dev/null 2>&1; then
  echo "powershell.exe was not found on PATH. Start this from a WSL shell with Windows interop enabled." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="${CODEX_NOTIFY_INSTALL_DIR:-$HOME/.codex/notify-windows-toast}"
CODEX_CONFIG="${CODEX_HOME:-$HOME/.codex}/config.toml"

mkdir -p "$INSTALL_DIR/assets" "$(dirname "$CODEX_CONFIG")"
cp "$SCRIPT_DIR/notify_windows_toast.py" "$INSTALL_DIR/notify_windows_toast.py"
cp "$SCRIPT_DIR/assets/codex-ai-sketch-logo.png" "$INSTALL_DIR/assets/codex-ai-sketch-logo.png"
chmod +x "$INSTALL_DIR/notify_windows_toast.py"

echo "Checking BurntToast in Windows PowerShell..."
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command \
  "if (-not (Get-Module -ListAvailable -Name BurntToast)) { Set-PSRepository -Name PSGallery -InstallationPolicy Trusted; Install-Module BurntToast -Scope CurrentUser -Force -AllowClobber }; Import-Module BurntToast" >/dev/null

python3 - "$CODEX_CONFIG" "$INSTALL_DIR/notify_windows_toast.py" <<'PY'
from pathlib import Path
import sys

config_path = Path(sys.argv[1])
script_path = Path(sys.argv[2])
notify_line = f'notify = ["python3", "{script_path}"]'

if config_path.exists():
    lines = config_path.read_text().splitlines()
else:
    lines = []

out = []
in_root = True
for line in lines:
    stripped = line.strip()
    if stripped.startswith("[") and stripped.endswith("]"):
        in_root = False
        out.append(line)
        continue
    if in_root and stripped.startswith("notify ="):
        continue
    if not in_root and stripped.startswith("notify ="):
        continue
    out.append(line)

insert_at = 0
while insert_at < len(out) and (
    not out[insert_at].strip() or out[insert_at].lstrip().startswith("#")
):
    insert_at += 1
while insert_at < len(out) and out[insert_at].strip() and not out[insert_at].lstrip().startswith("["):
    if out[insert_at].lstrip().startswith("#"):
        break
    insert_at += 1

prefix = out[:insert_at]
suffix = out[insert_at:]

if prefix and prefix[-1].strip():
    prefix.append("")
prefix.append(notify_line)
if suffix and suffix[0].strip():
    prefix.append("")

out = prefix + suffix

config_path.write_text("\n".join(out) + "\n")
PY

echo "Installed notifier to: $INSTALL_DIR"
echo "Updated Codex config: $CODEX_CONFIG"
echo "Testing notification..."
python3 "$INSTALL_DIR/notify_windows_toast.py" --test
echo "Done. Restart Codex CLI so it reloads config.toml."
