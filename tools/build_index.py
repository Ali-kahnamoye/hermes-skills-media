#!/usr/bin/env python3
"""Generate README.md + index.json for the hermes-skills archive and its per-category repos.

The script auto-detects what it is looking at:

* more than one category under ./skills  -> archive README (all skills + category repositories table)
* exactly one category                   -> category repo README (that category only)

Usage: python3 tools/build_index.py [repo-root]
"""
import datetime
import json
import os
import re
import sys
from collections import defaultdict, OrderedDict

OWNER = "Ali-kahnamoye"
ARCHIVE_REPO = "hermes-skills"
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SKILLS = os.path.join(ROOT, "skills")


def human(n):
    if n >= 1048576:
        return f"{n / 1048576:.1f} MB"
    if n >= 1024:
        return f"{n / 1024:.0f} KB"
    return f"{n} B"


def nskills(n):
    return f"{n} skill" if n == 1 else f"{n} skills"


def parse_frontmatter(text):
    m = re.match(r"^---\s*\r?\n(.*?)\r?\n---\s*\r?\n", text, re.S)
    if not m:
        return {}, []
    block = m.group(1)
    data, tags = {}, []
    lines = block.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        km = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if not km:
            i += 1
            continue
        key, val = km.group(1), km.group(2).strip()
        if val in ("|", ">", "|-", ">-", "|+", ">+"):
            folded = val.startswith(">")
            body = []
            i += 1
            while i < len(lines) and (lines[i].strip() == "" or lines[i].startswith((" ", "\t"))):
                body.append(lines[i].strip())
                i += 1
            while body and not body[-1]:
                body.pop()
            text_val = " ".join(x for x in body if x) if folded else "\n".join(body).strip("\n")
            data[key] = re.sub(r"\s+", " ", text_val).strip()
            continue
        data[key] = val.strip().strip("'\"")
        i += 1
    tm = re.search(r"^\s*tags:\s*\[([^\]]*)\]", block, re.M)
    if tm:
        tags = [t.strip().strip("'\"") for t in tm.group(1).split(",") if t.strip()]
    return data, tags


def category_blurb(cat_dir):
    for fname in ("DESCRIPTION.md", "README.md"):
        path = os.path.join(cat_dir, fname)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                text = f.read(4000)
        except OSError:
            continue
        meta, _ = parse_frontmatter(text)
        if meta.get("description"):
            return meta["description"]
        body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, flags=re.S).strip()
        first = body.split("\n\n")[0].replace("\n", " ").strip()
        if first:
            return first
    return ""


# ---------------------------------------------------------------- collect skills
skills = []
for dirpath, dirnames, filenames in os.walk(SKILLS):
    dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
    if "SKILL.md" not in filenames:
        continue
    rel = os.path.relpath(dirpath, SKILLS).replace("\\", "/")
    try:
        with open(os.path.join(dirpath, "SKILL.md"), "r", encoding="utf-8", errors="replace") as f:
            head = f.read(12000)
    except OSError:
        head = ""
    meta, tags = parse_frontmatter(head)
    parts = rel.split("/")
    # A SKILL.md at skills/<x>/SKILL.md is a standalone skill whose folder *is* its category.
    category = parts[0]
    name = meta.get("name") or parts[-1] or parts[0]
    nfiles = nbytes = 0
    subdirs = set()
    for dp, dn, fn in os.walk(dirpath):
        dn[:] = [d for d in dn if d != "__pycache__"]
        for f in fn:
            nfiles += 1
            try:
                nbytes += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
        subdirs.update(dn)
    skills.append(
        OrderedDict(
            name=name,
            description=meta.get("description", ""),
            category=category,
            path=f"skills/{rel}",
            skill_md=f"skills/{rel}/SKILL.md",
            version=meta.get("version", ""),
            author=meta.get("author", ""),
            license=meta.get("license", ""),
            tags=tags,
            files=nfiles,
            bytes=nbytes,
            dirs=sorted(subdirs),
        )
    )

