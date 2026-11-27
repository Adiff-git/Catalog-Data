param([ValidateSet('storage-checks.py','database-negatives.py','acceptance.py','reset-boundaries.py','constraint-probe.py','ownership-negative.py','cleanup-fixture.py')][string]$Script,[string[]]$ScriptArgs=@())
$ErrorActionPreference='Stop'
Set-Location -LiteralPath 'C:/Users/TrinhThanh/Downloads/SE_Project/Backend-SWE'
$env:BOOTSTRAP_DAEMON_ID=(& docker info --format '{{.ID}}')
if ($LASTEXITCODE -ne 0) { throw 'Cannot verify daemon' }
$token=[guid]::NewGuid().ToString();$lockId=$null;$worker="backend-swe-demo-operation-$token"
try {
 $lockId=(& docker create --name backend-swe-demo-bootstrap-lock --network none --label "demo-bootstrap.invocation=$token" --label demo-bootstrap.project=backend-swe-demo --label demo-bootstrap.database=backend_demo --label demo-bootstrap.bucket=backend-demo-images --entrypoint python backend-swe-demo-bootstrap:local -c pass)
 if ($LASTEXITCODE -ne 0) { throw 'Global lock held; operation did not run' }
 & docker compose --project-name backend-swe-demo --env-file .private/demo-bootstrap/verification/demo.env -f compose.dev.yaml -f .private/demo-bootstrap/verification/project.compose.yaml stop backend | Out-Null
 if ($LASTEXITCODE -ne 0) { throw 'Backend not stopped' }
 & docker compose --project-name backend-swe-demo-verification -f .private/demo-bootstrap/verification/helper.compose.json run --rm --no-deps --name $worker --label "demo-bootstrap.invocation=$token" --entrypoint python bootstrap "/reports/operations/$Script" @ScriptArgs
 if ($LASTEXITCODE -ne 0) { throw 'Controlled operation failed; inspect private curated evidence' }
} finally {
 $safe=$true
 $info=(& docker inspect $worker 2>$null | ConvertFrom-Json)
 if ($LASTEXITCODE -eq 0) {
  if ($info[0].Config.Labels.'demo-bootstrap.invocation' -ne $token) { $safe=$false }
  else { & docker stop --time 30 $worker | Out-Null; $running=(& docker inspect $worker --format '{{.State.Running}}' 2>$null); if ($running -eq 'true') { $safe=$false } elseif ($LASTEXITCODE -eq 0) { & docker rm $worker | Out-Null } }
 } else { & docker info *> $null; if ($LASTEXITCODE -ne 0) { $safe=$false } }
 if ($lockId -and $safe) {
  $info=(& docker inspect $lockId 2>$null | ConvertFrom-Json)
  if ($LASTEXITCODE -eq 0 -and $info[0].Config.Labels.'demo-bootstrap.invocation' -eq $token) { & docker rm $lockId | Out-Null }
 }
}
