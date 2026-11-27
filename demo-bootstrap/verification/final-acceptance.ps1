$ErrorActionPreference='Stop'
Set-Location -LiteralPath 'C:/Users/TrinhThanh/Downloads/SE_Project/Backend-SWE'
$env:BOOTSTRAP_DAEMON_ID=(& docker info --format '{{.ID}}')
if ($LASTEXITCODE -ne 0) { throw 'Daemon unavailable; no acceptance mutation authorized' }
$helper=@('compose','--project-name','backend-swe-demo-verification','-f','.private/demo-bootstrap/verification/helper.compose.json')
function Invoke-ReadOnly([string]$Script,[string[]]$Arguments=@()) {
 & docker @helper run --rm --no-deps --entrypoint python bootstrap "/reports/operations/$Script" @Arguments
 if ($LASTEXITCODE -ne 0) { throw "Acceptance failed: $Script; no automatic reset or retry" }
}
$deadline=[DateTime]::UtcNow.AddSeconds(3000)
while ($true) {
 $id=(& docker inspect backend-swe-demo-bootstrap-lock --format '{{.Id}}' 2>$null)
 if ($LASTEXITCODE -ne 0) {
  & docker info *> $null
  if ($LASTEXITCODE -ne 0) { throw 'Cannot prove lock absence; no acceptance mutations' }
  break
 }
 if ([DateTime]::UtcNow -gt $deadline) { throw 'Active invocation wait deadline exceeded; lock preserved' }
 Write-Output 'Waiting for active owned bootstrap; no competing mutation.'
 Start-Sleep -Seconds 30
}
Invoke-ReadOnly acceptance.py @('initial','--name','final-initial')
Invoke-ReadOnly coverage.py
Invoke-ReadOnly final-credentials.py
& .private/demo-bootstrap/verification/locked-operation.ps1 -Script database-negatives.py
& .private/demo-bootstrap/verification/locked-operation.ps1 -Script ownership-negative.py
& .private/demo-bootstrap/verification/readiness-fault.ps1
& .private/demo-bootstrap/verification/locked-operation.ps1 -Script cleanup-fixture.py
Invoke-ReadOnly acceptance.py @('snapshot','--name','before-final-normal')
& .private/demo-bootstrap/verification/normal-driver.ps1 -Stage normal *> .private/demo-bootstrap/reports/acceptance/final-normal.log
Invoke-ReadOnly acceptance.py @('snapshot','--name','after-final-normal')
python .private/demo-bootstrap/verification/compare-final.py
if ($LASTEXITCODE -ne 0) { throw 'Final normal preservation verification failed' }
$response=Invoke-WebRequest -Uri 'http://127.0.0.1:18081/api/products?q=catalog-readiness-probe&page=0&size=1' -TimeoutSec 30
if ($response.StatusCode -ne 200) { throw 'Actual host loopback readiness failed' }
[ordered]@{result='PASS';backend='http://127.0.0.1:18081';http_status=200;response_body_recorded=$false} | ConvertTo-Json | Set-Content -Encoding utf8 .private/demo-bootstrap/reports/final/host-readiness.json
python .private/demo-bootstrap/verification/scope-check.py
if ($LASTEXITCODE -ne 0) { throw 'Protected scope drift' }
python .private/demo-bootstrap/verification/secret-scan.py
if ($LASTEXITCODE -ne 0) { throw 'Secret scan failed' }
if (Test-Path .specify/extensions.yml) { throw 'New extension hooks require inspection before final completion' }
python .private/demo-bootstrap/verification/finalize.py
if ($LASTEXITCODE -ne 0) { throw 'Evidence reconciliation failed' }
python .private/demo-bootstrap/verification/secret-scan.py
if ($LASTEXITCODE -ne 0) { throw 'Final generated-report secret scan failed' }
python .private/demo-bootstrap/verification/finalize.py
if ($LASTEXITCODE -ne 0) { throw 'Final reconciliation failed' }
Write-Output 'ACCEPTANCE COMPLETE: backend healthy, full dataset verified; native host/cross-checkout gaps and missing frontend explicitly recorded.'
