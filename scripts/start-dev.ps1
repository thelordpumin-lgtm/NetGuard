<#
.SYNOPSIS
    Starts the NetGuard local development stack (FastAPI backend + Vite frontend) strictly inside this repository.

.DESCRIPTION
    Launches the backend from backend\.venv on 127.0.0.1:8000 and the frontend Vite dev server on
    127.0.0.1:5173 without modifying files outside the NetGuard repository root.

.PARAMETER BackendOnly
    Start only the FastAPI backend on http://127.0.0.1:8000.

.PARAMETER FrontendOnly
    Start only the Vite frontend on http://127.0.0.1:5173.

.PARAMETER SeparateWindows
    Launch backend and frontend in separate PowerShell windows instead of the current console.

.PARAMETER DryRun
    Validate paths and print the resolved startup commands without launching processes.
#>
[CmdletBinding()]
param(
    [switch]$BackendOnly,
    [switch]$FrontendOnly,
    [switch]$SeparateWindows,
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ($BackendOnly -and $FrontendOnly) {
    throw "Cannot specify both -BackendOnly and -FrontendOnly."
}

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDir = Join-Path $RepoRoot "frontend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
$NodeModulesDir = Join-Path $FrontendDir "node_modules"
$EnvFile = Join-Path $RepoRoot ".env"
$EnvExampleFile = Join-Path $RepoRoot ".env.example"

$StartBackend = -not $FrontendOnly
$StartFrontend = -not $BackendOnly

if ($StartBackend -and -not (Test-Path -LiteralPath $VenvPython)) {
    throw "Backend virtualenv Python not found at '$VenvPython'. Create it with 'python -m venv backend\.venv' and install 'backend\requirements-dev.txt'."
}

if ($StartFrontend -and -not (Test-Path -LiteralPath $NodeModulesDir)) {
    throw "Frontend dependencies not found at '$NodeModulesDir'. Run 'npm ci' inside '$FrontendDir'."
}

if (-not (Test-Path -LiteralPath $EnvFile) -and (Test-Path -LiteralPath $EnvExampleFile)) {
    Write-Host "[NetGuard] Note: '.env' not found; backend will use defaults from '.env.example' or environment variables." -ForegroundColor Yellow
}

$BackendArgs = @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload")
$FrontendArgs = @("/c", "npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173")

if ($DryRun) {
    Write-Host "[NetGuard] DryRun summary (repo root: $RepoRoot)" -ForegroundColor Cyan
    if ($StartBackend) {
        Write-Host "  Backend : $VenvPython $($BackendArgs -join ' ') (cwd: $BackendDir)"
    }
    if ($StartFrontend) {
        Write-Host "  Frontend: cmd.exe $($FrontendArgs -join ' ') (cwd: $FrontendDir)"
    }
    return
}

$Processes = New-Object System.Collections.Generic.List[System.Diagnostics.Process]

try {
    if ($StartBackend) {
        Write-Host "[NetGuard] Starting backend at http://127.0.0.1:8000 ..." -ForegroundColor Green
        if ($SeparateWindows) {
            $BackendCmd = "Set-Location -LiteralPath '$BackendDir'; & '$VenvPython' $($BackendArgs -join ' ')"
            $Proc = Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-Command", $BackendCmd) -WorkingDirectory $BackendDir -PassThru
        }
        else {
            $Proc = Start-Process -FilePath $VenvPython -ArgumentList $BackendArgs -WorkingDirectory $BackendDir -NoNewWindow -PassThru
        }
        $Processes.Add($Proc)
    }

    if ($StartFrontend) {
        Write-Host "[NetGuard] Starting frontend at http://127.0.0.1:5173 ..." -ForegroundColor Green
        if ($SeparateWindows) {
            $FrontendCmd = "Set-Location -LiteralPath '$FrontendDir'; npm run dev -- --host 127.0.0.1 --port 5173"
            $Proc = Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-Command", $FrontendCmd) -WorkingDirectory $FrontendDir -PassThru
        }
        else {
            $Proc = Start-Process -FilePath "cmd.exe" -ArgumentList $FrontendArgs -WorkingDirectory $FrontendDir -NoNewWindow -PassThru
        }
        $Processes.Add($Proc)
    }

    if ($SeparateWindows) {
        Write-Host "[NetGuard] Launched in separate PowerShell windows." -ForegroundColor Cyan
        return
    }

    Write-Host "[NetGuard] Stack running. Press Ctrl+C to stop." -ForegroundColor Cyan
    while ($true) {
        foreach ($Proc in $Processes) {
            if ($Proc.HasExited) {
                throw "Process PID $($Proc.Id) exited unexpectedly with code $($Proc.ExitCode)."
            }
        }
        Start-Sleep -Milliseconds 500
    }
}
finally {
    if (-not $SeparateWindows) {
        foreach ($Proc in $Processes) {
            if ($Proc -and -not $Proc.HasExited) {
                Write-Host "[NetGuard] Stopping process PID $($Proc.Id)..." -ForegroundColor Yellow
                Stop-Process -Id $Proc.Id -Force -ErrorAction SilentlyContinue
            }
        }
    }
}
