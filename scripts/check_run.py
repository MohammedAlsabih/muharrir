#!/usr/bin/env python3
"""Check declared rule and unit coverage, not linguistic correctness."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def check(data):
    errors = []
    local = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    ids = set(re.findall(r"^- id: (MHR-C\d{3})$", (ROOT / "rules/core.yml").read_text(encoding="utf-8"), re.M))
    if not ids:
        errors.append("no rule IDs found")
    if data.get("version") != local or data.get("published_version") != local or data.get("version_verified") is not True:
        errors.append("version not verified or mismatch")
    if data.get("mode") not in {"review", "suggest", "rewrite", "write"}:
        errors.append("invalid mode")
    inventory = data.get("inventory")
    units = data.get("units")
    if not isinstance(inventory, list) or not inventory or not all(isinstance(x, str) and x for x in inventory):
        return errors + ["invalid or empty inventory"]
    if not isinstance(units, list) or not all(isinstance(x, dict) for x in units):
        return errors + ["invalid units"]
    actual = [u.get("id") for u in units]
    if not all(isinstance(x, str) for x in actual):
        return errors + ["invalid unit IDs"]
    if len(set(inventory)) != len(inventory) or len(set(actual)) != len(actual) or set(actual) != set(inventory):
        errors.append("unit coverage mismatch or duplicate")
    for u in units:
        seen = []
        for key in ("passed", "not_applicable", "findings", "blocked"):
            entries = u.get(key)
            if not isinstance(entries, list):
                errors.append(f"{u.get('id')}: missing or invalid {key}")
                continue
            for item in entries:
                if key in ("findings", "blocked"):
                    if not isinstance(item, dict) or not isinstance(item.get("rule"), str) or not isinstance(item.get("reason"), str) or not item["reason"].strip():
                        errors.append(f"{u.get('id')}: invalid {key} entry")
                        continue
                    seen.append(item["rule"])
                elif isinstance(item, str):
                    seen.append(item)
                else:
                    errors.append(f"{u.get('id')}: invalid {key} entry")
            if key == "blocked" and entries:
                errors.append(f"{u.get('id')}: unresolved rules")
        if set(seen) != ids or len(seen) != len(ids):
            errors.append(f"{u.get('id')}: rule coverage mismatch or duplicate")
    if data.get("inaccessible") != []:
        errors.append("inaccessible units or missing scope declaration")
    if data.get("final_check") is not True:
        errors.append("final check not declared")
    return errors

if __name__ == "__main__":
    try:
        errors = check(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    except Exception as exc:
        errors = [str(exc)]
    print(json.dumps({"status": "incomplete" if errors else "coverage_checked", "errors": errors}, ensure_ascii=False))
    sys.exit(bool(errors))
