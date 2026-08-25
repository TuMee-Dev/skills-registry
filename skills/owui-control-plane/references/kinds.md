# Object kinds & access

Every operation runs **as the current user** (a short-lived per-user token is
minted per call). You see and change only your own objects unless you are an admin,
and Open WebUI — not this tool — enforces that. Don't retry a refusal; report it.

| kind | user can | admin-only |
|---|---|---|
| model | list / get / create / update / delete your own | sharing to others / making public |
| tool | list / get / create / update / delete your own | — |
| skill | list / get / create / update / delete your own | — |
| prompt | list / get / create / update / delete your own | — |
| function | **list / get only** | **create / update / delete** |

- `function` writes are **admin-only** — for a non-admin, don't even offer to create
  or edit functions.
- Making anything **public / shared** requires admin; a regular user's attempt is
  refused by Open WebUI.

## Config shapes

- **tool** / **function** — `{ id, name, content, meta: { description } }`, where
  `content` is the Python source. Functions are filters/actions; tools are
  model-callable. (Function writes still require admin.)
- **prompt** — `{ command, title, content }`. `command` is the `/slash` trigger.
- **model** — see `model-config.md`.

## Note: two different "skills"

The `skill` kind here is **Open WebUI's native skills feature** (objects stored in
OWUI). It is NOT the same as the registry skills served by the **skill runner** tool
(e.g. `diagram-design`, or this `owui-control-plane` skill) — those live in the
git-backed skills registry and are managed with the registry's `vendor.py`, not
through this control-plane tool. Don't confuse the two when a user says "skill."
