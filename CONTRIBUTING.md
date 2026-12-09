# Contributing to PowerCode

Contributions are welcome!

1. Fork the repository and create a feature branch.
2. Keep changes minimal, direct, and grounded in `rules/AGENTS.md`:
   - Avoid unnecessary wrapper abstractions or unused config knobs.
   - Keep `ui/graph_viewer.html` self-contained (MCP App resources cannot load external local `<script>` files).
   - Preserve all path-traversal and safety checks (`_safe_project_file`).
3. Do not commit `.venv/`, `.data/`, `mcp_config.json`, or generated `graphify-out/` / `archify-out/` artifacts.
4. Open a pull request describing what changed and how it was verified.
