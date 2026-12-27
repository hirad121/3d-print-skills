"""Check this public repo: skill format, links, and nothing private. Usage: python -B tools/check_repo.py [folder]

A pattern check catches common leaks only. Read the diff yourself as well.
"""
import pathlib
import re
import sys

ALLOWED = {".md", ".py", ".json", ".svg", ""}
SKIP = {".git", "__pycache__"}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s#]+)[^)]*\)")
PRIVATE = {
    "Windows user path": r"[A-Za-z]:\\+Users\\+\w",
    "home path": r"/(?:home|Users)/\w",
    "IP address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "email": r"[\w.+-]+@[\w-]+\.\w{2,}",
    "GitHub token": r"\b(?:gh[pousr]_|github_pat_)\w{16,}",
    "API key": r"\b(?:sk-|AKIA|AIza)[\w-]{16,}",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY",
    "assigned secret": r"(?i)\b(?:password|secret|token|api_key|access_code)\s*[=:]\s*['\"]?[\w-]{6,}",
}


def check(root):
    problems = []
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root)
        if path.is_symlink():
            problems.append(f"{name}: links are not allowed")
        if SKIP & set(name.parts) or not path.is_file():
            continue
        if path.suffix.lower() not in ALLOWED:
            problems.append(f"{name}: only .md, .py, .json and .svg files belong here")
            continue
        text = path.read_text(encoding="utf-8")
        for label, pattern in PRIVATE.items():
            if re.search(pattern, text):
                problems.append(f"{name}: looks like {label}")
        if path.suffix == ".svg" and re.search(r"(?i)<script|<foreignObject|<image|\son\w+=|href=|url\(|<!ENTITY", text):
            problems.append(f"{name}: an svg here is a plain drawing, no code or outside files")
        if path.suffix == ".md":
            for target in LINK.findall(text):
                if "://" not in target and not (path.parent / target).exists():
                    problems.append(f"{name}: broken link {target}")
    for folder in sorted((root / "skills").glob("*")):
        problems += check_skill(folder)
    return problems


def check_skill(folder):
    skill = folder / "SKILL.md"
    if not skill.exists():
        return [f"{folder.name}: no SKILL.md"]
    text = skill.read_text(encoding="utf-8")
    head = re.match(r"---\n(.*?)\n---\n", text, re.S)
    fields = dict(re.findall(r"^(\w+): (.+)$", head[1], re.M)) if head else {}
    problems = []
    if fields.get("name") != folder.name or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", folder.name) or len(folder.name) > 64:
        problems.append(f"{folder.name}: name must match the folder, lowercase with single hyphens, at most 64")
    description = fields.get("description", "")
    if not 1 <= len(description) <= 1024 or ": " in description or re.search("[<>]", description):
        problems.append(f"{folder.name}: description must be 1-1024 plain characters without ': ' or angle brackets")
    if len(text.splitlines()) > 500:
        problems.append(f"{folder.name}: SKILL.md is over 500 lines")
    if re.search(r"\]\(\.\./", text):
        problems.append(f"{folder.name}: links must stay inside the skill folder")
    return problems


if __name__ == "__main__":
    found = check(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "."))
    print("\n".join(found) or "repo OK")
    sys.exit(bool(found))
