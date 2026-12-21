$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
python scripts\make_icon.py
python -m PyInstaller --clean --noconfirm --onefile --windowed --noconsole `
  --name Aether `
  --distpath installer `
  --workpath build `
  --icon assets\aether.ico `
  --add-data "web;web" `
  --collect-all webview `
  --collect-submodules clr_loader `
  --hidden-import webview.platforms.winforms `
  app.py
Write-Host 'Executable prêt : installer\Aether.exe'

