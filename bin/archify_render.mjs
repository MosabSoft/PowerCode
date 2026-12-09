#!/usr/bin/env node
/**
 * PowerCode Archify-compatible deterministic diagram compiler.
 * Validates a typed JSON IR (architecture | sequence | data-flow | workflow | lifecycle)
 * and renders a self-contained interactive HTML + SVG document.
 */
import fs from "node:fs";
import path from "node:path";

const VALID_TYPES = new Set(["architecture", "sequence", "data-flow", "workflow", "lifecycle"]);

function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function validateIR(ir) {
  if (!ir || typeof ir !== "object") throw new Error("IR must be a JSON object.");
  const type = String(ir.type || "architecture").toLowerCase();
  if (!VALID_TYPES.has(type)) {
    throw new Error(`Unsupported diagram type "${type}". Use: ${[...VALID_TYPES].join(", ")}`);
  }
  if (!String(ir.title || "").trim()) throw new Error("IR missing required `title`.");
  if (!Array.isArray(ir.nodes) || ir.nodes.length === 0) {
    throw new Error("IR must contain a non-empty `nodes` array.");
  }
  const ids = new Set();
  for (const n of ir.nodes) {
    if (!n || !String(n.id || "").trim()) throw new Error("Every node requires a unique `id`.");
    if (ids.has(n.id)) throw new Error(`Duplicate node id: "${n.id}"`);
    ids.add(n.id);
  }
  const edges = Array.isArray(ir.edges) ? ir.edges : [];
  for (const [i, e] of edges.entries()) {
    if (!e || !ids.has(e.from) || !ids.has(e.to)) {
      throw new Error(`Edge #${i} references unknown node (${e?.from} -> ${e?.to}).`);
    }
  }
  return { ...ir, type, edges };
}

function layoutLayered(ir) {
  const nodes = ir.nodes;
  const edges = ir.edges;
  const groupsOrder = [];
  const byGroup = new Map();
  for (const n of nodes) {
    const g = String(n.group || "Core");
    if (!byGroup.has(g)) {
      byGroup.set(g, []);
      groupsOrder.push(g);
    }
    byGroup.get(g).push(n);
  }

  const nodeW = 196;
  const nodeH = 62;
  const gapX = 48;
  const lanePadX = 28;
  const lanePadTop = 44;
  const lanePadBottom = 22;
  const laneGapY = 34;
  const margin = 40;

  let maxCols = 1;
  for (const list of byGroup.values()) {
    maxCols = Math.max(maxCols, Math.min(4, list.length));
  }
  const maxInnerW = maxCols * nodeW + (maxCols - 1) * gapX;

  const lanes = [];
  const placed = new Map();
  let curY = margin;

  for (const g of groupsOrder) {
    const list = byGroup.get(g);
    const cols = Math.min(4, Math.max(1, list.length));
    const rows = Math.ceil(list.length / cols);
    const laneW = Math.max(maxInnerW + lanePadX * 2, cols * nodeW + (cols - 1) * gapX + lanePadX * 2);
    const laneH = lanePadTop + rows * nodeH + (rows - 1) * 28 + lanePadBottom;
    const laneX = margin;

    lanes.push({ label: g, x: laneX, y: curY, w: laneW, h: laneH });

    list.forEach((n, idx) => {
      const col = idx % cols;
      const row = Math.floor(idx / cols);
      const rowCount = row === rows - 1 ? list.length - row * cols : cols;
      const rowW = rowCount * nodeW + (rowCount - 1) * gapX;
      const startX = laneX + (laneW - rowW) / 2;
      const x = startX + col * (nodeW + gapX);
      const y = curY + lanePadTop + row * (nodeH + 28);
      placed.set(n.id, { ...n, x, y, w: nodeW, h: nodeH });
    });

    curY += laneH + laneGapY;
  }

  const width = margin * 2 + maxInnerW + lanePadX * 2;
  const height = curY + margin - laneGapY;

  let svg = "";
  for (const ln of lanes) {
    svg += `<g class="lane"><rect x="${ln.x}" y="${ln.y}" width="${ln.w}" height="${ln.h}" rx="14" class="lane-box"/><text x="${ln.x + 16}" y="${ln.y + 24}" class="lane-title">${esc(ln.label)}</text></g>`;
  }

  edges.forEach((e, idx) => {
    const a = placed.get(e.from);
    const b = placed.get(e.to);
    const x1 = a.x + a.w / 2;
    const y1 = a.y + (a.y <= b.y ? a.h : 0);
    const x2 = b.x + b.w / 2;
    const y2 = b.y + (a.y <= b.y ? 0 : b.h);
    const dy = Math.max(36, Math.abs(y2 - y1) * 0.45);
    const c1y = a.y <= b.y ? y1 + dy : y1 - dy;
    const c2y = a.y <= b.y ? y2 - dy : y2 + dy;
    const d = a.id === b.id
      ? `M ${a.x + a.w} ${a.y + a.h * 0.3} C ${a.x + a.w + 36} ${a.y}, ${a.x + a.w + 36} ${a.y + a.h}, ${a.x + a.w} ${a.y + a.h * 0.7}`
      : a.y === b.y
        ? `M ${a.x + (a.x < b.x ? a.w : 0)} ${a.y + a.h / 2} C ${(a.x + b.x + a.w) / 2} ${a.y - 26}, ${(a.x + b.x + a.w) / 2} ${b.y - 26}, ${b.x + (a.x < b.x ? 0 : b.w)} ${b.y + b.h / 2}`
        : `M ${x1} ${y1} C ${x1} ${c1y}, ${x2} ${c2y}, ${x2} ${y2}`;
    const mx = (x1 + x2) / 2 + (idx % 2 === 0 ? 0 : 12);
    const my = a.y === b.y ? a.y - 18 : (y1 + y2) / 2;
    svg += `<g class="edge" data-from="${esc(e.from)}" data-to="${esc(e.to)}"><path d="${d}" class="edge-path${e.style === "dashed" ? " dashed" : ""}" marker-end="url(#arrow)"/>`;
    if (e.label) {
      const tw = Math.min(180, e.label.length * 6.4 + 14);
      svg += `<rect x="${mx - tw / 2}" y="${my - 10}" width="${tw}" height="18" rx="5" class="edge-pill"/><text x="${mx}" y="${my + 3}" text-anchor="middle" class="edge-lbl">${esc(e.label)}</text>`;
    }
    svg += `</g>`;
  });

  for (const n of placed.values()) {
    const sub = n.role || n.subtitle || n.file || "";
    svg += `<g class="node" data-id="${esc(n.id)}" tabindex="0"><rect x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" rx="10" class="node-box"/><text x="${n.x + n.w / 2}" y="${n.y + (sub ? 25 : 35)}" text-anchor="middle" class="node-lbl">${esc(String(n.label || n.id).slice(0, 26))}</text>`;
    if (sub) {
      svg += `<text x="${n.x + n.w / 2}" y="${n.y + 44}" text-anchor="middle" class="node-sub">${esc(String(sub).slice(0, 30))}</text>`;
    }
    svg += `</g>`;
  }

  return { width, height, svg };
}

