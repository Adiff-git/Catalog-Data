$ErrorActionPreference='Stop'
Set-Location -LiteralPath 'C:/Users/TrinhThanh/Downloads/SE_Project/Backend-SWE'
$env:BOOTSTRAP_DAEMON_ID=(& docker info --format '{{.ID}}')
if ($LASTEXITCODE -ne 0) { throw 'Cannot establish daemon identity' }
$token=[guid]::NewGuid().ToString();$lockId=$null
$app=@('compose','--project-name','backend-swe-demo','--env-file','.private/demo-bootstrap/verification/demo.env','-f','compose.dev.yaml','-f','.private/demo-bootstrap/verification/project.compose.yaml')
try {
 $lockId=(& docker create --name backend-swe-demo-bootstrap-lock --network none --label "demo-bootstrap.invocation=$token" --label demo-bootstrap.project=backend-swe-demo --entrypoint python backend-swe-demo-bootstrap:reset-fix -c pass)
 if ($LASTEXITCODE -ne 0) { throw 'Global lock occupied' }
 & docker @app -f .private/demo-bootstrap/verification/readiness-fault.compose.json up -d --no-deps --force-recreate backend
 if ($LASTEXITCODE -ne 0) { throw 'Controlled backend fixture creation failed' }
 $id=(& docker @app ps --all --quiet backend);$deadline=[DateTime]::UtcNow.AddSeconds(30)
 do { $info=(& docker inspect $id | ConvertFrom-Json)[0]; if ($info.State.Status -eq 'exited') { break }; Start-Sleep -Seconds 1 } while ([DateTime]::UtcNow -lt $deadline)
 if ($info.Config.Labels.'com.docker.compose.project' -ne 'backend-swe-demo' -or $info.State.ExitCode -ne 42 -or $info.State.Status -ne 'exited') { throw 'Expected owned readiness failure not observed' }
 & docker compose --project-name backend-swe-demo-verification -f .private/demo-bootstrap/verification/helper.compose.json run --rm --no-deps --entrypoint python bootstrap /reports/operations/acceptance.py inventory --name postcommit-readiness-inventory
 if ($LASTEXITCODE -ne 0) { throw 'Authoritative completion inspection failed' }
 $inventory=Get-Content .private/demo-bootstrap/reports/acceptance/postcommit-readiness-inventory.json -Raw | ConvertFrom-Json
 if ($inventory.state -ne 'COMPLETED') { throw 'Committed dataset state changed' }
 [ordered]@{result='PASS';scope='Actual owned ordinary backend deliberately exits before readiness after committed import';initialized=$true;backend_ready=$false;controlled_exit_code=42;automatic_reset=$false;next='Explicit normal retry restores original backend configuration'} | ConvertTo-Json | Set-Content -Encoding utf8 .private/demo-bootstrap/reports/acceptance/postcommit-readiness.json
 Write-Output 'PASS: actual backend readiness failure preserves authoritative COMPLETED; no automatic reset'
} finally {
 if ($lockId) { $owner=(& docker inspect $lockId --format '{{index .Config.Labels "demo-bootstrap.invocation"}}' 2>$null); if ($owner -eq $token) { & docker rm $lockId | Out-Null } }
}
