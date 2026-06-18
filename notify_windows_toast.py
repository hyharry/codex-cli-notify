#!/usr/bin/env python3
import base64
import json
import os
from pathlib import Path
import subprocess
import sys

TITLE = "Codex"
LOGO_FILE = "codex-ai-sketch-logo.png"


def run_git(args):
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=os.getcwd(),
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except Exception:
        return ""

    return result.stdout.strip()


def get_session_labels():
    project = ""
    branch = ""

    top_level = run_git(["rev-parse", "--show-toplevel"])
    if top_level:
        project = Path(top_level).name
        branch = run_git(["branch", "--show-current"])
    else:
        project = Path(os.getcwd()).resolve().name

    project = project.replace("\n", " ")[:80]
    branch = branch.replace("\n", " ")[:80]
    return project, branch


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--test":
        event = {
            "type": "agent-turn-complete",
            "last-assistant-message": "Test notification from Codex CLI on WSL2.",
        }
    elif len(sys.argv) >= 2:
        try:
            event = json.loads(sys.argv[1])
        except Exception:
            return 0
    else:
        return 0

    if event.get("type") != "agent-turn-complete":
        return 0

    msg = (
        event.get("last-assistant-message")
        or event.get("last_assistant_message")
        or "Turn complete"
    )

    msg = msg.replace("\n", " ")[:180]
    project, branch = get_session_labels()
    title_parts = [TITLE]
    if project:
        title_parts.append(f"[{project}]")
    if branch:
        title_parts.append(f"[{branch}]")
    title = " ".join(title_parts)
    logo_path = Path(__file__).resolve().parent / "assets" / LOGO_FILE
    logo_arg = str(logo_path)

    try:
        converted = subprocess.run(
            ["wslpath", "-w", logo_arg],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        logo_arg = converted.stdout.strip() or logo_arg
    except Exception:
        pass

    def ps_string(value):
        return "'" + value.replace("'", "''") + "'"

    ps = f"""
Import-Module BurntToast
$message = {ps_string(msg)}
$title = {ps_string(title)}
$sourceLogo = {ps_string(logo_arg)}
if ($sourceLogo -and (Test-Path -LiteralPath $sourceLogo)) {{
    $appLogo = Join-Path $env:TEMP {ps_string(LOGO_FILE)}
    Copy-Item -LiteralPath $sourceLogo -Destination $appLogo -Force
}} else {{
    $appLogo = $sourceLogo
}}
New-BurntToastNotification -Text @($title, $message) -AppLogo $appLogo
"""
    encoded_ps = base64.b64encode(ps.encode("utf-16le")).decode("ascii")

    subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-EncodedCommand",
            encoded_ps,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    return 0

if __name__ == "__main__":
    raise SystemExit(main())
