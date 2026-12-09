---
name: caveman-compress
description: >-
  Compress verbose documentation, specifications, prompts, or memory/RAG notes
  using Caveman Compression rules to cut token usage by ~40-58% while keeping
  all facts, names, numbers, and constraints intact. Use when asked to shrink
  context files, system prompts, or reference docs for LLM consumption.
---

# Caveman Compression (`SPEC.md` Rules)

LLMs predict grammar and filler words automatically; only concrete facts, entities, actions, and constraints carry unique information.

## Compression Rules
1. **Strip connectives & filler:** Drop *therefore, however, because, in order to, additionally, basically*, and redundant articles/auxiliaries.
2. **Short atomic sentences:** Aim for 2–5 words per sentence, one thought per sentence.
3. **Action verbs:** Prefer direct verbs (*do, make, fix, check, run, return*) over corporate nouns (*facilitate, implementation, optimization*).
4. **Be concrete:** Keep explicit values (e.g., `"test 5, test 6"`) instead of vague summaries.
5. **Active voice:** Write `"Router checks IP"` instead of `"IP is checked by router"`.
6. **Preserve critical data verbatim:** Never alter numbers, limits, sizes, identifiers, file paths, code blocks, URLs, CLI flags, or strict constraints.

## Hard Safety Boundaries
- **DO NOT** compress executable source code, JSON/YAML/TOML schemas, regexes, or SQL queries.
- **DO NOT** output caveman-style prose in normal user-facing replies unless the user explicitly asks for compressed output.
- Best targets: RAG chunks, long API/architecture docs, system prompt drafts, and agent memory/reference notes.
