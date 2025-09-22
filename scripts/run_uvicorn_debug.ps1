param(
    [string]$ServerHost = '127.0.0.1',
    [int]$Port = 8000
)

# Start uvicorn with mock env vars and redirect stdout/stderr to server.log
$env:DEBUG_USE_MOCK_SEARCH = '1'
$env:DEBUG_USE_MOCK_LLM = '1'

 $uvicornCmd = "python -m uvicorn app.main:app --host $ServerHost --port $Port"
Write-Output "Starting: $uvicornCmd"

$logFile = Join-Path -Path (Get-Location) -ChildPath 'server.log'
if (Test-Path $logFile) { Remove-Item $logFile -Force }

 # Start python directly, with unbuffered output (-u) so logs appear promptly
 # Build an execution string that performs shell redirection inside the child PowerShell
 # Prefer the workspace virtualenv python if available
 $venvPython = Join-Path -Path (Get-Location) -ChildPath '.venv\Scripts\python.exe'
 if (Test-Path $venvPython) { $pythonExe = $venvPython } else { $pythonExe = 'python' }
 $execCmd = "`"$pythonExe`" -u -m uvicorn app.main:app --host $ServerHost --port $Port > '$logFile' 2>&1"
 $proc = Start-Process -FilePath powershell -ArgumentList '-NoProfile','-Command',$execCmd -PassThru
Write-Output "Started pid: $($proc.Id)"
Write-Output "Waiting 1s for startup logs..."
Start-Sleep -s 1
Write-Output "--- server.log (latest 200 lines) ---"
Get-Content $logFile -Tail 200 | ForEach-Object { Write-Output $_ }

Write-Output "To stop: Stop-Process -Id $($proc.Id) -Force"
