#!/usr/bin/env python3
"""Compare the installed skill version with the published VERSION on main."""
import json
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
URL = "https://raw.githubusercontent.com/MohammedAlsabih/muharrir/main/VERSION"

def main():
    result = {"installed": None, "published": None, "status": "unverified"}
    try:
        local = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        result["installed"] = local
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        core = (ROOT / "rules/core.yml").read_text(encoding="utf-8")
        metadata = re.search(r'^  version: "([0-9]+\.[0-9]+\.[0-9]+)"$', skill.split("---", 2)[1], re.M)
        visible = re.search(r"^الإصدار: v([0-9]+\.[0-9]+\.[0-9]+)$", skill, re.M)
        core_version = re.search(r"^version: ([0-9]+\.[0-9]+\.[0-9]+)$", core, re.M)
        if not all(x and x.group(1) == local for x in (metadata, visible, core_version)):
            raise ValueError("installed files disagree on version")
        with urlopen(Request(URL, headers={"Cache-Control": "no-cache", "User-Agent": "Muharrir-version-check"}), timeout=10) as response:
            remote = response.read(128).decode("utf-8").strip()
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", remote):
            raise ValueError("invalid published version")
        result["published"] = remote
        a, b = (tuple(map(int, v.split("."))) for v in (local, remote))
        result["status"] = "matched" if a == b else "outdated" if a < b else "ahead"
    except Exception as exc:
        result["error"] = str(exc)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "matched" else 1

if __name__ == "__main__":
    sys.exit(main())
