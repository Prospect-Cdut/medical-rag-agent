param(
  [string]$McpRepoPath = "",
  [string]$PythonExe = "python",
  [switch]$DryRun,
  [switch]$Force
)

$ErrorActionPreference = "Stop"

$projectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$workspaceRoot = Resolve-Path (Join-Path $projectRoot "..")
if ([string]::IsNullOrWhiteSpace($McpRepoPath)) {
  $McpRepoPath = Join-Path $workspaceRoot "MODULAR-RAG-MCP-SERVER"
}

$zhPath = Join-Path $projectRoot "data\raw\guidelines_zh"
$enPath = Join-Path $projectRoot "data\raw\guidelines_en"
$pubmedPath = Join-Path $projectRoot "data\raw\pubmed"
$ingestScript = Join-Path $McpRepoPath "scripts\ingest.py"
$mcpVenvPython = Join-Path $McpRepoPath ".venv\Scripts\python.exe"
$mcpVenvCleanPython = Join-Path $McpRepoPath ".venv_clean\Scripts\python.exe"

if (-not (Test-Path $ingestScript)) {
  throw "Cannot find ingest script: $ingestScript"
}

function Test-PythonRuntime([string]$Candidate) {
  if (-not $Candidate) { return $false }
  try {
    & $Candidate --version 1>$null 2>$null
  } catch {
    return $false
  }
  return ($LASTEXITCODE -eq 0)
}

if ($PythonExe -eq "python") {
  $envCandidate = $env:MCP_PYTHON_BIN
  $candidates = @(
    $envCandidate,
    $mcpVenvCleanPython,
    $mcpVenvPython,
    "python"
  )

  foreach ($candidate in $candidates) {
    if ([string]::IsNullOrWhiteSpace($candidate)) {
      continue
    }
    if ($candidate -ne "python" -and -not (Test-Path $candidate)) {
      continue
    }
    if (Test-PythonRuntime $candidate) {
      $PythonExe = $candidate
      break
    }
  }
}

if (-not (Test-PythonRuntime $PythonExe)) {
  throw "No usable Python runtime found for MCP ingestion. Set -PythonExe or MCP_PYTHON_BIN explicitly."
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
