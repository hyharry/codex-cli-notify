#!/usr/bin/env python3
import base64
import json
import os
from pathlib import Path
import subprocess
import sys

TITLE = "Codex"
APPROVAL_TITLE = "Codex appr"
LOGO_FILE = "codex-ai-sketch-logo.png"
DEFAULT_COMPLETE_MESSAGE = "Turn complete"
DEFAULT_APPROVAL_MESSAGE = "Permission request from Codex CLI."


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


def compact_text(value, limit):
    text = str(value).replace("\n", " ").strip()
    return text[:limit]


def is_approval_event(event_type, event):
    lowered = (event_type or "").lower()
    if any(token in lowered for token in ("approval", "permission", "escalat")):
        return True

    if event.get("sandbox_permissions") == "require_escalated":
        return True

    if event.get("justification"):
        return True

    return False


def build_notification_message(event):
    event_type = str(event.get("type") or "")
    if event_type == "agent-turn-complete":
        return compact_text(
            event.get("last-assistant-message")
            or event.get("last_assistant_message")
            or DEFAULT_COMPLETE_MESSAGE,
            180,
        )

    if is_approval_event(event_type, event):
        command = event.get("cmd") or event.get("command") or event.get("tool_name")
        justification = event.get("justification") or event.get("reason") or event.get("message")
        details = justification or command or DEFAULT_APPROVAL_MESSAGE
        prefix = "Permission request"
        if command and justification:
            details = f"{justification} Command: {command}"
        return compact_text(f"{prefix}: {details}", 180)

    generic = (
        event.get("message")
        or event.get("title")
        or event.get("detail")
        or event.get("summary")
    )
    if generic:
        return compact_text(generic, 180)

    return ""


def build_notification_title(event):
    event_type = str(event.get("type") or "")
    base_title = APPROVAL_TITLE if is_approval_event(event_type, event) else TITLE
    project, branch = get_session_labels()
    title_parts = [base_title]
    if project:
        title_parts.append(f"[{project}]")
    if branch:
        title_parts.append(f"[{branch}]")
    return " ".join(title_parts)


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--test":
        event = {
            "type": "agent-turn-complete",
            "last-assistant-message": "Test notification from Codex CLI on WSL2.",
        }
    elif len(sys.argv) >= 2 and sys.argv[1] == "--test-approval":
        event = {
            "type": "permission-request",
            "justification": "Allow Windows PowerShell to verify the notifier.",
            "command": "python3 notify_windows_toast.py --test",
            "sandbox_permissions": "require_escalated",
        }
    elif len(sys.argv) >= 2:
        try:
            event = json.loads(sys.argv[1])
        except Exception:
            return 0
    else:
        return 0

    msg = build_notification_message(event)
    if not msg:
        return 0
    title = build_notification_title(event)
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
