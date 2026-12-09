"""Graphify Explorer MCP App server for Antigravity (SEP-1865)."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import posixpath
import re
import shutil
import sys
import time
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp_types import CallToolResult, TextContent

APP_URI = "ui://graphify/viewer.html"
PLUGIN_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_HTML_PATH = PLUGIN_ROOT / "ui" / "graph_viewer.html"
DATA_DIR = PLUGIN_ROOT / ".data"


def _resolve_graphify_exe() -> Path | None:
    venv_exe = PLUGIN_ROOT / ".venv" / ("Scripts/graphify.exe" if os.name == "nt" else "bin/graphify")
    if venv_exe.is_file():
        return venv_exe
    found = shutil.which("graphify")
    return Path(found) if found else None


GRAPHIFY_EXE = _resolve_graphify_exe()

PANE_META = {
    "ui": {"resourceUri": APP_URI},
    "com.google.antigravity/ui": {
        "entrypoints": [
            {"type": "aux_pane", "title": "PowerCode"},
            {"type": "global", "title": "PowerCode"},
        ]
    },
}
APP_ONLY_META = {"ui": {"visibility": ["app"]}}

mcp = MCPServer("graphify_ui")


_GRAPH_STATS_CACHE: dict[str, tuple[int, int, bool, int, int]] = {}


def _is_plugin_source_repo(p: Path) -> bool:
    return (p / "src").is_dir() or (p / "package.json").is_file() or (p / "pyproject.toml").is_file()


def _is_internal_config_path(p: Path) -> bool:
    norm = str(p).replace("\\", "/").lower().rstrip("/")
    if norm.endswith("/system32") or "/.gemini/antigravity" in norm or "/.gemini/tmp" in norm or "/.gemini/cache" in norm:
        return True
    if "/.gemini/config/plugins/" in norm:
        return not _is_plugin_source_repo(p)
    return "/.gemini" in norm


def _recent_file() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR / "recent_projects.json"


def _detect_cwd_switch() -> str | None:
    """Return resolved CWD if it is a workspace folder that changed since last UI launch."""
    cwd = Path.cwd()
    if _is_internal_config_path(cwd) or not cwd.is_dir():
        return None
    resolved = str(cwd.resolve())
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    marker = DATA_DIR / "last_cwd.txt"
    prev = ""
    try:
        if marker.is_file():
            prev = marker.read_text(encoding="utf-8").strip()
    except Exception:
        prev = ""
    if prev.lower() != resolved.lower():
        try:
            marker.write_text(resolved, encoding="utf-8")
        except Exception:
            pass
        _save_recent(resolved)
        return resolved
    return None


def _load_recent() -> list[str]:
    f = _recent_file()
    if not f.exists():
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
        return [
            str(p)
            for p in data
            if isinstance(p, str) and not _is_internal_config_path(Path(p))
        ]
    except Exception:
        return []


def _save_recent(project_path: str) -> None:
    rp = Path(project_path).resolve()
    if _is_internal_config_path(rp):
        return
    norm = str(rp)
    items = [p for p in _load_recent() if p.lower() != norm.lower()]
    items.insert(0, norm)
    _recent_file().write_text(json.dumps(items[:25], indent=2), encoding="utf-8")


def _graph_json_path(project_path: Path) -> Path:
    out_dir = os.environ.get("GRAPHIFY_OUT", "graphify-out")
    out_path = Path(out_dir)
    if out_path.is_absolute():
        return out_path / "graph.json"
    return project_path / out_path / "graph.json"


def _quick_graph_stats(project_path: Path) -> tuple[bool, int, int]:
    gj = _graph_json_path(project_path)
    if not gj.is_file():
        return False, 0, 0
    key = str(gj)
    try:
        st = gj.stat()
        cached = _GRAPH_STATS_CACHE.get(key)
        if cached and cached[0] == st.st_mtime_ns and cached[1] == st.st_size:
            return cached[2], cached[3], cached[4]
        data = json.loads(gj.read_text(encoding="utf-8"))
        nodes = data.get("nodes") or []
        links = data.get("links") or data.get("edges") or []
        res = (True, len(nodes), len(links))
        _GRAPH_STATS_CACHE[key] = (st.st_mtime_ns, st.st_size, *res)
        return res
    except Exception:
        return True, 0, 0


def _load_github_studio_paths() -> list[Path]:
    paths: list[Path] = []
    gs_dir = DATA_DIR.parent / "github-studio"
    if not gs_dir.is_dir():
        return paths
    state_file = gs_dir / "studio_state.json"
    if state_file.is_file():
        try:
            data = json.loads(state_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                active = data.get("activeProjectPath")
                if isinstance(active, str) and active.strip():
                    paths.append(Path(active))
                for p in data.get("recentProjects") or []:
                    if isinstance(p, str) and p.strip():
                        paths.append(Path(p))
                prefs = data.get("preferences") or {}
                for root_str in prefs.get("customWorkspaceRoots") or []:
                    if isinstance(root_str, str) and root_str.strip():
                        root_p = Path(root_str)
                        if root_p.is_dir():
                            for child in sorted(root_p.iterdir(), key=lambda x: x.name.lower())[:100]:
                                if child.is_dir() and not child.name.startswith("."):
                                    paths.append(child)
        except Exception:
            pass
    recent_file = gs_dir / "recent_projects.json"
    if recent_file.is_file():
        try:
            data = json.loads(recent_file.read_text(encoding="utf-8"))
            if isinstance(data, list):
                for p in data:
                    if isinstance(p, str) and p.strip():
                        paths.append(Path(p))
        except Exception:
            pass
    return paths


def _load_workspace_roots() -> list[Path]:
    f = DATA_DIR / "workspace_roots.json"
    if not f.is_file():
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [Path(p) for p in data if isinstance(p, str) and p.strip()]
    except Exception:
        pass
    return []


def _health_status() -> dict[str, Any]:
    g_exe = _resolve_graphify_exe()
    renderer = PLUGIN_ROOT / "bin" / "archify_render.mjs"
    return {
        "graphify_ready": bool(g_exe and g_exe.is_file()),
        "node_ready": bool(shutil.which("node")),
        "renderer_ready": renderer.is_file(),
    }


def _discover_projects() -> list[dict[str, Any]]:
    candidates: list[Path] = []
    seen: set[str] = set()
    recent_rank: dict[str, int] = {}

    def add_candidate(p: Path, mark_recent: bool = False) -> None:
        try:
            rp = p.resolve()
        except Exception:
            return
        if _is_internal_config_path(rp):
            return
        key = str(rp).lower()
        if not rp.is_dir():
            return
        if mark_recent:
            recent_rank.setdefault(key, len(recent_rank))
        if key not in seen:
            seen.add(key)
            candidates.append(rp)

    for p_str in _load_recent():
        add_candidate(Path(p_str), mark_recent=True)

    cwd = Path.cwd()
    if not _is_internal_config_path(cwd):
        add_candidate(cwd, mark_recent=True)

    for idx, gs_path in enumerate(_load_github_studio_paths()):
        add_candidate(gs_path, mark_recent=(idx == 0))

    if not _is_internal_config_path(cwd):
        parent = cwd.parent
        parent_norm = str(parent).replace("\\", "/").lower().rstrip("/")
        if parent.is_dir() and parent_norm not in {"c:", "c:/users", "c:/windows", "/"} and not _is_internal_config_path(parent):
            try:
                for child in sorted(parent.iterdir(), key=lambda x: x.name.lower())[:200]:
                    name_low = child.name.lower()
                    if child.is_dir() and not name_low.startswith((".", "$")) and name_low not in {"system volume information", "new folder"}:
                        add_candidate(child)
            except Exception:
                pass

    for root_dir in _load_workspace_roots():
        if root_dir.is_dir() and not _is_internal_config_path(root_dir):
            try:
                for child in sorted(root_dir.iterdir(), key=lambda x: x.name.lower())[:200]:
                    if child.is_dir() and not child.name.startswith((".", "$")):
                        add_candidate(child)
            except Exception:
                pass

    plugins_dir = PLUGIN_ROOT.parent
    if plugins_dir.is_dir():
        try:
            for child in sorted(plugins_dir.iterdir(), key=lambda x: x.name.lower()):
                if child.is_dir() and _is_plugin_source_repo(child):
                    add_candidate(child)
        except Exception:
            pass

    results: list[dict[str, Any]] = []
    for cp in candidates:
        has_g, n_cnt, e_cnt = _quick_graph_stats(cp)
        results.append({
            "name": cp.name or str(cp),
            "path": str(cp),
            "has_graph": has_g,
            "nodes": n_cnt,
            "edges": e_cnt,
        })
    results.sort(key=lambda r: (recent_rank.get(r["path"].lower(), 10**6), not r["has_graph"], r["name"].lower()))
    return results


def _ok(text: str, structured: dict[str, Any]) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=text)],
        structuredContent=structured,
    )


def _err(text: str, structured: dict[str, Any] | None = None) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=text)],
        structuredContent=structured or {"ok": False, "error": text},
        isError=True,
    )


@mcp.resource(
    APP_URI,
    name="Graphify Explorer UI",
    description="Interactive visual knowledge graph explorer for Graphify.",
    mime_type="text/html;profile=mcp-app",
    meta={"ui": {"prefersBorder": False}},
)
def viewer_html() -> str:
    html_path = Path(os.environ.get("GRAPHIFY_APP_HTML", str(DEFAULT_HTML_PATH)))
    if not html_path.is_file():
        return "<html><body><p>Graphify UI bundle not found.</p></body></html>"
    return html_path.read_text(encoding="utf-8")


@mcp.tool(
    name="open_graphify_ui",
    title="PowerCode",
    description=(
        "Open the interactive PowerCode visual panel (AST map, Context Packer, "
        "Archify diagrams, and Ponytail audit & report). ALWAYS pass the user's active "
        "workspace directory as project_path when known so PowerCode opens on the current chat's project."
    ),
    meta=PANE_META,
)
def open_graphify_ui(project_path: str = "") -> CallToolResult:
    target = project_path.strip()
    if target:
        tp = Path(target).expanduser()
        if tp.is_dir():
            target = str(tp.resolve())
            _save_recent(target)
    else:
        switched_cwd = _detect_cwd_switch()
        if switched_cwd:
            target = switched_cwd
        else:
            recent = [p for p in _load_recent() if Path(p).is_dir()]
            if recent:
                target = recent[0]
            else:
                cwd = Path.cwd()
                if not _is_internal_config_path(cwd) and cwd.is_dir():
                    target = str(cwd.resolve())
                    _save_recent(target)
    projects = _discover_projects()
    if not target and projects:
        target = projects[0]["path"]
    return _ok(
        f"Opened PowerCode{f' for {target}' if target else ''}.",
        {"project_path": target, "projects": projects, "health": _health_status()},
    )


@mcp.tool(name="app_list_projects", meta=APP_ONLY_META)
def app_list_projects() -> CallToolResult:
    return _ok("Projects listed.", {"projects": _discover_projects()})


@mcp.tool(name="app_browse_folder", meta=APP_ONLY_META)
async def app_browse_folder(initial_dir: str = "") -> CallToolResult:
    start_dir = initial_dir.strip() if initial_dir and Path(initial_dir).is_dir() else str(Path.home())
    if os.name == "nt":
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "$d = New-Object System.Windows.Forms.FolderBrowserDialog; "
            f"$d.SelectedPath = '{start_dir.replace(chr(39), chr(39)*2)}'; "
            "$d.Description = 'Select Project Folder for PowerCode'; "
            "if ($d.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { Write-Output $d.SelectedPath }"
        )
        cmd = ["powershell", "-NoProfile", "-STA", "-Command", ps]
    elif sys.platform == "darwin":
        esc = start_dir.replace('"', '\\"')
        cmd = ["osascript", "-e", f'POSIX path of (choose folder with prompt "Select Project Folder for PowerCode" default location POSIX file "{esc}")']
    elif shutil.which("zenity"):
        cmd = ["zenity", "--file-selection", "--directory", f"--filename={start_dir}/", "--title=Select Project Folder for PowerCode"]
    elif shutil.which("kdialog"):
        cmd = ["kdialog", "--getexistingdirectory", start_dir]
    else:
        return _err("Native folder picker unavailable on this OS. Paste the folder path in the box instead.")

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout_b, _ = await asyncio.wait_for(proc.communicate(), timeout=120)
        selected = stdout_b.decode("utf-8", errors="replace").strip()
    except asyncio.TimeoutError:
        try:
            proc.kill()
        except Exception:
            pass
        return _ok("Cancelled.", {"cancelled": True, "path": ""})
    except Exception as exc:
        return _err(f"Browse failed: {exc}")

    if not selected:
        return _ok("Cancelled.", {"cancelled": True, "path": ""})
    resolved = str(Path(selected).resolve())
    _save_recent(resolved)
    return _ok(f"Selected {resolved}", {"cancelled": False, "path": resolved})


@mcp.tool(name="app_load_graph", meta=APP_ONLY_META)
def app_load_graph(
    project_path: str,
    search: str = "",
    community: str = "",
    max_nodes: int = 350,
) -> CallToolResult:
    proj = Path(project_path).expanduser()
    if not proj.is_dir():
        return _err(f"Directory not found: {project_path}")

    resolved_proj = proj.resolve()
    _save_recent(str(resolved_proj))

    gj = _graph_json_path(resolved_proj)
    if not gj.is_file():
        return _ok(
            "No graph built yet.",
            {"has_graph": False, "project_path": str(resolved_proj)},
        )

    try:
        raw = json.loads(gj.read_text(encoding="utf-8"))
    except Exception as exc:
        return _err(f"Failed to read graph.json: {exc}")

    raw_nodes = raw.get("nodes") or []
    raw_links = raw.get("links") or raw.get("edges") or []

    labels_map: dict[str, str] = {}
    labels_file = gj.parent / ".graphify_labels.json"
    if labels_file.is_file():
        try:
            ldata = json.loads(labels_file.read_text(encoding="utf-8"))
            if isinstance(ldata, dict):
                labels_map = {str(k): str(v) for k, v in ldata.items()}
        except Exception:
            pass

    deg: Counter[str] = Counter()
    valid_links: list[dict[str, str]] = []
    for l in raw_links:
        src = str(l.get("source", ""))
        tgt = str(l.get("target", ""))
        if not src or not tgt:
            continue
        deg[src] += 1
        deg[tgt] += 1
        valid_links.append({
            "source": src,
            "target": tgt,
            "relation": str(l.get("relation", l.get("type", "rel"))),
            "confidence": str(l.get("confidence", "")),
        })

    comm_counts: Counter[str] = Counter()
    files_set: set[str] = set()
    parsed_nodes: list[dict[str, Any]] = []
    for n in raw_nodes:
        nid = str(n.get("id", ""))
        if not nid:
            continue
        cid_raw = n.get("community")
        cid = str(cid_raw) if cid_raw is not None else "0"
        comm_label = labels_map.get(cid, f"Community {cid}")
        comm_counts[cid] += 1
        src_file = str(n.get("source_file", n.get("file", "")))
        if src_file:
            files_set.add(src_file)
        parsed_nodes.append({
            "id": nid,
            "label": str(n.get("label", n.get("name", nid))),
            "source_file": src_file,
            "file_type": str(n.get("file_type", n.get("type", ""))),
            "community": comm_label,
            "community_id": cid,
            "degree": deg[nid],
        })

    communities = [
        {"id": cid, "label": labels_map.get(cid, f"Community {cid}"), "count": cnt}
        for cid, cnt in comm_counts.most_common()
    ]

    god_nodes = sorted(parsed_nodes, key=lambda x: x["degree"], reverse=True)[:15]

    q = search.strip().lower()
    comm_filter = community.strip()
    filtered = parsed_nodes
    if comm_filter:
        filtered = [n for n in filtered if n["community_id"] == comm_filter]
    if q:
        filtered = [
            n for n in filtered
            if q in n["label"].lower() or q in n["source_file"].lower() or q in n["id"].lower()
        ]

    cap = max(50, min(800, int(max_nodes or 350)))
    filtered.sort(key=lambda x: x["degree"], reverse=True)
    shown_nodes = filtered[:cap]
    shown_ids = {n["id"] for n in shown_nodes}
    shown_links = [l for l in valid_links if l["source"] in shown_ids and l["target"] in shown_ids]

    report_path = gj.parent / "GRAPH_REPORT.md"
    report_excerpt = ""
    if report_path.is_file():
        try:
            report_excerpt = report_path.read_text(encoding="utf-8", errors="replace")[:16000]
        except Exception:
            pass

    return _ok(
        f"Loaded {len(shown_nodes)} nodes.",
        {
            "has_graph": True,
            "project_path": str(resolved_proj),
            "stats": {
                "total_nodes": len(parsed_nodes),
                "total_edges": len(valid_links),
                "shown_nodes": len(shown_nodes),
                "shown_edges": len(shown_links),
                "communities": len(communities),
                "files": len(files_set),
            },
            "communities": communities,
            "god_nodes": god_nodes,
            "nodes": shown_nodes,
            "links": shown_links,
            "report_excerpt": report_excerpt,
        },
    )


_STATIC_IGNORE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "graphify-out", ".venv", "venv",
    "__pycache__", ".vscode", ".idea", "dist", "build", ".next", ".nuxt", ".cache",
}
_HTML_EXTS = {".html", ".htm", ".xhtml", ".ejs", ".jinja", ".jinja2", ".tpl", ".pug"}
_CSS_EXTS = {".css", ".scss", ".sass", ".less"}
_CODE_EXTS = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".json", ".yaml", ".yml", ".toml", ".xml", ".sql", ".sh", ".ps1", ".py"}
_DOC_EXTS = {".md", ".mdx", ".txt", ".rst"}
_ASSET_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico", ".avif", ".mp4", ".webm", ".woff", ".woff2", ".ttf", ".eot"}


class _HtmlLinkScanner(HTMLParser):
    """Lightweight HTML scanner for refs, section IDs, and class tokens."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[tuple[str, str]] = []
        self.tokens: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        tag_l = tag.lower()
        for key in ("href", "src", "poster", "data-src"):
            val = (attr_map.get(key) or "").strip()
            if not val or val.startswith(("#", "http://", "https://", "mailto:", "tel:", "data:", "javascript:")):
                continue
            clean = val.split("#", 1)[0].split("?", 1)[0].strip()
            if not clean:
                continue
            if tag_l == "link":
                rel_attr = (attr_map.get("rel") or "").lower()
                kind = "references_stylesheet" if "stylesheet" in rel_attr or clean.lower().endswith(tuple(_CSS_EXTS)) else "references_asset"
            elif tag_l == "script":
                kind = "references_script"
            elif tag_l == "a":
                kind = "links_to_page"
            else:
                kind = "references_asset"
            self.refs.append((clean, kind))

        el_id = (attr_map.get("id") or "").strip()
        if el_id:
            self.tokens.add(f"#{el_id}")
        cls_raw = (attr_map.get("class") or "").strip()
        for cls in cls_raw.split():
            if cls:
                self.tokens.add(f".{cls}")


