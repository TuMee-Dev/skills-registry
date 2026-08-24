#!/usr/bin/env python3
"""Add skill(s) to this registry from a GitHub URL.

Give it a repo (or a tree/blob URL that points at a subfolder); it discovers
every SKILL.md at or below that location, prints an inventory, and vendors each
one — all pinned to a single commit — by reusing vendor.py.

Safe by default: with no --commit it only inventories what it finds and writes
nothing. Pass --commit to actually vendor the skills into the registry.

Usage:
    tools/add_skill.py <github-url>            # dry run: inventory only
    tools/add_skill.py <github-url> --commit   # actually vendor the skills

Accepted URL forms:
    owner/repo
    https://github.com/owner/repo
    https://github.com/owner/repo/tree/<ref>/<subpath>
    https://github.com/owner/repo/blob/<ref>/<subpath>/SKILL.md

--commit      perform the add (default is a dry-run inventory that writes nothing).
--only        comma-separated skill names/dir-names to add (default: all found).
--ref         override the ref (else taken from the URL, else the default branch).
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path

import vendor  # sibling module in tools/

_URL_RE = re.compile(
    r"https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?"
    r"(?:/(?:tree|blob)/([^/]+)(?:/(.*))?)?/?$"
)
_BARE_RE = re.compile(r"^([\w.-]+)/([\w.-]+?)(?:\.git)?$")


def parse_github_url(url: str) -> tuple[str, str | None, str | None]:
    """Return (repo_url, ref_or_None, subpath_or_None)."""
    url = url.strip()
    m = _BARE_RE.match(url)
    if m:
        return f"https://github.com/{m.group(1)}/{m.group(2)}", None, None
    m = _URL_RE.match(url)
    if not m:
        raise ValueError(f"unrecognized GitHub URL: {url!r}")
    owner, repo, ref, sub = m.groups()
    if sub and Path(sub).name == "SKILL.md":  # a blob URL to the file itself
        sub = str(Path(sub).parent)
        if sub == ".":
            sub = None
    return f"https://github.com/{owner}/{repo}", ref, (sub or None)


def default_branch(repo_url: str) -> str:
    out = vendor.run(["git", "ls-remote", "--symref", repo_url, "HEAD"])
    m = re.search(r"ref:\s+refs/heads/(\S+)\s+HEAD", out)
    return m.group(1) if m else "main"


def discover(root: Path, subpath: str | None) -> list[Path]:
    base = root / subpath if subpath else root
    if not base.exists():
        return []
    # Skill dirs = every directory that directly contains a SKILL.md.
    return sorted({p.parent for p in base.rglob("SKILL.md")})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("url", help="GitHub repo or tree/blob URL")
    ap.add_argument("--ref", help="Override branch/tag/commit")
    ap.add_argument("--only", help="Comma-separated skill names/dirs to add")
    ap.add_argument(
        "--commit",
        action="store_true",
        help="Perform the add (default: dry-run inventory that writes nothing)",
    )
    ap.add_argument("--registry-version", default="1.0.0")
    ap.add_argument(
        "--writable",
        default="",
        help="Comma-separated paths/globs a user may persist (applies to each skill found)",
    )
    args = ap.parse_args()
    writable = [w.strip() for w in args.writable.split(",") if w.strip()]

    try:
        repo_url, url_ref, subpath = parse_github_url(args.url)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    ref = args.ref or url_ref or default_branch(repo_url)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_repo = Path(tmp) / "repo"
        tmp_repo.mkdir()
        sha = vendor.fetch_at_ref(repo_url, ref, tmp_repo)

        skill_dirs = discover(tmp_repo, subpath)
        if not skill_dirs:
            where = f" under {subpath!r}" if subpath else ""
            print(f"error: no SKILL.md found in {repo_url}{where}", file=sys.stderr)
            return 1

        inventory = []
        for d in skill_dirs:
            fm = vendor.parse_frontmatter(d / "SKILL.md")
            inventory.append(
                {
                    "path": d.relative_to(tmp_repo).as_posix(),
                    "name": fm.get("name") or d.name,
                    "license": fm.get("license", "UNKNOWN"),
                }
            )

        print(f"repo:  {repo_url}")
        print(f"ref:   {ref}  ({sha[:12]})")
        print(f"found: {len(inventory)} skill(s)")
        for it in inventory:
            flag = "" if it["license"] != "UNKNOWN" else "  <-- NO LICENSE, will skip"
            print(f"  - {it['name']}  [{it['license']}]  ({it['path']}){flag}")

        if not args.commit:
            print()
            print("dry run — nothing written. Re-run with --commit to add.")
            return 0

        only = (
            {s.strip() for s in args.only.split(",")} if args.only else None
        )
        added, skipped = [], []
        for it in inventory:
            dir_name = Path(it["path"]).name
            if only and it["name"] not in only and dir_name not in only:
                continue
            try:
                sid, lic = vendor.vendor_from_checkout(
                    tmp_repo, sha, repo_url, it["path"], None, args.registry_version,
                    writable,
                )
                added.append(f"{sid} ({lic})")
            except (FileNotFoundError, ValueError) as e:
                skipped.append(f"{it['name']}: {e}")

        if added:
            vendor.rebuild_index()

    print()
    print(f"added {len(added)} skill(s): {', '.join(added) or '(none)'}")
    for s in skipped:
        print(f"skipped {s}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
