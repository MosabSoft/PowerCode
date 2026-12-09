---
name: ponytail-review
description: >-
  Review code, diffs, or proposed designs exclusively for over-engineering,
  unnecessary abstractions, reinvented standard-library functions, dead
  flexibility, and avoidable dependencies. Use when the user asks to simplify,
  audit, or review code bloat before or after changes.
---

# Ponytail Over-Engineering Review

Inspect the target files or diff with a strict minimalist lens: **"The best code is the code never written."**

## Checklist
1. **Unrequested Scope:** Flag options, feature flags, config knobs, or extension points nobody asked for.
2. **Dead Abstractions:** Flag single-use wrappers, pass-through classes, redundant DTO/type conversions, and premature interfaces.
3. **Reinvented Primitives:** Flag custom helpers that duplicate language built-ins, standard library functions, or already-installed dependencies.
4. **Diff Bloat:** Check if the same behavior can be expressed in fewer lines with shallower nesting and existing codebase utilities.

## Safety Guardrails
Never recommend removing:
- Validation at trust boundaries (user input, API payloads, file/DB boundaries)
- Error handling that prevents silent failures or data loss
- Security checks, auth guards, or accessibility attributes
- Requirements explicitly requested by the user

## Output Format
List each finding concisely with:
- **Location:** file path and line range
- **Bloat:** what is unnecessary
- **Simplification:** concrete smaller replacement (or deletion)
