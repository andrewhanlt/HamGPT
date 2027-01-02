"""Basic local/CI publication guard. Emits paths and line numbers, never matched values."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    "credential marker": re.compile(
        r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|"
        r"sk-(?:proj-)?[A-Za-z0-9_-]{24,}|AKIA[0-9A-Z]{16}|"
        r"AIza[A-Za-z0-9_-]{35}|tskey-[A-Za-z0-9_-]{15,}|"
        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", re.I
    ),
    "private tailnet marker": re.compile(
        r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b|"
        r"[a-z0-9-]+\.tail[a-z0-9]+\.ts\.net", re.I
    ),
    "credential-like literal": re.compile(
        r"""\b(?:Bearer\s+[A-Za-z0-9_-]{25,}|(?:api[_-]?key|password|token|secret)\s*[:=]\s*["'][A-Za-z0-9_-]{24,}["'])""", re.I
    ),
}
PRIVATE_DIRS = {"private", "vault", ".obsidian", "backups", "logs", ".codex", ".venv"}
PRIVATE_NAMES = {"keys.json", "credentials.json", "secrets.json", "mcp.json", ".mcp.json", ".env"}
PRIVATE_SUFFIX = {".key", ".pem", ".p12", ".pfx", ".kdbx", ".db", ".sqlite", ".sqlite3", ".jsonl", ".log", ".dump", ".zip"}


def inspect(path, data):
    rel = Path(path)
    name = rel.name.lower()
    issues = []
    if (any(part.lower() in PRIVATE_DIRS for part in rel.parts[:-1])
            or name in PRIVATE_NAMES or name.startswith(".env.")
            or name.endswith(".env") or rel.suffix.lower() in PRIVATE_SUFFIX):
        issues.append((0, "private artifact path"))
    try:
        content = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return issues, False
    for n, line in enumerate(content.splitlines(), start=1):
        for reason, pattern in PATTERNS.items():
            if pattern.search(line):
                issues.append((n, reason))
    return issues, True


def main():
    paths = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-z"]).decode("utf-8").split("\0")
    findings, skipped, scanned = [], [], 0
    for path in filter(None, paths):
        # Read the actual staged blob; unstaged edits cannot hide a staged secret.
        data = subprocess.check_output(["git", "-C", str(ROOT), "show", ":" + path])
        issues, text = inspect(path, data)
        findings.extend((path, n, reason) for n, reason in issues)
        if text:
            scanned += 1
        else:
            skipped.append(path)
    for path, n, reason in findings:
        print(f"{path}:{n}: {reason}")
    print(f"Scanned {scanned} text files; {len(skipped)} binary files require separate review; {len(findings)} findings.")
    for path in skipped:
        print(f"Manual binary review: {path}")
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(main())