function layoutSequence(ir) {
  const nodes = ir.nodes;
  const edges = ir.edges;
  const colW = 200;
  const boxW = 148;
  const boxH = 48;
  const topY = 36;
  const stepH = 54;
  const margin = 44;

  const xMap = new Map();
  nodes.forEach((n, i) => xMap.set(n.id, margin + i * colW + colW / 2));
  const width = Math.max(520, margin * 2 + nodes.length * colW);
  const lifelineBottom = topY + boxH + 34 + Math.max(2, edges.length) * stepH;
  const height = lifelineBottom + 44;

  let svg = "";
  for (const n of nodes) {
    const cx = xMap.get(n.id);
    svg += `<line x1="${cx}" y1="${topY + boxH}" x2="${cx}" y2="${lifelineBottom}" class="lifeline"/>`;
    svg += `<g class="node" data-id="${esc(n.id)}"><rect x="${cx - boxW / 2}" y="${topY}" width="${boxW}" height="${boxH}" rx="9" class="node-box"/><text x="${cx}" y="${topY + 29}" text-anchor="middle" class="node-lbl">${esc(String(n.label || n.id).slice(0, 22))}</text></g>`;
  }

  edges.forEach((e, idx) => {
    const y = topY + boxH + 38 + idx * stepH;
    const x1 = xMap.get(e.from);
    const x2 = xMap.get(e.to);
    const stepLbl = `${idx + 1}. ${e.label || ""}`.trim();
    if (x1 === x2) {
      svg += `<g class="edge" data-from="${esc(e.from)}" data-to="${esc(e.to)}"><path d="M ${x1} ${y} H ${x1 + 52} V ${y + 24} H ${x1 + 4}" class="edge-path" marker-end="url(#arrow)"/><text x="${x1 + 58}" y="${y + 15}" class="edge-lbl">${esc(stepLbl)}</text></g>`;
    } else {
      const mx = (x1 + x2) / 2;
      svg += `<g class="edge" data-from="${esc(e.from)}" data-to="${esc(e.to)}"><line x1="${x1}" y1="${y}" x2="${x2}" y2="${y}" class="edge-path${e.style === "dashed" ? " dashed" : ""}" marker-end="url(#arrow)"/><rect x="${mx - Math.min(180, stepLbl.length * 6.5 + 14) / 2}" y="${y - 20}" width="${Math.min(180, stepLbl.length * 6.5 + 14)}" height="17" rx="4" class="edge-pill"/><text x="${mx}" y="${y - 8}" text-anchor="middle" class="edge-lbl">${esc(stepLbl)}</text></g>`;
    }
  });

  return { width, height, svg };
}

