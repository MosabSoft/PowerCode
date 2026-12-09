#!/usr/bin/env bash
# PowerCode (dev-powerpack) macOS & Linux Installer
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$ROOT/.venv"
VENV_PY="$VENV_DIR/bin/python"
SERVER_PY="$ROOT/bin/graphify_ui_server.py"
MCP_OUT="$ROOT/mcp_config.json"

echo "[PowerCode] Installing into: $ROOT"

PYTHON_BIN="$(command -v python3 || command -v python || true)"
if [[ -z "$PYTHON_BIN" ]]; then
  echo "Error: Python 3.10+ is required and was not found in PATH." >&2
  exit 1
fi

if [[ ! -x "$VENV_PY" ]]; then
  echo "[PowerCode] Creating isolated .venv..."
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

echo "[PowerCode] Installing Python dependencies..."
"$VENV_PY" -m pip install --upgrade pip
"$VENV_PY" -m pip install -r "$ROOT/requirements.txt"

cat > "$MCP_OUT" <<EOF
{
  "mcpServers": {
    "graphify": {
      "command": "$VENV_PY",
      "args": [
        "-m",
        "graphify.serve",
        "graphify-out/graph.json"
      ]
    },
    "graphify_ui": {
      "command": "$VENV_PY",
      "args": [
        "$SERVER_PY",
        "--data-dir=\${PLUGIN_DATA}"
      ]
    }
  }
}
EOF

echo "[PowerCode] Generated mcp_config.json"

if ! command -v node >/dev/null 2>&1; then
  echo "Warning: Node.js not found in PATH. Archify interactive diagram rendering requires Node.js."
else
  echo "[PowerCode] Node.js detected: $(node -v)"
fi

echo "[PowerCode] Setup complete! Reload Antigravity to activate PowerCode."
