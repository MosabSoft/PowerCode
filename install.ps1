# PowerCode (dev-powerpack) Windows Installer
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvDir = Join-Path $Root ".venv"
$VenvPy = Join-Path $VenvDir "Scripts\python.exe"
$ServerPy = Join-Path $Root "bin\graphify_ui_server.py"
$McpOut = Join-Path $Root "mcp_config.json"

Write-Host "[PowerCode] Installing into: $Root" -ForegroundColor Cyan

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  throw "Python 3.10+ is required and was not found in PATH."
}

if (-not (Test-Path $VenvPy)) {
  Write-Host "[PowerCode] Creating isolated .venv..."
  python -m venv $VenvDir
}

Write-Host "[PowerCode] Installing Python dependencies..."
& $VenvPy -m pip install --upgrade pip
& $VenvPy -m pip install -r (Join-Path $Root "requirements.txt")

$config = [ordered]@{
  mcpServers = [ordered]@{
    graphify = [ordered]@{
      command = $VenvPy
      args = @("-m", "graphify.serve", "graphify-out/graph.json")
    }
    graphify_ui = [ordered]@{
      command = $VenvPy
      args = @($ServerPy, "--data-dir=`${PLUGIN_DATA}")
    }
  }
}
$config | ConvertTo-Json -Depth 5 | Set-Content -Path $McpOut -Encoding UTF8
Write-Host "[PowerCode] Generated mcp_config.json" -ForegroundColor Green

if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
  Write-Warning "Node.js not found in PATH. Archify interactive diagram rendering requires Node.js."
} else {
  Write-Host "[PowerCode] Node.js detected: $(node -v)" -ForegroundColor Green
}

Write-Host "[PowerCode] Setup complete! Reload Antigravity to activate PowerCode." -ForegroundColor Cyan