def _static_id(prefix: str, value: str) -> str:
    digest = hashlib.sha1(f"{prefix}:{value}".encode("utf-8")).hexdigest()[:10]
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")[:48] or prefix
    return f"{prefix}_{slug}_{digest}"


def _resolve_rel_ref(base_rel: str, ref: str, known_files: set[str]) -> str | None:
    ref_norm = ref.replace("\\", "/")
    if ref_norm.startswith("/"):
        cand = posixpath.normpath(ref_norm.lstrip("/"))
    else:
        parent = posixpath.dirname(base_rel)
        cand = posixpath.normpath(posixpath.join(parent, ref_norm) if parent else ref_norm)
    if cand in known_files:
        return cand
    if ref_norm.lstrip("./") in known_files:
        return ref_norm.lstrip("./")
    return None


def _build_static_fallback_graph(project_path: Path) -> tuple[bool, str]:
    """Build a deterministic structural graph for HTML/CSS/asset/doc projects when AST extract finds 0 nodes."""
    files: list[tuple[str, Path, str]] = []
    for root, dirs, filenames in os.walk(project_path):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d.lower() not in _STATIC_IGNORE_DIRS)
        for fname in sorted(filenames):
            if fname.startswith("."):
                continue
            fpath = Path(root) / fname
            rel = fpath.relative_to(project_path).as_posix()
            ext = fpath.suffix.lower()
            if ext in _HTML_EXTS:
                ftype = "document"
            elif ext in _CSS_EXTS or ext in _CODE_EXTS:
                ftype = "code"
            elif ext in _DOC_EXTS:
                ftype = "document"
            elif ext in _ASSET_EXTS:
                ftype = "image"
            else:
                continue
            files.append((rel, fpath, ftype))
            if len(files) >= 500:
                break
        if len(files) >= 500:
            break

    if not files:
        return False, (
            "This folder has no source, HTML, CSS, or documentation files yet. "
            "Add project files first, then click Build Knowledge Graph."
        )

    import networkx as nx
    from graphify.analyze import god_nodes as _god_nodes
    from graphify.cluster import cluster as _cluster
    from graphify.export import to_json as _to_json
    from graphify.extractors.css import css_selectors

    G = nx.Graph(schema_version=1, graphify_version="0.9.126", static_fallback=True)
    known_files = {rel for rel, _, _ in files}
    file_node_ids: dict[str, str] = {}
    folder_node_ids: dict[str, str] = {}

    for rel, _, ftype in files:
        nid = _static_id("file", rel)
        file_node_ids[rel] = nid
        G.add_node(
            nid,
            label=Path(rel).name or rel,
            source_file=rel,
            source_location="L1",
            file_type=ftype,
            _origin="ast",
        )
        parent = posixpath.dirname(rel)
        if parent:
            fnid = folder_node_ids.get(parent)
            if not fnid:
                fnid = _static_id("dir", parent)
                folder_node_ids[parent] = fnid
                G.add_node(
                    fnid,
                    label=f"{posixpath.basename(parent) or parent}/",
                    source_file=parent,
                    source_location="L1",
                    file_type="code",
                    _origin="ast",
                )
            G.add_edge(fnid, nid, relation="contains_file", confidence="EXTRACTED", weight=1.0)

    html_tokens_by_file: dict[str, set[str]] = {}
    selector_nodes: dict[str, list[tuple[str, str]]] = {}

    for rel, fpath, _ in sorted(files, key=lambda item: (0 if item[1].suffix.lower() in _HTML_EXTS else 1, item[0])):
        ext = fpath.suffix.lower()
        if ext in _HTML_EXTS:
            try:
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            scanner = _HtmlLinkScanner()
            try:
                scanner.feed(text)
            except Exception:
                pass
            html_tokens_by_file[rel] = scanner.tokens
            src_nid = file_node_ids[rel]
            for ref, kind in scanner.refs:
                tgt_rel = _resolve_rel_ref(rel, ref, known_files)
                if tgt_rel and tgt_rel in file_node_ids:
                    G.add_edge(src_nid, file_node_ids[tgt_rel], relation=kind, confidence="EXTRACTED", weight=1.0)

        elif ext in _CSS_EXTS:
            try:
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            css_nid = file_node_ids[rel]
            for m in re.finditer(r"url\(\s*['\"]?([^)'\"\s]+)['\"]?\s*\)|@import\s+['\"]([^'\"]+)['\"]", text):
                ref = (m.group(1) or m.group(2) or "").strip()
                if not ref or ref.startswith(("http://", "https://", "data:")):
                    continue
                tgt_rel = _resolve_rel_ref(rel, ref.split("#", 1)[0].split("?", 1)[0], known_files)
                if tgt_rel and tgt_rel in file_node_ids:
                    G.add_edge(css_nid, file_node_ids[tgt_rel], relation="references_asset", confidence="EXTRACTED", weight=1.0)

            seen_sel: set[str] = set()
            all_tokens = set().union(*html_tokens_by_file.values()) if html_tokens_by_file else set()
            raw_sels = css_selectors(text)
            prioritized: list[tuple[str, int]] = []
            rest: list[tuple[str, int]] = []
            for sel, line in raw_sels:
                if sel in seen_sel:
                    continue
                seen_sel.add(sel)
                (prioritized if sel in all_tokens else rest).append((sel, line))
            for sel, line in (prioritized + rest)[:60]:
                snid = _static_id("sel", f"{rel}:{sel}")
                G.add_node(
                    snid,
                    label=sel,
                    source_file=rel,
                    source_location=f"L{line}",
                    file_type="code",
                    _origin="ast",
                )
                G.add_edge(css_nid, snid, relation="defines_selector", confidence="EXTRACTED", weight=1.0)
                selector_nodes.setdefault(sel, []).append((snid, rel))

        elif ext in _DOC_EXTS:
            try:
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            doc_nid = file_node_ids[rel]
            for m in re.finditer(r"\[[^\]]+\]\(([^)#\s]+)", text):
                tgt_rel = _resolve_rel_ref(rel, m.group(1), known_files)
                if tgt_rel and tgt_rel in file_node_ids:
                    G.add_edge(doc_nid, file_node_ids[tgt_rel], relation="links_to_file", confidence="EXTRACTED", weight=1.0)

    for html_rel, tokens in html_tokens_by_file.items():
        html_nid = file_node_ids[html_rel]
        for tok in tokens:
            for snid, _ in selector_nodes.get(tok, ()):
                G.add_edge(html_nid, snid, relation="uses_selector", confidence="EXTRACTED", weight=1.0)

    gj = _graph_json_path(project_path)
    out_dir = gj.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    communities = _cluster(G, cache_dir=out_dir)
    labels: dict[int, str] = {}
    for cid, node_ids in communities.items():
        exts: Counter[str] = Counter()
        for nid in node_ids:
            sf = str(G.nodes[nid].get("source_file", ""))
            ext = Path(sf).suffix.lower()
            if ext:
                exts[ext] += 1
            elif sf:
                exts[Path(sf).name] += 1
        top = exts.most_common(1)[0][0] if exts else f"group {cid}"
        if top in _HTML_EXTS:
            labels[cid] = "HTML & Pages"
        elif top in _CSS_EXTS:
            labels[cid] = "Styles & Selectors"
        elif top in _ASSET_EXTS:
            labels[cid] = "Media & Assets"
        elif top in _DOC_EXTS:
            labels[cid] = "Documentation"
        else:
            labels[cid] = f"{top} ({len(node_ids)})"

    _to_json(G, communities, str(gj), force=True, community_labels=labels)
    (out_dir / ".graphify_labels.json").write_text(
        json.dumps({str(k): v for k, v in labels.items()}, indent=2),
        encoding="utf-8",
    )

    try:
        gods = _god_nodes(G) if G.number_of_edges() > 0 else []
    except Exception:
        gods = []

    report_lines = [
        f"# PowerCode Report: {project_path.name}",
        "",
        "Built with deterministic web/asset structure indexing (HTML, CSS selectors, media, and file links).",
        "",
        f"- **Nodes:** {G.number_of_nodes()}",
        f"- **Edges:** {G.number_of_edges()}",
        f"- **Communities:** {len(communities)}",
        f"- **Files indexed:** {len(files)}",
        "",
    ]
    if gods:
        report_lines.append("## Top Hubs")
        for g in gods[:10]:
            report_lines.append(f"- `{g.get('label', g.get('id', ''))}` ({g.get('degree', 0)} edges) — `{g.get('source_file', '')}`")
        report_lines.append("")
    (out_dir / "GRAPH_REPORT.md").write_text("\n".join(report_lines), encoding="utf-8")
    return True, f"Indexed {len(files)} files ({G.number_of_nodes()} nodes, {G.number_of_edges()} edges)."


