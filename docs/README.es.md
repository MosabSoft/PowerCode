<div align="center">
  <img src="../assets/logo.svg" width="84" height="84" alt="PowerCode Logo" />
  <h1>PowerCode</h1>
  <p><strong>Kit de herramientas visuales de ingeniería para Google Antigravity</strong></p>
  <p>
    <a href="https://github.com/MosabSoft/powercode/releases"><img src="https://img.shields.io/badge/version-v1.0.0-6366f1?style=flat-square" alt="Version v1.0.0" /></a>
    <a href="../LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-34d399?style=flat-square" alt="Apache 2.0 License" /></a>
    <img src="https://img.shields.io/badge/languages-10%20UI%20Languages-38bdf8?style=flat-square" alt="10 UI Languages" />
    <img src="https://img.shields.io/badge/AST-Local%200%20Tokens-818cf8?style=flat-square" alt="Local AST" />
  </p>
  <p>
    <a href="../README.md">English</a> ·
    <a href="README.ar.md">العربية</a> ·
    <strong>Español</strong>
  </p>
</div>

**PowerCode** (`dev-powerpack`) es un plugin local-first para Google Antigravity que combina visualización de arquitectura AST, empaquetado de contexto, diagramas SVG interactivos, auditoría minimalista de código y reglas automáticas en **10 idiomas de interfaz**.

---

## Funciones y cómo se activa cada herramienta

| Herramienta / Skill | Modo de activación | ¿Requiere llamada manual? | Qué hace |
|---|---|---|---|
| **Mapa de Arquitectura (`graphify-map`)** | Skill automático + UI local (0 tokens) | Opcional (auto en Chat o **Map -> Build Map**) | Analiza el código localmente con Tree-sitter AST creando grafos interactivos y hubs. |
| **Empaquetador de Contexto (`Context Packer`)** | Solo UI manual (0 tokens) | Sí (pestaña **Context**) | Agrupa archivos elegidos, `GRAPH_REPORT.md` y relaciones con contador `~tokens` en vivo. |
| **Diagramas Archify (`archify-diagrams`)** | Skill automático + Visor local | Auto al pedir diagramas, o borrador en **Diagrams** | Genera diagramas SVG interactivos con zoom y búsqueda (`archify-out/*.html`). |
| **Auditoría y Reporte (`ponytail-review`)** | Skill automático + Pestaña Audit | Auto al revisar código, o borrador en **Audit & Report** | Detecta complejidad innecesaria y código muerto sin debilitar validaciones ni seguridad. |
| **Compresión de Docs (`caveman-compress`)** | Skill automático (solo `.md` / RAG) | Auto al pedir comprimir documentación | Reduce archivos `.md` y notas RAG (~40–58% menos tokens) sin tocar código fuente. |
| **Regla Minimalista (`AGENTS.md`)** | Regla siempre activa | Nunca (siempre activa) | Mantiene el código limpio y directo automáticamente en cada edición del agente. |

> **Control seguro de Chat:** La interfaz nunca envía mensajes automáticamente al Chat sin tu confirmación. Cada acción abre un **modal de borrador editable** para **Copiar**, **Adjuntar en silencio** o **Enviar al Chat**.

---

## Capturas de pantalla

| Guía interactiva y temas Glass | Mapa de arquitectura AST local |
|---|---|
| ![Guide](../assets/screenshots/guide.jpg) | ![Map](../assets/screenshots/map.jpg) |

| Empaquetador de Contexto | Auditoría y Reporte de Arquitectura |
|---|---|
| ![Context](../assets/screenshots/context.jpg) | ![Audit](../assets/screenshots/audit.png) |

<details>
<summary>Más capturas (Diagramas Archify y soporte RTL en árabe)</summary>

| Diagramas Archify | Guía en árabe (RTL) | Auditoría en árabe |
|---|---|---|
| ![Diagrams](../assets/screenshots/diagrams.jpg) | ![Arabic Guide](../assets/screenshots/guide-ar.png) | ![Arabic Audit](../assets/screenshots/audit-ar.png) |

</details>

---

## Instalación en un paso

### Requisitos previos
- Python 3.10+
- Node.js 18+ *(opcional — solo necesario para renderizar diagramas SVG de Archify)*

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

Luego recarga Google Antigravity para activar los servidores MCP `graphify` y `graphify_ui`.

---

## Atajos de teclado

- `1` – `5`: Cambiar de pestaña (Guide, Map, Context, Diagrams, Audit & Report)
- `/`: Enfocar el cuadro de búsqueda (en Map o Context)
- `Esc`: Cerrar modales, inspector o salir de pantalla completa

---

## Licencia y atribuciones
Bajo licencia **Apache License 2.0** — consulta [LICENSE](../LICENSE) y [NOTICE](../NOTICE) para créditos de terceros.
