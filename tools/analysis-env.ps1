# Loads project-local analysis dependencies (PowerShell compatible with Windows PowerShell 5.1+).
$root = Split-Path -Parent $PSScriptRoot
$env:JAVA_HOME = Join-Path $root 'tools\jdk25\jdk-25.0.5.0.2+1'
$env:GHIDRA_INSTALL_DIR = Join-Path $root 'tools\ghidra\ghidra_12.2_PUBLIC'
$env:Path = "$env:JAVA_HOME\bin;" + (Join-Path $root 'tools\rea\node_modules\.bin') + ';' + (Join-Path $root 'tools\extract-xiso\build') + ';' + $env:Path
Write-Host "JAVA_HOME=$env:JAVA_HOME"
Write-Host "GHIDRA_INSTALL_DIR=$env:GHIDRA_INSTALL_DIR"
Write-Host "rea and extract-xiso added to PATH for this process."
