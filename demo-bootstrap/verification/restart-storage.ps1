$ErrorActionPreference='Stop'
Set-Location -LiteralPath 'C:/Users/TrinhThanh/Downloads/SE_Project/Backend-SWE'
$env:BOOTSTRAP_DAEMON_ID=(& docker info --format '{{.ID}}')
if ($LASTEXITCODE -ne 0) { throw 'Cannot establish daemon identity' }
$token=[guid]::NewGuid().ToString();$lockId=$null
$app=@('compose','--project-name','backend-swe-demo','--env-file','.private/demo-bootstrap/verification/demo.env','-f','compose.dev.yaml','-f','.private/demo-bootstrap/verification/project.compose.yaml')
try {
 $lockId=(& docker create --name backend-swe-demo-bootstrap-lock --network none --label "demo-bootstrap.invocation=$token" --label demo-bootstrap.project=backend-swe-demo --entrypoint python backend-swe-demo-bootstrap:reset-fix -c pass)
 if ($LASTEXITCODE -ne 0) { throw 'Global lock occupied' }
 $ids=@{}
 foreach ($service in @('localstack','image-storage')) {
  $id=(& docker @app ps --all --quiet $service)
  $info=(& docker inspect $id | ConvertFrom-Json)[0]
  if ($info.Config.Labels.'com.docker.compose.project' -ne 'backend-swe-demo' -or $info.Config.Labels.'com.docker.compose.service' -ne $service) { throw 'Storage ownership mismatch' }
  $ids[$service]=$id
 }
 & docker @app up -d --wait --no-deps --force-recreate localstack
 if ($LASTEXITCODE -ne 0) { throw 'Owned LocalStack failed readiness' }
 & docker @app up -d --wait --no-deps --force-recreate image-storage
 if ($LASTEXITCODE -ne 0) { throw 'Owned namespace gateway failed readiness' }
 foreach ($service in @('localstack','image-storage')) { if ((& docker @app ps --quiet $service) -eq $ids[$service]) { throw 'Storage recreation not observed' } }
 & docker compose --project-name backend-swe-demo-verification -f .private/demo-bootstrap/verification/helper.compose.json run --rm --no-deps --entrypoint python bootstrap /reports/operations/storage-after-reset.py
 if ($LASTEXITCODE -ne 0) { throw 'Checkpoint durability check failed' }
 $before=Get-Content .private/demo-bootstrap/reports/acceptance/postgres-volume-before.json -Raw | ConvertFrom-Json
 $after=(& docker volume inspect backend-swe-demo_postgres-data | ConvertFrom-Json)[0]
 if ($before.name -ne $after.Name -or $before.created_at -ne $after.CreatedAt) { throw 'PostgreSQL volume identity changed' }
 [ordered]@{result='PASS';name=$after.Name;created_at=$after.CreatedAt;volume_preserved=$true;recreated_services=@('localstack','image-storage')} | ConvertTo-Json | Set-Content -Encoding utf8 .private/demo-bootstrap/reports/acceptance/postgres-volume-after.json
} finally {
 if ($lockId) {
  $owner=(& docker inspect $lockId --format '{{index .Config.Labels "demo-bootstrap.invocation"}}' 2>$null)
  if ($owner -eq $token) { & docker rm $lockId | Out-Null }
 }
}
