# Recipes

## Fast diagram / chart model

A purpose-built generator: a fast base, low reasoning, the skill runner attached,
and everything a generator doesn't need turned off (including `notes`, so output
can't be routed into a note instead of the reply).

```json
{
  "id": "chart-creator",
  "name": "Chart Creator",
  "base_model_id": "minimax-m3",
  "params": {
    "reasoning_effort": "low",
    "system": "You generate charts and diagrams. Use your Agent Skills tools: load_skill(\"diagram-design\"), fetch the skill files once, then return the diagram as a SINGLE inline ```html block. Never save to a file or a note."
  },
  "meta": {
    "description": "Fast diagram/chart generator (diagram-design skill).",
    "toolIds": ["skill_runner"],
    "capabilities": {
      "builtin_tools": true, "web_search": true, "memory": true,
      "citations": true, "status_updates": true,
      "vision": false, "file_upload": false, "file_context": false,
      "image_generation": false, "code_interpreter": false, "terminal": false
    },
    "builtinTools": { "notes": false, "knowledge": false, "chats": false, "subagents": false }
  }
}
```

Why each piece: fast base + `reasoning_effort: low` = ~25× faster with identical
output; `toolIds: ["skill_runner"]` gives it the diagram skill; `notes: false`
stops the write-to-note detour; `web_search` + `memory` + `time` (left default-on)
cover live data, per-user branding, and dates for timelines.

## Duplicate an existing model

1. `owui_get("model", "<source-id>")`.
2. Change `id` and `name` in the returned config.
3. `owui_create("model", <edited config>)`.

## Low-latency generation model (any kind of mechanical output)

The single highest-leverage setting is `params.reasoning_effort: "low"`. Add it to
any model whose job is to produce structured output rather than deliberate.
`owui_update("model", "<id>", { "params": { "reasoning_effort": "low" } })`.

## Attach / detach a tool on a model

Tools are attached by id in `meta.toolIds`:
`owui_update("model", "<id>", { "meta": { "toolIds": ["skill_runner", "owui_control_plane"] } })`.
(`owui_update` deep-merges, but `toolIds` is a list — pass the FULL desired list,
since lists are replaced, not merged.)
