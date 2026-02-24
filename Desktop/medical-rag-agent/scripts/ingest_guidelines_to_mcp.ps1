param(
  [string]$McpRepoPath = "C:\Users\24633\Desktop\MODULAR-RAG-MCP-SERVER",
  [string]$PythonExe = "python",
  [switch]$DryRun,
  [switch]$Force
)

$ErrorActionPreference = "Stop"

$projectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$zhPath = Join-Path $projectRoot "data\raw\guidelines_zh"
$enPath = Join-Path $projectRoot "data\raw\guidelines_en"
$pubmedPath = Join-Path $projectRoot "data\raw\pubmed"
$ingestScript = Join-Path $McpRepoPath "scripts\ingest.py"
$mcpVenvPython = Join-Path $McpRepoPath ".venv\Scripts\python.exe"

if (-not (Test-Path $ingestScript)) {
  throw "Cannot find ingest script: $ingestScript"
}

if ($PythonExe -eq "python" -and (Test-Path $mcpVenvPython)) {
  $PythonExe = $mcpVenvPython
}

if (-not (Test-Path $zhPath)) {
  throw "Cannot find zh guideline path: $zhPath"
}

Write-Host "Using MCP repo: $McpRepoPath"
Write-Host "Using ingest script: $ingestScript"
Write-Host ""

function Invoke-Ingest([string]$Path, [string]$Collection) {
  if (-not (Test-Path $Path)) {
    Write-Host "[SKIP] Path not found: $Path"
    return
  }

  $cmd = @($ingestScript, "--path", $Path, "--collection", $Collection)
  if ($DryRun) { $cmd += "--dry-run" }
  if ($Force) { $cmd += "--force" }

  Write-Host "[RUN] $PythonExe $($cmd -join ' ')"
  & $PythonExe @cmd
  if ($LASTEXITCODE -ne 0) {
    throw "Ingestion command failed (exit=$LASTEXITCODE): $PythonExe $($cmd -join ' ')"
  }
}

Invoke-Ingest -Path $zhPath -Collection "medical_guidelines_zh"
Invoke-Ingest -Path $enPath -Collection "medical_guidelines_en"

# PubMed is optional for sprint. If files are present, ingest to a separate collection.
$pubmedFiles = @(Get-ChildItem -Path $pubmedPath -File -ErrorAction SilentlyContinue)
if ($pubmedFiles.Count -gt 0) {
  Invoke-Ingest -Path $pubmedPath -Collection "medical_pubmed"
} else {
  Write-Host "[INFO] No pubmed files found. Skip pubmed ingestion for sprint."
}

Write-Host ""
Write-Host "[DONE] Ingestion script finished."
