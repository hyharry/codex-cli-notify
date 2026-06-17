#!/usr/bin/env python3
import json
from pathlib import Path
import subprocess
import sys

def main():
    if len(sys.argv) < 2:
        return 0

    try:
        event = json.loads(sys.argv[1])
    except Exception:
        return 0

    if event.get("type") != "agent-turn-complete":
        return 0

    msg = (
        event.get("last-assistant-message")
        or event.get("last_assistant_message")
        or "Turn complete"
    )

    msg = msg.replace("\n", " ")[:180]
    banner_path = Path(__file__).resolve().parent / "assets" / "codex-ai-banner.png"
    banner_arg = str(banner_path)

    try:
        converted = subprocess.run(
            ["wslpath", "-w", banner_arg],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        banner_arg = converted.stdout.strip() or banner_arg
    except Exception:
        pass

    ps = r"""
Import-Module BurntToast
New-BurntToastNotification -Text 'Codex finished one turn', $args[0] -HeroImage $args[1]
"""

    subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            ps,
            msg,
            banner_arg,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    return 0

if __name__ == "__main__":
    raise SystemExit(main())
