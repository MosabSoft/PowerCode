<div align="center">
  <img src="assets/logo.svg" width="84" height="84" alt="PowerCode Logo" />
  <h1>PowerCode</h1>
  <p><strong>Visual Engineering Toolkit for Google Antigravity</strong></p>
  <p>
    <a href="https://github.com/MosabSoft/powercode/releases"><img src="https://img.shields.io/badge/version-v1.0.0-6366f1?style=flat-square" alt="Version v1.0.0" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-34d399?style=flat-square" alt="Apache 2.0 License" /></a>
    <img src="https://img.shields.io/badge/languages-10%20UI%20Languages-38bdf8?style=flat-square" alt="10 UI Languages" />
    <img src="https://img.shields.io/badge/AST-Local%200%20Tokens-818cf8?style=flat-square" alt="Local AST" />
  </p>
</div>

PowerCode (`dev-powerpack`) is an all-in-one local-first engineering plugin for Google Antigravity combining AST codebase visualization, focused context bundling, deterministic SVG architecture diagrams, minimalist code review, and always-on coding guardrails across **10 UI languages**.

---

## Features & How Each Tool Triggers

| Tool / Skill | Activation Mode | Needs Manual Call? | What It Does |
|---|---|---|---|
| **Architecture Map (`graphify-map`)** | Auto Skill + Local UI (0 tokens) | Optional (auto in Chat or **Map -> Build Map**) | Parses local code via Tree-sitter AST into interactive caller/callee & God-Hub graphs. |
| **Context Packer** | Manual UI Only (0 tokens) | Yes (**Context** tab) | Bundles selected project files, `GRAPH_REPORT.md`, and node relations with a live `~token` counter. |
| **Archify Diagrams (`archify-diagrams`)** | Auto Skill + Local Viewer | Auto on diagram requests, or Draft via **Diagrams** tab | Generates deterministic zoomable SVG diagrams (`archify-out/*.html`) via `bin/archify_render.mjs`. |
| **Audit & Report (`ponytail-review`)** | Auto Skill + Audit Tab | Auto on bloat reviews, or Draft via **Audit & Report** tab | Flags over-engineering, dead wrappers & stdlib replacements without weakening validation or security. |
| **Doc Compression (`caveman-compress`)** | Auto Skill (Docs/RAG only) | Auto on doc/RAG shrinking requests | Shrinks `.md` docs & RAG notes (~40–58% fewer tokens). Never touches source code. |
| **Minimalist Guardrail (`AGENTS.md`)** | Always-On Rule | Never (always active) | Enforces minimal, safe, stdlib-first code on every agent edit automatically. |

> **Safe Chat Control:** Actions in the UI never auto-submit prompts to Chat without your consent. Clicking review/diagram actions opens an editable **Draft Review Modal** where you can **Copy**, **Attach Context Quietly**, or **Send to Chat**.

---

## Installation (One Step)

### Prerequisites
- Python 3.10+
- Node.js 18+ *(optional — required only for rendering interactive Archify SVG diagrams)*

### Windows (PowerShell)
```powershell
git clone https://github.com/MosabSoft/powercode "$env:USERPROFILE\.gemini\config\plugins\dev-powerpack"
cd "$env:USERPROFILE\.gemini\config\plugins\dev-powerpack"
.\install.ps1
```

### macOS / Linux
```bash
git clone https://github.com/MosabSoft/powercode ~/.gemini/config/plugins/dev-powerpack
cd ~/.gemini/config/plugins/dev-powerpack
chmod +x install.sh && ./install.sh
```

Then reload Google Antigravity to load the `graphify` and `graphify_ui` MCP servers.

---

## Keyboard Shortcuts

- `1` – `5`: Switch tabs (Guide, Map, Context, Diagrams, Audit & Report)
- `/`: Focus search box (in Map or Context)
- `Esc`: Close open modals, inspector, or exit fullscreen

---

## Supported UI Languages
Arabic (`العربية` RTL), English, Spanish, French, German, Portuguese, Russian, Chinese, Japanese, and Korean.

---

## العربية (نظرة سريعة)

**PowerCode** إضافة هندسية متكاملة لـ Google Antigravity تمنحك 6 أدوات في مكان واحد:
1. **خريطة البنية (`graphify-map`)**: فهرسة محلية لملفات المشروع بـ Tree-sitter AST بصفر توكن.
2. **مُجمّع السياق (`Context Packer`)**: حزم ملفات مركزة + علاقات العقد + عداد توكنز حي جاهزة للنسخ أو الشات.
3. **المخططات التفاعلية (`archify-diagrams`)**: توليد ومعاينة مخططات SVG قابلة للتكبير والبحث والتصدير.
4. **الفحص والتقرير (`ponytail-review`)**: فحص التعقيد والكود الميت مع حماية التحقق والأمان، وعرض `GRAPH_REPORT.md` للنسخ الفوري.
5. **ضغط التوثيق (`caveman-compress`)**: تقليص ملفات `.md` والـ RAG بنسبة 40–58% (للمستندات فقط).
6. **الحارس التلقائي (`AGENTS.md`)**: قاعدة دائمة تعمل بالخلفية لمنع التعقيد الزائد أثناء كتابة الكود.

### التثبيت على ويندوز
```powershell
.\install.ps1
```
ثم أعد تشغيل أو تحديث نافذة Antigravity.

---

## License & Attribution
Licensed under the **Apache License 2.0** — see [LICENSE](LICENSE) and [NOTICE](NOTICE) for full third-party credits.
