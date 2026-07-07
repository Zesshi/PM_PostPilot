param(
    [string]$WorkspaceFolder = $PSScriptRoot,
    [string]$PythonPath = $env:VSCODE_PYTHON_INTERPRETER
)

$logDir = Join-Path $WorkspaceFolder 'logs'
New-Item -ItemType Directory -Force $logDir | Out-Null

$existingNumbers = Get-ChildItem -Path $logDir -Filter 'postpilot-*.log' -ErrorAction SilentlyContinue | ForEach-Object {
    if ($_.BaseName -like 'postpilot-*') {
        $suffix = $_.BaseName.Substring('postpilot-'.Length)
        if ($suffix -match '^[0-9]{4}$') {
            [int]$suffix
        }
    }
}

$nextNumber = [int](if ($existingNumbers) {
    [int](($existingNumbers | Measure-Object -Maximum).Maximum) + 1
} else {
    1
})

$logFile = Join-Path $logDir ('postpilot-{0:D4}.log' -f $nextNumber)
Write-Host "Logging agent output to $logFile"

if (-not $PythonPath) {
    throw "Python path was not provided via VSCODE_PYTHON_INTERPRETER."
}

$venvPythonPath = Join-Path $WorkspaceFolder '.venv\Scripts\python.exe'
if (Test-Path $venvPythonPath) {
    $PythonPath = $venvPythonPath
}

$PythonPath = $PythonPath.Trim('"')

$pythonArgs = @(
    '-m'
    'debugpy'
    '--listen'
    '127.0.0.1:5679'
    'main.py'
    '--port'
    '8088'
)

Write-Host "Using Python interpreter $PythonPath"

& $PythonPath @pythonArgs *>&1 | Tee-Object -FilePath $logFile -Append
