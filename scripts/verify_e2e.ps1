param(
  [string]$ApiBase = "http://localhost:8000",
  [switch]$RequireCitation
)

$ErrorActionPreference = "Stop"

function Assert-True([bool]$Condition, [string]$Message) {
  if (-not $Condition) {
    throw $Message
  }
}

Write-Host "[1/4] Health check..."
$health = Invoke-RestMethod -Method Get -Uri "$ApiBase/api/v1/health"
Assert-True ($health.status -eq "ok") "Health check failed."

Write-Host "[2/4] Chat ask..."
$payload = @{
  query = "Patient has fever and cough for 3 days with fatigue. Provide initial assessment suggestions."
  role = "doctor"
  language = "zh"
} | ConvertTo-Json -Depth 5

$chat = Invoke-RestMethod -Method Post -Uri "$ApiBase/api/v1/chat/ask" -ContentType "application/json" -Body $payload
Assert-True ($null -ne $chat.session_id -and $chat.session_id -ne "") "session_id missing in /chat/ask response."
Assert-True ($chat.suspected_diagnoses.Count -gt 0) "suspected_diagnoses is empty."
Assert-True ($chat.evidence.Count -gt 0) "evidence is empty."

if ($RequireCitation) {
  Assert-True ($chat.citations.Count -gt 0) "citations is empty while -RequireCitation is set."
}

Write-Host "[3/4] History check..."
$history = Invoke-RestMethod -Method Get -Uri "$ApiBase/api/v1/chat/history/$($chat.session_id)"
Assert-True ($history.message_count -ge 2) "history message_count must be >= 2."

Write-Host "[4/4] Clear history..."
$clear = Invoke-RestMethod -Method Delete -Uri "$ApiBase/api/v1/chat/history/$($chat.session_id)"
Assert-True ($clear.cleared -eq $true) "failed to clear history."

Write-Host ""
Write-Host "[OK] E2E verification passed."
Write-Host "session_id=$($chat.session_id)"
Write-Host "citations_count=$($chat.citations.Count)"
