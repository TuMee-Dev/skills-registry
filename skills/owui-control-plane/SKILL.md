---
name: owui-control-plane
description: Configure Open WebUI objects (models, tools, skills, prompts, functions) correctly through the OWUI Control Plane tool — the model config schema, the two-dict capability gating, the reasoning_effort speed trick, and ready-made recipes such as a fast diagram/chart model. Use when a user asks to create, inspect, or change Open WebUI models or other workspace objects by chat.
license: MIT
metadata:
  version: "1.0"
---

# Open WebUI Control Plane

Use this skill when the user wants to **create, inspect, or change Open WebUI
workspace objects** (models, tools, skills, prompts, functions) by talking to you.
You act through the **OWUI Control Plane tool**:

`owui_capabilities` · `owui_list` · `owui_get` · `owui_create` · `owui_update` · `owui_delete`

Everything runs **as the current user** — you only see and change what they own,
and sharing is enforced by Open WebUI itself.

## Always follow this flow

1. **`owui_capabilities()`** — see what THIS user may do. Admin-only operations are
   omitted for non-admins; do not offer those.
2. **`owui_get(kind, id)`** before any update — read the object's exact current
   config so you edit against reality, not assumptions.
3. **`owui_create` / `owui_update`** — apply. `owui_update` deep-merges your
   `changes` into the current config, so pass only the fields that change.

## Load a reference when you need detail

- Configuring a **model** — capabilities, attached tools, system prompt, reasoning:
  `references/model-config.md`. **Read it before setting capabilities** — they are
  gated by TWO dicts and the wrong combination silently enables or disables tools.
- Ready **recipes** (a fast diagram/chart model, duplicating a model, a low-latency
  generation model): `references/recipes.md`.
- **Other kinds** (tool / skill / prompt / function) and who can do what:
  `references/kinds.md`.

## Non-negotiables

- Never guess a model's capability flags — read `model-config.md`.
- For any **mechanical generation** model (diagrams, formatting, extraction), set
  `params.reasoning_effort: "low"` — high reasoning makes models over-deliberate and
  over-call tools; low was ~25× faster with identical output in testing.
- `function` create/update/delete is **admin-only**. If the user is not an admin,
  say so plainly and don't attempt it.
- Making anything **shared/public** requires admin — Open WebUI will refuse it for a
  regular user. Report the refusal; do not retry.