skills.sort(key=lambda s: (s["category"].lower(), s["name"].lower()))
by_cat = defaultdict(list)
for s in skills:
    by_cat[s["category"]].append(s)

total_files = sum(s["files"] for s in skills)
total_bytes = sum(s["bytes"] for s in skills)
today = datetime.date.today().isoformat()
only_category = list(by_cat)[0] if len(by_cat) == 1 else None


def repo_slug(cat):
    return f"{ARCHIVE_REPO}-{re.sub(r'[^a-z0-9]+', '-', cat.lower()).strip('-')}"


def short(desc, limit=150):
    if not desc:
        return "—"
    desc = desc.replace("|", "\\|")
    if len(desc) <= limit:
        return desc
    return desc[:limit].rsplit(" ", 1)[0] + "…"


def skill_table(cat):
    out = ["| Skill | What it covers | Size |", "|---|---|---:|"]
    for s in by_cat[cat]:
        out.append(f"| [`{s['name']}`]({s['path']}/) | {short(s['description'])} | {human(s['bytes'])} |")
    return out


L = []
A = L.append

if only_category:
    cat = only_category
    blurb = category_blurb(os.path.join(SKILLS, cat))
    A(f"# Hermes Skills — {cat}")
    A("")
    A(
        f"**{nskills(len(by_cat[cat]))} · {human(sum(s['bytes'] for s in by_cat[cat]))}** — every skill from the "
        f"`{cat}` category of a Hermes Agent profile's skills directory, published as a standalone "
        "repository."
    )
    A("")
    A(
        f"Part of the [**{ARCHIVE_REPO}**](https://github.com/{OWNER}/{ARCHIVE_REPO}) archive, which holds "
        "all categories in one place."
    )
    if blurb:
        A("")
        A(f"> {blurb}")
    A("")
    A("Each folder is a complete skill: the `SKILL.md` the agent reads, plus whatever that skill needs at")
    A("runtime — reference files, scripts, templates and assets. Nothing is summarised or trimmed.")
    A("")
    A("## Install")
    A("")
    A("```bash")
    A("# Linux / macOS / Git Bash")
    A("./install.sh                 # every skill in this repository")
    A("./install.sh archify         # just one")
    A("```")
    A("")
    A("```powershell")
    A("# Windows / PowerShell")
    A("pwsh -File ./install.ps1")
    A("pwsh -File ./install.ps1 -Name archify,remotion")
    A("```")
    A("")
    A(f"Skills are copied to `<skills-dir>/{cat}/<skill>/` under the Hermes skills directory —")
    A("`%LOCALAPPDATA%\\hermes\\skills` on Windows, `~/.hermes/skills` elsewhere. Set `HERMES_SKILLS` to")
    A("point at a different directory. Restart Hermes (or start a new session) to pick them up.")
    A("")
    A("## Layout")
    A("")
    A("```")
    A(f"skills/{cat}/<skill-name>/")
    A("├── SKILL.md        # frontmatter (name / description / tags) + the instructions")
    A("├── references/     # long-form references the SKILL.md points to")
    A("├── scripts/        # executables the skill runs")
    A("├── templates/      # ready-made templates")
    A("└── assets/         # images, fonts, sample data")
    A("```")
    A("")
    A("## Skills")
    A("")
    L.extend(skill_table(cat))
    A("")
    A("## Updating this repository")
    A("")
    A("```bash")
    A("./tools/sync.sh        # re-copy this category from the live profile, rebuild README + index.json")
    A("```")
    A("")
    A("```powershell")
    A("pwsh -File ./tools/sync.ps1")
    A("```")
    A("")
    A("## Licensing")
    A("")
    A("Every skill keeps its own `author`, `license` and `source` fields in its `SKILL.md` frontmatter.")
    A("This repository only packages them; it does not relicense anything. See [`NOTICE.md`](NOTICE.md).")
    A("")
    A(f"_Last synced: {today}_")