function renderHtml(ir) {
  const layout = ir.type === "sequence" ? layoutSequence(ir) : layoutLayered(ir);
  const safeJson = JSON.stringify(ir).replace(/<\//g, "<\\/");

  return `<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>${esc(ir.title)} — PowerCode Diagram</title>
<style>
  :root {
    --bg: #0f1117; --surface: #151821; --card: #1b1f2b; --border: #2a3142;
    --text: #eef1f6; --muted: #8e98aa; --accent: #6366f1; --edge: #64748b;
  }
  [data-theme="light"] {
    --bg: #f8fafc; --surface: #ffffff; --card: #f1f5f9; --border: #cbd5e1;
    --text: #0f172a; --muted: #475569; --accent: #4f46e5; --edge: #64748b;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; font-size: 13px; overflow: hidden; }
  .wrap { display: flex; flex-direction: column; height: 100%; }
  .bar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding: 10px 14px; background: var(--surface); border-bottom: 1px solid var(--border); }
  .title-box h1 { margin: 0; font-size: 15px; font-weight: 700; }
  .title-box p { margin: 2px 0 0; font-size: 12px; color: var(--muted); }
  .tools { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  .tools input { background: var(--bg); color: var(--text); border: 1px solid var(--border); border-radius: 6px; padding: 5px 8px; font-size: 12px; outline: none; width: 150px; }
  .tools button { background: var(--card); color: var(--text); border: 1px solid var(--border); border-radius: 6px; padding: 5px 9px; font-size: 12px; cursor: pointer; }
  .tools button:hover { border-color: var(--accent); }
  .stage { flex: 1; position: relative; overflow: hidden; display: flex; }
  #viewport { flex: 1; overflow: auto; cursor: grab; display: grid; place-items: center; padding: 24px; }
  #viewport svg { max-width: none; transition: transform 120ms ease; transform-origin: center center; }
  .lane-box { fill: var(--surface); stroke: var(--border); stroke-width: 1.5; }
  .lane-title { fill: var(--accent); font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; }
  .lifeline { stroke: var(--border); stroke-width: 1.5; stroke-dasharray: 5 5; }
  .node { cursor: pointer; }
  .node-box { fill: var(--card); stroke: var(--border); stroke-width: 1.5; transition: stroke 140ms ease; }
  .node:hover .node-box, .node.active .node-box { stroke: var(--accent); stroke-width: 2.2; }
  .node-lbl { fill: var(--text); font-size: 12.5px; font-weight: 600; }
  .node-sub { fill: var(--muted); font-size: 10.5px; font-family: ui-monospace, monospace; }
  .edge-path { fill: none; stroke: var(--edge); stroke-width: 1.6; opacity: 0.82; }
  .edge-path.dashed { stroke-dasharray: 5 4; }
  .edge.hi .edge-path { stroke: var(--accent); opacity: 1; stroke-width: 2.2; }
  .edge-pill { fill: var(--bg); stroke: var(--border); stroke-width: 1; }
  .edge-lbl { fill: var(--muted); font-size: 10.5px; }
  .dim { opacity: 0.22; }
  .side { width: 270px; border-left: 1px solid var(--border); background: var(--surface); padding: 14px; overflow-y: auto; display: none; flex-direction: column; gap: 10px; }
  .side.open { display: flex; }
  .side h2 { margin: 0; font-size: 14px; }
  .side code { display: block; font-size: 11px; background: var(--bg); padding: 6px 8px; border-radius: 6px; border: 1px solid var(--border); word-break: break-all; }
  .pill { display: inline-block; font-size: 10px; padding: 2px 7px; border-radius: 5px; background: rgba(99,102,241,0.16); color: #818cf8; font-weight: 600; text-transform: uppercase; }
</style>
</head>
<body>
<div class="wrap">
  <header class="bar">
    <div class="title-box">
      <h1>${esc(ir.title)} <span class="pill">${esc(ir.type)}</span></h1>
      ${ir.summary ? `<p>${esc(ir.summary)}</p>` : ""}
    </div>
    <div class="tools">
      <input id="q" type="search" placeholder="Find node..." />
      <button id="zin">+</button>
      <button id="zout">-</button>
      <button id="zfit">Reset</button>
      <button id="theme-btn">Theme</button>
      <button id="svg-btn">SVG</button>
      <button id="png-btn">PNG</button>
    </div>
  </header>
  <div class="stage">
    <div id="viewport">
      <svg id="diag" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${layout.width} ${layout.height}" width="${layout.width}" height="${layout.height}">
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/>
          </marker>
        </defs>
        ${layout.svg}
      </svg>
    </div>
    <aside id="side" class="side"></aside>
  </div>
</div>
<script>
const IR = ${safeJson};
let scale = 1, active = null;
const svg = document.getElementById("diag"), side = document.getElementById("side");
const applyZoom = () => { svg.style.transform = \`scale(\${scale})\`; };
document.getElementById("zin").onclick = () => { scale = Math.min(2.4, scale * 1.15); applyZoom(); };
document.getElementById("zout").onclick = () => { scale = Math.max(0.35, scale * 0.85); applyZoom(); };
document.getElementById("zfit").onclick = () => { scale = 1; applyZoom(); selectNode(null); };
document.getElementById("theme-btn").onclick = () => {
  const cur = document.documentElement.getAttribute("data-theme");
  document.documentElement.setAttribute("data-theme", cur === "dark" ? "light" : "dark");
};
const escH = s => String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
function selectNode(id) {
  active = id;
  document.querySelectorAll(".node").forEach(el => {
    const hit = !id || el.dataset.id === id;
    el.classList.toggle("active", !!id && el.dataset.id === id);
    el.classList.toggle("dim", !!id && !hit);
  });
  document.querySelectorAll(".edge").forEach(el => {
    const hit = !id || el.dataset.from === id || el.dataset.to === id;
    el.classList.toggle("hi", !!id && hit);
    el.classList.toggle("dim", !!id && !hit);
  });
  if (!id) { side.classList.remove("open"); return; }
  const n = IR.nodes.find(x => x.id === id);
  if (!n) return;
  const rels = IR.edges.filter(e => e.from === id || e.to === id);
  side.innerHTML = \`<span class="pill">\${escH(n.group || IR.type)}</span><h2>\${escH(n.label || n.id)}</h2>\${n.description ? \`<p style="margin:0;color:var(--muted);line-height:1.5">\${escH(n.description)}</p>\` : ""}\${n.file ? \`<code>\${escH(n.file)}</code>\` : ""}<div style="font-size:12px;color:var(--muted)"><strong>Connections (\${rels.length})</strong><ul style="padding-left:16px;margin:6px 0">\${rels.map(e => \`<li>\${escH(e.from)} &rarr; \${escH(e.to)}\${e.label ? " (" + escH(e.label) + ")" : ""}</li>\`).join("")}</ul></div>\`;
  side.classList.add("open");
}
document.querySelectorAll(".node").forEach(el => el.onclick = () => selectNode(active === el.dataset.id ? null : el.dataset.id));
document.getElementById("q").oninput = e => {
  const q = e.target.value.trim().toLowerCase();
  if (!q) { selectNode(null); return; }
  const match = IR.nodes.find(n => (n.label || n.id).toLowerCase().includes(q) || (n.file || "").toLowerCase().includes(q));
  if (match) selectNode(match.id);
};
document.getElementById("svg-btn").onclick = () => {
  const blob = new Blob([svg.outerHTML], { type: "image/svg+xml" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "diagram.svg"; a.click();
};
document.getElementById("png-btn").onclick = () => {
  const url = URL.createObjectURL(new Blob([svg.outerHTML], { type: "image/svg+xml" }));
  const img = new Image();
  img.onload = () => {
    const c = document.createElement("canvas"); c.width = ${layout.width * 2}; c.height = ${layout.height * 2};
    const ctx = c.getContext("2d"); ctx.fillStyle = getComputedStyle(document.body).backgroundColor; ctx.fillRect(0, 0, c.width, c.height);
    ctx.drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(url);
    const a = document.createElement("a"); a.href = c.toDataURL("image/png"); a.download = "diagram.png"; a.click();
  };
  img.src = url;
};
</script>
</body>
</html>`;
}

function main() {
  const args = process.argv.slice(2);
  if (args.length === 0 || args.includes("-h") || args.includes("--help")) {
    console.log("Usage: node archify_render.mjs <input.json> <output.html> | --validate <input.json>");
    process.exit(0);
  }
  if (args[0] === "--validate") {
    const ir = validateIR(JSON.parse(fs.readFileSync(args[1], "utf8")));
    console.log(`VALID (${ir.type}): ${ir.nodes.length} nodes, ${ir.edges.length} edges`);
    process.exit(0);
  }
  const inFile = args[0];
  const outFile = args[1] || inFile.replace(/\.json$/i, ".html");
  const ir = validateIR(JSON.parse(fs.readFileSync(inFile, "utf8")));
  const html = renderHtml(ir);
  fs.mkdirSync(path.dirname(path.resolve(outFile)), { recursive: true });
  const tmp = `${outFile}.tmp`;
  fs.writeFileSync(tmp, html, "utf8");
  fs.renameSync(tmp, outFile);
  console.log(`WROTE ${outFile} (${ir.type}: ${ir.nodes.length} nodes, ${ir.edges.length} edges)`);
}

main();