@mcp.tool(name="app_build_graph", meta=APP_ONLY_META)
async def app_build_graph(project_path: str, mode: str = "code-only") -> CallToolResult:
    proj = Path(project_path).expanduser()
    if not proj.is_dir():
        return _err(f"Directory not found: {project_path}")
    resolved_proj = proj.resolve()
    _save_recent(str(resolved_proj))

    g_exe = _resolve_graphify_exe()
    if not g_exe or not g_exe.is_file():
        return _err("graphify CLI not found. Run install.ps1 (Windows) or install.sh (macOS/Linux) to set up .venv.")

    gj_path = _graph_json_path(resolved_proj)
    is_static_prev = False
    if mode == "update" and gj_path.is_file():
        try:
            is_static_prev = bool(json.loads(gj_path.read_text(encoding="utf-8")).get("graph", {}).get("static_fallback"))
        except Exception:
            is_static_prev = False

    if mode == "update" and gj_path.is_file() and not is_static_prev:
        cmd = [str(g_exe), "update", str(resolved_proj)]
    else:
        cmd = [str(g_exe), "extract", str(resolved_proj), "--code-only"]

    t0 = time.monotonic()
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=str(resolved_proj),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=180)
    except asyncio.TimeoutError:
        try:
            proc.kill()
        except Exception:
            pass
        return _err("Graphify build timed out after 180s.")
    except Exception as exc:
        return _err(f"Failed to run graphify: {exc}")

    elapsed_ms = int((time.monotonic() - t0) * 1000)
    stdout_txt = stdout_b.decode("utf-8", errors="replace")
    stderr_txt = stderr_b.decode("utf-8", errors="replace")
    if proc.returncode != 0:
        err_msg = (stderr_txt or stdout_txt or f"Exit code {proc.returncode}").strip()[:1500]
        err_low = err_msg.lower()
        if "graph is empty" in err_low or "extraction produced no nodes" in err_low or "no files" in err_low:
            try:
                ok, fb_msg = await asyncio.to_thread(_build_static_fallback_graph, resolved_proj)
            except Exception as exc:
                ok, fb_msg = False, f"Static graph fallback failed: {exc}"
            elapsed_ms = int((time.monotonic() - t0) * 1000)
            if ok:
                _GRAPH_STATS_CACHE.pop(str(_graph_json_path(resolved_proj)), None)
                return _ok(
                    f"Graph built in {elapsed_ms} ms.",
                    {"ok": True, "duration_ms": elapsed_ms, "stdout": fb_msg},
                )
            return _err(fb_msg, {"ok": False, "error": fb_msg, "duration_ms": elapsed_ms})
        return _err(err_msg, {"ok": False, "error": err_msg, "duration_ms": elapsed_ms})

    _GRAPH_STATS_CACHE.pop(str(_graph_json_path(resolved_proj)), None)
    return _ok(
        f"Graph built in {elapsed_ms} ms.",
        {"ok": True, "duration_ms": elapsed_ms, "stdout": stdout_txt[-2000:]},
    )