else:
    A("# Hermes Skills")
    A("")
    A(
        f"**{len(skills)} skills · {len(by_cat)} categories · {total_files:,} files · {human(total_bytes)}** — "
        "a complete snapshot of a Hermes Agent profile's `skills/` directory, published as Markdown with "
        "every skill's references, scripts, templates and assets. This is what the agent loads at runtime, "
        "not a summary of it."
    )
    A("")
    A("## Categories")
    A("")
    A("Each category is also published as its own repository, so you can clone or install just the slice")
    A("you need:")
    A("")
    A("| Category | Repository | Skills | Size |")
    A("|---|---|---:|---:|")
    for cat in sorted(by_cat, key=lambda c: (-len(by_cat[c]), c)):
        url = f"https://github.com/{OWNER}/{repo_slug(cat)}"
        A(f"| {cat} | [{repo_slug(cat)}]({url}) | {len(by_cat[cat])} | {human(sum(i['bytes'] for i in by_cat[cat]))} |")
    A("")
    A("## Install")
    A("")
    A("```bash")
    A("# Linux / macOS / Git Bash")
    A("./install.sh                       # all 180 skills")
    A("./install.sh github caveman        # a few, by name")
    A("```")
    A("")
    A("```powershell")
    A("# Windows / PowerShell")
    A("pwsh -File ./install.ps1")
    A("pwsh -File ./install.ps1 -Name github,caveman")
    A("```")
    A("")
    A("Skills are copied to the Hermes skills directory — `%LOCALAPPDATA%\\hermes\\skills` on Windows,")
    A("`~/.hermes/skills` elsewhere. Set `HERMES_SKILLS` to point at a different directory. A folder name")
    A("is the skill name and `SKILL.md` sits at its root, which is all Hermes needs to pick it up.")
    A("")
    A("## Layout")
    A("")
    A("```")
    A("skills/<category>/<skill-name>/")
    A("├── SKILL.md        # frontmatter (name / description / tags) + the instructions")
    A("├── references/     # long-form references the SKILL.md points to")
    A("├── scripts/        # executables the skill runs")
    A("├── templates/      # ready-made templates")
    A("└── assets/         # images, fonts, sample data")
    A("```")
    A("")
    A("`index.json` is the machine-readable index: name, description, category, path, version, author,")
    A("licence, tags, file count and size for every skill. This README is generated from the same data:")
    A("")
    A("```bash")
    A("./tools/sync.sh        # re-copy the live profile's skills, rebuild README + index.json")
    A("pwsh -File ./tools/sync.ps1")
    A("```")
    A("")
    A("## All skills")
    A("")
    for cat in sorted(by_cat):
        A(f"### {cat} — {nskills(len(by_cat[cat]))}")
        blurb = category_blurb(os.path.join(SKILLS, cat))
        if blurb:
            A("")
            A(f"_{blurb}_")
        A("")
        L.extend(skill_table(cat))
        A("")
    A("---")
    A("")
    A("## Licensing")
    A("")
    A("Some of these skills are written for this profile, others come from open-source projects or the")
    A("Hermes skills catalog (Ruflo by ruvnet, the ECC engineering set, Anthropic's document skills, and")
    A("community skills). Every skill keeps its own `author`, `license` and `source` fields in its")
    A("`SKILL.md` frontmatter; this repository only packages them and does not relicense anything.")
    A("Details: [`NOTICE.md`](NOTICE.md).")
    A("")
    A(f"_Last synced: {today}_")

A("")

with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(L))

with open(os.path.join(ROOT, "index.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(
        {
            "generated": today,
            "repo": f"{OWNER}/{repo_slug(only_category)}" if only_category else f"{OWNER}/{ARCHIVE_REPO}",
            "skill_count": len(skills),
            "total_files": total_files,
            "total_bytes": total_bytes,
            "categories": {c: len(v) for c, v in sorted(by_cat.items())},
            "skills": skills,
        },
        f,
        ensure_ascii=False,
        indent=2,
    )

print(
    f"mode={'category:' + only_category if only_category else 'archive'} "
    f"skills={len(skills)} categories={len(by_cat)} files={total_files} bytes={total_bytes}"
)
