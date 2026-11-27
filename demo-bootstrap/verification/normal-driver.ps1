param([ValidateSet('normal','import-only','ready-only','fresh')][string]$Stage='normal',[string]$Fault='',[string]$VerifyFault='')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath 'C:/Users/TrinhThanh/Downloads/SE_Project/Backend-SWE'
$env:BOOTSTRAP_DAEMON_ID=(& docker info --format '{{.ID}}')
if ($LASTEXITCODE -ne 0) { throw 'Local daemon identity unavailable' }
$token=[guid]::NewGuid().ToString()
$lockId=$null
$worker="backend-swe-demo-verifier-$token"
$migrator="backend-swe-demo-verifier-migrator-$token"
$helper=@('compose','--project-name','backend-swe-demo-verification','-f','.private/demo-bootstrap/verification/helper.compose.json')
$app=@('compose','--project-name','backend-swe-demo','--env-file','.private/demo-bootstrap/verification/demo.env','-f','compose.dev.yaml','-f','.private/demo-bootstrap/verification/project.compose.yaml')
function Invoke-Stage([string]$Name) {
 $opts=@()
 if ($Fault) { $opts+=@('-e',"BOOTSTRAP_FAULT=$Fault") }
 if ($Name -eq 'reset' -and $Stage -eq 'fresh') { $opts+=@('-e','BOOTSTRAP_FRESH_CONFIRMED=1') }
 if ($VerifyFault) { $opts+=@('-e',"VERIFY_FAULT=$VerifyFault",'--entrypoint','python') }
 $entry=@($Name)
 if ($VerifyFault) { $entry=@('/reports/operations/fault-runtime.py',$Name) }
 $value=(& docker @helper run --rm --no-deps --name $worker --label "demo-bootstrap.invocation=$token" @opts bootstrap @entry)
 $code=$LASTEXITCODE
 $value | Write-Host
 if ($code -ne 0) { throw "Private stage failed: $Name; inspect its curated error and committed state" }
 return ($value -join "`n").Trim()
}
if ($Stage -eq 'fresh') {
 $confirmation=Read-Host 'Type RESET backend_demo to confirm this dedicated demo database and owned assets will be deleted'
 if ($confirmation -cne 'RESET backend_demo') { throw 'Fresh confirmation absent or incorrect; no effects performed' }
}
try {
 $lockId=(& docker create --name backend-swe-demo-bootstrap-lock --network none --label "demo-bootstrap.invocation=$token" --label demo-bootstrap.project=backend-swe-demo --label demo-bootstrap.database=backend_demo --label demo-bootstrap.bucket=backend-demo-images --entrypoint python backend-swe-demo-bootstrap:local -c pass)
 if ($LASTEXITCODE -ne 0) { throw 'Daemon bootstrap lock is held' }
 if ($Stage -ne 'ready-only') {
  Invoke-Stage artifact
  & docker @app stop backend | Out-Null
  if ($LASTEXITCODE -ne 0) { throw 'Backend stop failed' }
  Invoke-Stage checkpoint-preflight
  Invoke-Stage live-preflight
  if ($Stage -eq 'fresh') { $state=Invoke-Stage reset }
  else {
   Invoke-Stage restore-plan | Out-Null
   $state=Invoke-Stage classify
   if ($state -eq 'RESET_PENDING') { $state=Invoke-Stage reset }
  }
  if ($state -ne 'COMPLETED') {
   & docker @app run -d --no-deps --name $migrator --label "demo-bootstrap.invocation=$token" -e SERVER_ADDRESS=127.0.0.1 -e SECURITY_IDENTITY_ENABLED=false -e SECURITY_VERIFICATION_ENABLED=false -e SECURITY_VERIFICATION_MAIL_WORKER_ENABLED=false -e SECURITY_AUTH_CLEANUP_ENABLED=false -e BEHAVIOR_RETENTION_ENABLED=false backend | Out-Null
   if ($LASTEXITCODE -ne 0) { throw 'Unpublished migrator failed to start' }
   $deadline=[DateTime]::UtcNow.AddSeconds(600);$ready=$false
   while ([DateTime]::UtcNow -lt $deadline) {
    $info=(& docker inspect $migrator | ConvertFrom-Json)[0]
    if (-not $info.State.Running) { throw 'Temporary migrator exited' }
    if ($info.NetworkSettings.Ports.PSObject.Properties.Value | Where-Object { $_ }) { throw 'Migrator unexpectedly published a port' }
    & docker exec $migrator wget -q -O /dev/null 'http://127.0.0.1:8080/api/products?q=catalog-readiness-probe&page=0&size=1' 2>$null
    if ($LASTEXITCODE -eq 0) { $ready=$true;break };Start-Sleep -Seconds 2
   }
   if (-not $ready) { throw 'Temporary migrator readiness timeout' }
   & docker stop --time 30 $migrator | Out-Null
   if ($LASTEXITCODE -ne 0) { throw 'Temporary migrator could not be stopped' }
   & docker rm $migrator | Out-Null
   Invoke-Stage migrated | Out-Null
  }
  Invoke-Stage import | Out-Null
 }
 if ($Stage -ne 'import-only') {
  & docker @app up -d --no-deps backend
  if ($LASTEXITCODE -ne 0) { throw 'Dataset may be committed; backend startup failed' }
  $deadline=[DateTime]::UtcNow.AddSeconds(600)
  $ready=$false
  while ([DateTime]::UtcNow -lt $deadline) {
   $id=(& docker @app ps --all --quiet backend)
   if ($id) {
    $info=(& docker inspect $id | ConvertFrom-Json)[0]
    if ($info.State.Health.Status -eq 'healthy') { $ready=$true; break }
    if ($info.State.Status -in @('exited','dead')) { throw 'Dataset may be committed; backend exited' }
   }
   Start-Sleep -Seconds 2
  }
  if (-not $ready) { throw 'Dataset may be committed; backend readiness timeout' }
  Invoke-Stage report-ready
 }
} finally {
 $safe=$true
 $mi=(& docker inspect $migrator 2>$null | ConvertFrom-Json)
 if ($LASTEXITCODE -eq 0) {
  if ($mi[0].Config.Labels.'demo-bootstrap.invocation' -ne $token) { $safe=$false }
  else { & docker stop --time 30 $migrator | Out-Null; if ($LASTEXITCODE -eq 0) { & docker rm $migrator | Out-Null } else { $safe=$false } }
 }
 $info=(& docker inspect $worker 2>$null | ConvertFrom-Json)
 if ($LASTEXITCODE -eq 0) {
  if ($info[0].Config.Labels.'demo-bootstrap.invocation' -ne $token) { $safe=$false }
  else {
   & docker stop --time 30 $worker | Out-Null
   $state=(& docker inspect $worker --format '{{.State.Running}}' 2>$null)
   if ($state -eq 'true') { $safe=$false } elseif ($LASTEXITCODE -eq 0) { & docker rm $worker | Out-Null }
  }
 } else {
  & docker info *> $null
  if ($LASTEXITCODE -ne 0) { $safe=$false }
 }
 if ($lockId -and $safe) {
  $info=(& docker inspect $lockId 2>$null | ConvertFrom-Json)
  if ($LASTEXITCODE -eq 0 -and $info[0].Config.Labels.'demo-bootstrap.invocation' -eq $token) { & docker rm $lockId | Out-Null }
 }
}
