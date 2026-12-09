"""Fail closed on CodeQL high/critical security findings."""
import json
import sys
from pathlib import Path


def main():
    paths = list(Path(sys.argv[1]).rglob("*.sarif"))
    if not paths:
        raise SystemExit("No CodeQL SARIF report found")
    failures = []
    for path in paths:
        for run in json.loads(path.read_text())["runs"]:
            rules = {r["id"]: r for r in run["tool"]["driver"].get("rules", [])}
            for result in run.get("results", []):
                rule_id = result.get("ruleId", "")
                rule = rules.get(rule_id, {})
                props = rule.get("properties", {})
                severity = props.get("security-severity")
                if severity is not None and float(severity) >= 7.0:
                    failures.append(rule_id)
                elif severity is None and ("security" in props.get("tags", []) or result.get("level") == "error"):
                    failures.append(rule_id)
    print("Blocking CodeQL findings:", failures)
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
