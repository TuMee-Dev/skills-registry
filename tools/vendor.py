#!/usr/bin/env python3
"""Vendor an Anthropic-format skill into this registry, pinned to a commit.

A registry is a directory of vendored skills. Each skill lives under
``skills/<id>/`` and carries a ``skill.json`` provenance manifest recording the
exact upstream repo + commit it was copied from. Vendoring (copying) rather than
pointing at upstream is deliberate: breaking upstream changes cannot reach us
until someone re-runs this tool and reviews the diff, the broker never needs
network access to upstream at serve time, and the result is fully reproducible.

Usage:
    tools/vendor.py --repo https://github.com/owner/name \
                    --ref  <branch|tag|commit-sha> \
                    --path skills/diagram-design \
                    [--id diagram-design] \
                    [--registry-version 1.0.0]

The ref may be a branch, tag, or full commit SHA; it is always resolved to the
concrete SHA that gets recorded in skill.json, so the pin is deterministic even
when a branch name is passed.
"""

from __future__ import annotations

import argparse
import datetime
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REGISTRY_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REGISTRY_ROOT / "skills"
REGISTRY_INDEX = REGISTRY_ROOT / "registry.json"


def run(cmd: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(
        cmd, cwd=cwd, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def fetch_at_ref(repo: str, ref: str, dest: Path) -> str:
    """Clone just the requested ref into dest and return the resolved SHA."""
    run(["git", "init", "-q", str(dest)])
    run(["git", "remote", "add", "origin", repo], cwd=dest)
    # --depth 1 keeps it cheap; works for a SHA, branch, or tag.
    run(["git", "fetch", "--depth", "1", "origin", ref], cwd=dest)
    run(["git", "checkout", "-q", "FETCH_HEAD"], cwd=dest)
    return run(["git", "rev-parse", "HEAD"], cwd=dest)


def parse_frontmatter(skill_md: Path) -> dict:
    """Extract the leading YAML frontmatter as a flat dict.

    Uses PyYAML when available; otherwise falls back to a minimal single-line
    ``key: value`` parser (sufficient for name/description/license, which are
    single-line values in these skills). Nested keys (e.g. metadata.version)
    are captured via a one-level indented-block heuristic in the fallback.
    """
    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    block = text[3:end].lstrip("\n")

    try:
        import yaml  # type: ignore

        data = yaml.safe_load(block) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        pass

    # Dependency-free fallback.
    data: dict = {}
    current_parent: str | None = None
    for line in block.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] not in " \t" and line.rstrip().endswith(":") and ":" == line.strip()[-1:]:
            current_parent = line.strip()[:-1]
            data[current_parent] = {}
            continue
        if line[0] in " \t" and current_parent:
            k, _, v = line.strip().partition(":")
            data[current_parent][k.strip()] = v.strip().strip('"')
            continue
        current_parent = None
        k, _, v = line.partition(":")
        if _:
            data[k.strip()] = v.strip().strip('"')
    return data


def rebuild_index() -> None:
    """Regenerate registry.json from every skills/*/skill.json on disk."""
    skills = []
    for manifest in sorted(SKILLS_DIR.glob("*/skill.json")):
        m = json.loads(manifest.read_text(encoding="utf-8"))
        skills.append(
            {
                "id": m["id"],
                "path": f"skills/{manifest.parent.name}",
                "version": m.get("version"),
                "description": m.get("description", ""),
            }
        )
    index = {
        "schema_version": 1,
        "name": "skills-registry",
        "skills": skills,
    }
    REGISTRY_INDEX.write_text(
        json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", required=True, help="Upstream git URL")
    ap.add_argument("--ref", default="main", help="Branch, tag, or commit SHA")
    ap.add_argument(
        "--path",
        required=True,
        help="Subpath in the upstream repo containing SKILL.md",
    )
    ap.add_argument("--id", help="Skill id (default: frontmatter name or dir name)")
    ap.add_argument(
        "--registry-version",
        default="1.0.0",
        help="Our registry entry version (independent of upstream version)",
    )
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_repo = Path(tmp) / "repo"
        tmp_repo.mkdir()
        sha = fetch_at_ref(args.repo, args.ref, tmp_repo)

        src = tmp_repo / args.path
        skill_md = src / "SKILL.md"
        if not skill_md.is_file():
            print(f"error: {skill_md} not found in upstream", file=sys.stderr)
            return 1

        fm = parse_frontmatter(skill_md)
        license_id = fm.get("license", "UNKNOWN")
        if license_id == "UNKNOWN":
            print(
                "error: no license in SKILL.md frontmatter; refusing to vendor "
                "unlicensed content into the registry",
                file=sys.stderr,
            )
            return 1

        skill_id = args.id or fm.get("name") or Path(args.path).name
        dest = SKILLS_DIR / skill_id
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src, dest)

        # MIT and similar require the notice to travel with the copy.
        if not (dest / "LICENSE").exists():
            for cand in ("LICENSE", "LICENSE.md", "LICENSE.txt"):
                up = tmp_repo / cand
                if up.is_file():
                    shutil.copy2(up, dest / "LICENSE")
                    break

        upstream_version = ""
        meta = fm.get("metadata")
        if isinstance(meta, dict):
            upstream_version = str(meta.get("version", ""))

        # Record every vendored file (relative, POSIX-style) so a consumer can
        # present the progressive-disclosure map and validate fetch paths from a
        # single read. GitHub's contents API lists only one directory level per
        # request and unauthenticated calls are capped at 60/hour, so a pre-baked
        # list beats enumerating the tree live (one request per subdirectory).
        # Regenerated on every vendor, so it never drifts from the copied content;
        # skill.json itself is excluded (it does not exist yet here, but guard anyway).
        files = sorted(
            p.relative_to(dest).as_posix()
            for p in dest.rglob("*")
            if p.is_file() and p.name != "skill.json"
        )

        manifest = {
            "id": skill_id,
            "name": fm.get("name", skill_id),
            "description": fm.get("description", ""),
            "version": args.registry_version,
            "entrypoint": "SKILL.md",
            "source": {
                "repo": args.repo,
                "ref": sha,
                "path": args.path,
            },
            "license": license_id,
            "upstream_version": upstream_version,
            "vendored_at": datetime.date.today().isoformat(),
            "files": files,
        }
        (dest / "skill.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    rebuild_index()
    print(f"vendored {skill_id} @ {sha[:12]} ({license_id})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
