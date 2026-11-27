$ErrorActionPreference='Stop'
$token=[guid]::NewGuid().ToString()
$lockId=(& docker create --name backend-swe-demo-bootstrap-lock --network none --label "demo-bootstrap.invocation=$token" --entrypoint python backend-swe-demo-bootstrap:local -c pass)
if ($LASTEXITCODE -ne 0) { throw 'Dedicated daemon lock occupied' }
try {
 & docker run --rm --network backend-swe-demo_default --env-file .private/demo-bootstrap/verification/demo.env --env PYTHONPATH=/app --mount type=bind,source=C:/Users/TrinhThanh/Downloads/SE_Project/Backend-SWE/tools/demo-bootstrap,target=/app,readonly --mount type=bind,source=C:/Users/TrinhThanh/Downloads/SE_Project/Backend-SWE/demo/src/main/resources/db/migration,target=/migrations,readonly --mount type=bind,source=C:/Users/TrinhThanh/Downloads/SE_Project/Backend-SWE/.private/demo-bootstrap/preparation/demo-v6-candidate,target=/candidate,readonly --mount type=bind,source=C:/Users/TrinhThanh/Downloads/SE_Project/Backend-SWE/.private/demo-bootstrap/verification,target=/reports --entrypoint python backend-swe-demo-bootstrap:local /reports/schema-check.py
 $result=$LASTEXITCODE
} finally {
 $info=(& docker inspect $lockId | ConvertFrom-Json)[0]
 if ($info.Config.Labels.'demo-bootstrap.invocation' -eq $token) { & docker rm $lockId | Out-Null }
}
exit $result
