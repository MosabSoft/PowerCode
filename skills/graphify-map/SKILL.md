---
name: graphify-map
description: >-
  Build, update, or query a deterministic AST knowledge graph of a codebase
  using Graphify. Use when onboarding onto a multi-file repository, tracing
  cross-file dependencies, or initializing `graphify-out/graph.json` for the
  Graphify MCP server.
---

# Graphify Knowledge Graph Workflow

Graphify indexes code (via local Tree-sitter AST parsing), SQL schemas, configs, and docs into `graphify-out/graph.json` and `GRAPH_REPORT.md` so you can query architecture without blind full-repo reads.

## CLI Location (Isolated Plugin Venv)
Use the plugin's dedicated environment (no global Python pollution):
- **Windows:** `%USERPROFILE%\.gemini\config\plugins\dev-powerpack\.venv\Scripts\graphify.exe`
- **macOS / Linux:** `~/.gemini/config/plugins/dev-powerpack/.venv/bin/graphify`

## Building or Updating the Graph
> **Respect execution rules:** Only run CLI commands if the user asks or permits running commands; otherwise provide the exact command for the user to run.

From the target repository root (zero LLM/API key required):
```powershell
# Incremental AST code extraction + clustering:
& "$env:USERPROFILE\.gemini\config\plugins\dev-powerpack\.venv\Scripts\graphify.exe" update .

# Or full code-only extraction without LLM API calls:
& "$env:USERPROFILE\.gemini\config\plugins\dev-powerpack\.venv\Scripts\graphify.exe" extract . --code-only
```
*(Consider adding `graphify-out/` to `.gitignore` if the user does not want generated graph artifacts committed.)*

## Querying & Opening PowerCode UI via MCP Tools
When calling `open_graphify_ui` (or any Graphify MCP tool from a global server), **always pass the user's current active workspace directory as `project_path`** so PowerCode opens directly on the chat's active project rather than falling back to the last opened repo.

Once `<project>/graphify-out/graph.json` exists and the `graphify` MCP server is connected:
- `query_graph`: Semantic/subgraph search for a concept or feature
- `get_node`: Inspect details of a specific class, function, or file
- `get_neighbors`: Trace callers, callees, and direct dependencies
- `shortest_path`: Find how two symbols or modules connect
- `god_nodes` / `graph_stats`: Identify central hubs and repo metrics
