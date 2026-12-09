# Third-Party Notices & Licenses

This plugin integrates and adapts concepts, prompts, and tooling from the following open-source projects:

1. **Ponytail** (`https://github.com/dietrichgebert/ponytail`)
   - License: **MIT License**
   - Role in plugin: Minimalist engineering rules (`rules/AGENTS.md`) and code-complexity review workflow (`skills/ponytail-review/SKILL.md`).

2. **Graphify** (`https://github.com/Graphify-Labs/graphify`)
   - License: **Apache License 2.0**
   - Role in plugin: Local AST-based codebase knowledge graph CLI and MCP server (`mcp_config.json`, `skills/graphify-map/SKILL.md`).

3. **Caveman Compression** (`https://github.com/wilpel/caveman-compression`)
   - License: **MIT License**
   - Role in plugin: Semantic token-compression specification (`skills/caveman-compress/SKILL.md`).

4. **Archify** (`https://github.com/tt-a1i/archify`)
   - License: **MIT / Apache License 2.0**
   - Role in plugin: Typed JSON-IR to deterministic interactive HTML/SVG diagram workflow (`skills/archify-diagrams/SKILL.md`, `bin/archify_render.mjs`).
