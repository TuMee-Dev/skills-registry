# skills-registry

A registry of [Anthropic-format skills](https://agentskills.io) (`SKILL.md` +
`references/` + `assets/`) that are served to Open WebUI and any other
skill-capable downstream (Claude Code, MCP clients, Codex, Factory) from a
single source of truth. Install a skill once here; every wired-up downstream
inherits it — no per-client, per-user install.

This is the **public** registry. It holds only redistributable, non-confidential
skills. Internal or proprietary skills live in a separate private registry that
overrides this one by list order (see **Resolution** below).

## Why vendor instead of point at upstream

Each skill is **copied** (vendored) into `skills/<id>/`, pinned to an exact
upstream commit, with a `skill.json` provenance manifest. Vendoring is
deliberate:

- **Control** — a breaking upstream change (a renamed reference, a removed file,
  a force-push) cannot reach us until someone re-runs the vendor tool and reviews
  the diff.
- **Availability** — the broker never needs to reach upstream at serve time.
- **Reproducibility** — the pinned SHA makes the registry deterministic.

Licenses travel with the copy. `tools/vendor.py` refuses to vendor a skill whose
`SKILL.md` frontmatter declares no license.

## Layout

```text
registry.json                 # generated index the broker reads
skills/
  <id>/
    SKILL.md                  # entrypoint (router + progressive-disclosure map)
    references/               # loaded on demand, not up front
    assets/                   # templates, examples
    LICENSE                   # upstream license, retained
    skill.json                # provenance manifest (source repo + pinned SHA)
tools/
  vendor.py                   # copy a skill in, pinned + reviewable
```

## How downstreams consume it

A **skill broker** sits between this registry and each downstream. It lists and
serves skill files on demand; the model still does the work (a skill is
instructions, not executable code). In Open WebUI this is a Filter (the
capability toggle + initial injection of `SKILL.md` and a manifest of loadable
references) plus a `skill_fetch` Tool (the model-driven, on-demand load of an
individual reference file — real progressive disclosure). The same broker can be
exposed over MCP so any MCP-capable client inherits the skills too.

## Multiple registries and resolution

The broker reads an **ordered list** of registries (this public one, one or more
private ones, up to as many as you want). Order is the precedence ladder,
low → high:

1. `public` (this repo) — base layer
2. `internal` — overrides public
3. `internal-<team>` — overrides internal

Every skill has a namespaced-canonical id (`public/diagram-design`,
`internal/diagram-design`) that never collides. When a **bare** name is
requested, the broker walks the registry list **in reverse and takes the first
match** — i.e. the last (highest-precedence) registry that defines that name
wins. A private registry can therefore intentionally shadow a public skill by
short name, and a later private registry can shadow an earlier one, all via list
position. A registry that is unreachable simply drops out of resolution; the
remaining layers still resolve.

## Adding / updating a skill

The easy path — point `add_skill.py` at a GitHub URL. It discovers every
`SKILL.md` in the repo (or under a `tree`/`blob` subpath) and prints an
inventory. It is **safe by default**: without `--commit` it writes nothing.
Add `--commit` to actually vendor the skills, pinned to a single commit:

```text
tools/add_skill.py https://github.com/owner/name              # dry run: inventory only
tools/add_skill.py https://github.com/owner/name --commit     # vendor all skills found
tools/add_skill.py owner/name --only diagram-design --commit  # vendor a subset
tools/add_skill.py https://github.com/owner/name/tree/v2/skills/foo
```

It refuses any skill whose `SKILL.md` declares no license. Review the resulting
diff before committing — that review is the whole point of vendoring.

The lower-level `vendor.py` adds exactly one skill when you already know the
subpath (or want to override the id):

```text
tools/vendor.py \
  --repo https://github.com/owner/name \
  --ref  <branch|tag|commit-sha> \
  --path skills/<upstream-skill-dir> \
  --id   <skill-id>
```

Either way the ref is resolved to a concrete commit SHA and recorded in
`skill.json`, so the pin is deterministic even when a branch is passed.