_CONTEXT_IGNORE_DIRS = _STATIC_IGNORE_DIRS | {"archify-out", "coverage", "__pypackages__", "target"}
_BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".avif", ".bmp", ".mp4", ".webm", ".mp3", ".wav",
    ".woff", ".woff2", ".ttf", ".otf", ".eot", ".zip", ".tar", ".gz", ".7z", ".exe", ".dll", ".pyd",
    ".so", ".dylib", ".pdf", ".pyc", ".pyo", ".lockb",
}


def _safe_project_file(resolved_proj: Path, rel_path: str) -> Path | None:
    rel = (rel_path or "").strip()
    if not rel or Path(rel).is_absolute():
        return None
    try:
        candidate = (resolved_proj / rel).resolve()
    except Exception:
        return None
    if not candidate.is_relative_to(resolved_proj) or not candidate.is_file():
        return None
    return candidate


def _compact_code_text(txt: str) -> str:
    lines = [ln.rstrip() for ln in txt.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


@mcp.tool(name="app_list_project_files", meta=APP_ONLY_META)
def app_list_project_files(project_path: str, query: str = "", limit: int = 250) -> CallToolResult:
    proj = Path(project_path).expanduser()
    if not proj.is_dir():
        return _err(f"Directory not found: {project_path}")
    resolved_proj = proj.resolve()
    q = query.strip().lower()
    cap = max(20, min(600, int(limit or 250)))
    items: list[dict[str, Any]] = []
    total = 0

    for root, dirs, files in os.walk(resolved_proj):
        dirs[:] = sorted(d for d in dirs if d not in _CONTEXT_IGNORE_DIRS and not d.startswith("."))
        for fname in sorted(files):
            fp = Path(root) / fname
            ext = fp.suffix.lower()
            if ext in _BINARY_EXTS or fname == "package-lock.json":
                continue
            rel = fp.relative_to(resolved_proj).as_posix()
            if q and q not in rel.lower():
                continue
            total += 1
            if len(items) < cap:
                try:
                    sz = fp.stat().st_size
                except OSError:
                    sz = 0
                items.append({"path": rel, "size": sz, "ext": ext or ".txt"})
            if total >= 2000:
                break
        if total >= 2000:
            break

    items.sort(key=lambda x: (x["path"].count("/"), x["path"].lower()))
    return _ok(f"Found {len(items)} files.", {"files": items, "total": total})


@mcp.tool(name="app_pack_context", meta=APP_ONLY_META)
def app_pack_context(
    project_path: str,
    files: list[str] | None = None,
    focus_node_id: str = "",
    include_report: bool = True,
    include_relations: bool = True,
    compact: bool = True,
    max_chars: int = 45000,
) -> CallToolResult:
    proj = Path(project_path).expanduser()
    if not proj.is_dir():
        return _err(f"Directory not found: {project_path}")
    resolved_proj = proj.resolve()
    budget = max(2000, min(120000, int(max_chars or 45000)))
    sections: list[str] = [f"<project name=\"{resolved_proj.name}\" path=\"{resolved_proj}\">"]
    used = len(sections[0])

    gj = _graph_json_path(resolved_proj)
    if include_report:
        rp = gj.parent / "GRAPH_REPORT.md"
        if rp.is_file():
            rep_txt = rp.read_text(encoding="utf-8", errors="replace")[:3500]
            if compact:
                rep_txt = _compact_code_text(rep_txt)
            block = f"<architecture_summary>\n{rep_txt}\n</architecture_summary>"
            if used + len(block) < budget:
                sections.append(block)
                used += len(block)

    auto_files: list[str] = []
    if (include_relations or not files) and focus_node_id and gj.is_file():
        try:
            raw = json.loads(gj.read_text(encoding="utf-8"))
            nodes_by_id = {str(n.get("id", "")): n for n in (raw.get("nodes") or []) if n.get("id")}
            node = nodes_by_id.get(focus_node_id)
            if node:
                rel_lines = [
                    f"Focus: {node.get('label', focus_node_id)} ({node.get('source_file', '')})"
                ]
                if node.get("source_file"):
                    auto_files.append(str(node["source_file"]))
                for l in raw.get("links") or raw.get("edges") or []:
                    s, t = str(l.get("source", "")), str(l.get("target", ""))
                    rel = str(l.get("relation", l.get("type", "rel")))
                    if s == focus_node_id and t in nodes_by_id:
                        tn = nodes_by_id[t]
                        rel_lines.append(f"  -> [{rel}] {tn.get('label', t)} ({tn.get('source_file', '')})")
                        if tn.get("source_file"):
                            auto_files.append(str(tn["source_file"]))
                    elif t == focus_node_id and s in nodes_by_id:
                        sn = nodes_by_id[s]
                        rel_lines.append(f"  <- [{rel}] {sn.get('label', s)} ({sn.get('source_file', '')})")
                        if sn.get("source_file"):
                            auto_files.append(str(sn["source_file"]))
                if include_relations:
                    block = "<focus_relations>\n" + "\n".join(rel_lines[:45]) + "\n</focus_relations>"
                    if used + len(block) < budget:
                        sections.append(block)
                        used += len(block)
        except Exception:
            pass

    target_files: list[str] = []
    seen_f: set[str] = set()
    for rel in list(files or []) + auto_files:
        norm = str(rel).replace("\\", "/").strip()
        if norm and norm not in seen_f:
            seen_f.add(norm)
            target_files.append(norm)

    included: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    for rel in target_files:
        fp = _safe_project_file(resolved_proj, rel)
        if not fp:
            skipped.append({"path": rel, "reason": "not found or outside project"})
            continue
        if fp.suffix.lower() in _BINARY_EXTS:
            skipped.append({"path": rel, "reason": "binary file"})
            continue
        try:
            raw_bytes = fp.read_bytes()
            if b"\x00" in raw_bytes[:4096]:
                skipped.append({"path": rel, "reason": "binary content"})
                continue
            txt = raw_bytes.decode("utf-8", errors="replace")
        except OSError as exc:
            skipped.append({"path": rel, "reason": str(exc)})
            continue

        if compact:
            txt = _compact_code_text(txt)
        rem = budget - used - 64
        if rem <= 120:
            skipped.append({"path": rel, "reason": "token budget reached"})
            continue
        truncated = False
        if len(txt) > rem:
            txt = txt[:rem] + "\n...[truncated at budget]"
            truncated = True
        block = f"<file path=\"{rel}\">\n{txt}\n</file>"
        sections.append(block)
        used += len(block)
        included.append({"path": rel, "chars": len(txt), "truncated": truncated})

    sections.append("</project>")
    packed = "\n\n".join(sections)
    est_tokens = max(1, (len(packed) + 3) // 4) if packed else 0
    return _ok(
        f"Packed {len(included)} files (~{est_tokens} tokens).",
        {
            "packed_text": packed,
            "chars": len(packed),
            "est_tokens": est_tokens,
            "files_included": included,
            "files_skipped": skipped,
        },
    )


@mcp.tool(name="app_list_diagrams", meta=APP_ONLY_META)
def app_list_diagrams(project_path: str) -> CallToolResult:
    proj = Path(project_path).expanduser()
    if not proj.is_dir():
        return _err(f"Directory not found: {project_path}")
    resolved_proj = proj.resolve()
    items: list[dict[str, Any]] = []
    for folder_name in ("archify-out", "diagrams"):
        d = resolved_proj / folder_name
        if not d.is_dir():
            continue
        for fp in d.rglob("*.html"):
            if not fp.is_file():
                continue
            try:
                st = fp.stat()
            except OSError:
                continue
            items.append({
                "name": fp.stem,
                "rel_path": fp.relative_to(resolved_proj).as_posix(),
                "full_path": str(fp.resolve()),
                "size": st.st_size,
                "mtime": int(st.st_mtime),
            })
    items.sort(key=lambda x: x["mtime"], reverse=True)
    renderer = PLUGIN_ROOT / "bin" / "archify_render.mjs"
    return _ok(
        f"Found {len(items)} diagrams.",
        {"diagrams": items[:50], "renderer_path": str(renderer), "renderer_ready": renderer.is_file()},
    )


@mcp.tool(name="app_read_diagram", meta=APP_ONLY_META)
def app_read_diagram(project_path: str, rel_path: str) -> CallToolResult:
    proj = Path(project_path).expanduser()
    if not proj.is_dir():
        return _err(f"Directory not found: {project_path}")
    resolved_proj = proj.resolve()
    fp = _safe_project_file(resolved_proj, rel_path)
    if not fp or fp.suffix.lower() != ".html":
        return _err("Diagram file not found.")
    allowed_roots = [(resolved_proj / "archify-out").resolve(), (resolved_proj / "diagrams").resolve()]
    if not any(fp.is_relative_to(r) for r in allowed_roots):
        return _err("Diagram must reside under archify-out/ or diagrams/.")
    html = fp.read_text(encoding="utf-8", errors="replace")[:800000]
    return _ok(f"Loaded {fp.name}.", {"name": fp.stem, "rel_path": rel_path, "full_path": str(fp), "html": html})


def main() -> None:
    global DATA_DIR
    parser = argparse.ArgumentParser(description="Graphify Explorer MCP App")
    parser.add_argument("--data-dir", default=str(DATA_DIR))
    args, _ = parser.parse_known_args()
    if args.data_dir and "${" not in args.data_dir:
        DATA_DIR = Path(args.data_dir)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
