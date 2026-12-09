---
name: archify-diagrams
description: >-
  Generate deterministic, self-contained interactive HTML/SVG technical diagrams
  (architecture, sequence, data-flow, workflow, lifecycle) grounded in real
  repository code and Graphify AST facts. Output compiles via archify_render.mjs
  into <project>/archify-out/*.html for instant preview in PowerCode's Diagrams tab.
---

# Archify-Style Deterministic Diagrams

Separate **semantic analysis** (done by the agent from real files/Graphify) from **deterministic SVG/HTML rendering** (done by `archify_render.mjs`). Never write raw hand-coded SVG coordinates inside chat replies when producing a project diagram.

## Renderer Location
- **Windows:** `%USERPROFILE%\.gemini\config\plugins\dev-powerpack\bin\archify_render.mjs`
- **macOS / Linux:** `~/.gemini/config/plugins/dev-powerpack/bin/archify_render.mjs`
- Requires Node.js (`node`) with zero third-party npm packages.

## Workflow
1. **Inspect evidence first:** Read key files or query `graphify` (`god_nodes`, `get_neighbors`) so every node, file reference, and arrow corresponds to real code in the target project.
2. **Write typed JSON IR** to `<project>/archify-out/<diagram-name>.ir.json`:
```json
{
  "title": "Authentication Flow",
  "summary": "How requests pass token validation before reaching API handlers.",
  "type": "sequence",
  "nodes": [
    { "id": "client", "label": "Web Client", "group": "Frontend", "file": "src/api.ts" },
    { "id": "auth", "label": "AuthMiddleware", "group": "Backend", "file": "src/auth.ts" }
  ],
  "edges": [
    { "from": "client", "to": "auth", "label": "POST /login + JWT" }
  ]
}
```
Supported `type` values: `"architecture"`, `"sequence"`, `"data-flow"`, `"workflow"`, `"lifecycle"`.
3. **Compile atomically** (only when user requests or permits CLI execution; otherwise provide the JSON IR and exact command):
```powershell
node "$env:USERPROFILE\.gemini\config\plugins\dev-powerpack\bin\archify_render.mjs" "<project>\archify-out\<name>.ir.json" "<project>\archify-out\<name>.html"
```
4. Once `<project>/archify-out/<name>.html` is generated, the user can preview and export it (`SVG` / `PNG`) directly in PowerCode's **Diagrams** tab.
