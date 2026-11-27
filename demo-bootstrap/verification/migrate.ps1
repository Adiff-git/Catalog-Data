$ErrorActionPreference='Stop'
$root='C:/Users/TrinhThanh/Downloads/SE_Project/Backend-SWE'
Set-Location -LiteralPath $root
$composeArgs=@('compose','--project-name','backend-swe-demo','--env-file','.private/demo-bootstrap/verification/demo.env','-f','compose.dev.yaml')
$token=[guid]::NewGuid().ToString()
$lockId=$null
$migratorId=$null
try {
 $lockId=(& docker create --name backend-swe-demo-bootstrap-lock --network none --label "demo-bootstrap.invocation=$token" --label demo-bootstrap.project=backend-swe-demo --label demo-bootstrap.database=backend_demo --label demo-bootstrap.bucket=backend-demo-images --entrypoint python backend-swe-demo-bootstrap:local -c pass)
 if ($LASTEXITCODE -ne 0) { throw 'Dedicated lock is occupied' }
 $existing=(& docker ps -aq --filter label=com.docker.compose.project=backend-swe-demo --filter label=com.docker.compose.service=postgres)
 if ($existing) { throw 'This initial migration verification only permits a proven new dedicated project' }
 $checkpointNames=@(& docker volume ls --format '{{.Name}}')
 if ($checkpointNames -contains 'backend-swe-demo_product-checkpoints') { throw 'Initial verification expected no existing checkpoint volume' }
 & docker volume create --label com.docker.compose.project=backend-swe-demo --label com.docker.compose.volume=product-checkpoints backend-swe-demo_product-checkpoints | Out-Null
 if ($LASTEXITCODE -ne 0) { throw 'Checkpoint initialization failed' }
 & docker run --rm --network none --mount type=volume,source=backend-swe-demo_product-checkpoints,target=/catalog-checkpoints --entrypoint python backend-swe-demo-bootstrap:local -c 'import os; assert os.access("/catalog-checkpoints",os.W_OK)'
 if ($LASTEXITCODE -ne 0) { throw 'Non-root checkpoint volume is not writable' }
 & docker @composeArgs up -d --wait postgres localstack image-storage mailpit
 if ($LASTEXITCODE -ne 0) { throw 'Infrastructure failed readiness' }
 & docker @composeArgs build backend *> .private/demo-bootstrap/verification/backend-build.log
 if ($LASTEXITCODE -ne 0) { throw 'Existing backend build failed; inspect private backend-build.log' }
 $migratorId=(& docker @composeArgs run -d --no-deps --name "backend-swe-demo-migration-verification-$token" --label "demo-bootstrap.invocation=$token" -e SERVER_ADDRESS=127.0.0.1 -e SECURITY_IDENTITY_ENABLED=false -e SECURITY_VERIFICATION_ENABLED=false -e SECURITY_VERIFICATION_MAIL_WORKER_ENABLED=false -e SECURITY_AUTH_CLEANUP_ENABLED=false -e BEHAVIOR_RETENTION_ENABLED=false backend)
 if ($LASTEXITCODE -ne 0) { throw 'Temporary migrator failed to start' }
 $deadline=[DateTime]::UtcNow.AddSeconds(600)
 $ready=$false
 while ([DateTime]::UtcNow -lt $deadline) {
  $migratorInfo=(& docker inspect $migratorId | ConvertFrom-Json)[0]
  if (-not $migratorInfo.State.Running) { throw 'Temporary migrator exited before readiness' }
  if ($migratorInfo.NetworkSettings.Ports.PSObject.Properties.Value | Where-Object { $_ }) { throw 'Temporary migrator unexpectedly published ports' }
  & docker exec $migratorId wget -q -O /dev/null 'http://127.0.0.1:8080/api/products?q=catalog-readiness-probe&page=0&size=1' 2>$null
  if ($LASTEXITCODE -eq 0) { $ready=$true; break }
  Start-Sleep -Seconds 2
 }
 if (-not $ready) { throw 'Migrator readiness deadline exceeded' }
 & docker stop --time 30 $migratorId | Out-Null
 if ($LASTEXITCODE -ne 0) { throw 'Could not stop migrator' }
 [ordered]@{result='PASS';scope='Existing backend Flyway and internal readiness on new dedicated empty target; no business import';host='Windows PowerShell operational driver; native Bash lifecycle remains unverified';published_ports=0;database='backend_demo';bucket='backend-demo-images';project='backend-swe-demo'} | ConvertTo-Json | Set-Content -Encoding utf8 .private/demo-bootstrap/verification/migration-readiness.json
 Write-Output 'PASS: dedicated infrastructure and unpublished migration readiness; no business import.'
} finally {
 if ($migratorId) {
  $info=(& docker inspect $migratorId 2>$null | ConvertFrom-Json)
  if ($LASTEXITCODE -eq 0 -and $info[0].Config.Labels.'demo-bootstrap.invocation' -eq $token) { & docker stop --time 30 $migratorId | Out-Null; & docker rm $migratorId | Out-Null }
 }
 if ($lockId) {
  $info=(& docker inspect $lockId 2>$null | ConvertFrom-Json)
  if ($LASTEXITCODE -eq 0 -and $info[0].Config.Labels.'demo-bootstrap.invocation' -eq $token) { & docker rm $lockId | Out-Null }
 }
}
