<#
文件说明：项目一键启动脚本。
作用：检查环境后分别启动后端 FastAPI 和前端 Vite 开发服务。
#>

param( # 声明脚本可接收的命令行参数。
    [switch]$NoBrowser, # 声明脚本可接收的命令行参数。
    [switch]$NoPause # 声明脚本可接收的命令行参数。
)

$ErrorActionPreference = "Stop" # 设置 $ErrorActionPreference，保存后续处理需要使用的值。

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path # 设置 $Root，保存后续处理需要使用的值。
$BackendDir = Join-Path $Root "backend" # 设置 $BackendDir，保存后续处理需要使用的值。
$FrontendPort = 5173 # 设置 $FrontendPort，保存后续处理需要使用的值。
$BackendPort = 8000 # 设置 $BackendPort，保存后续处理需要使用的值。
$FrontendUrl = "http://127.0.0.1:$FrontendPort" # 设置 $FrontendUrl，保存后续处理需要使用的值。
$BackendHealthUrl = "http://127.0.0.1:$BackendPort/api/health" # 设置 $BackendHealthUrl，保存后续处理需要使用的值。
$PowerShellExe = Join-Path $PSHOME "powershell.exe" # 设置 $PowerShellExe，保存后续处理需要使用的值。

function Write-Info($Message) { # 定义 Write-Info 函数，把这段处理逻辑封装成可复用入口。
    Write-Host "[start] $Message" # 向终端输出提示或检索结果，方便用户查看。
}

function Fail($Message) { # 定义 Fail 函数，把这段处理逻辑封装成可复用入口。
    Write-Host "[error] $Message" -ForegroundColor Red # 向终端输出提示或检索结果，方便用户查看。
    if (-not $NoPause) { # 判断条件是否成立，从而选择要执行的分支逻辑。
        Write-Host "Press any key to exit..." # 向终端输出提示或检索结果，方便用户查看。
        [void][System.Console]::ReadKey($true) # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    exit 1 # 调用这行代码对应的处理能力，推进当前业务流程。
}

function Test-PortListening([int]$Port) { # 定义 Test-PortListening 函数，把这段处理逻辑封装成可复用入口。
    $conn = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort $Port -State Listen -ErrorAction SilentlyContinue # 设置 $conn，保存后续处理需要使用的值。
    return $null -ne $conn # 返回计算或组装后的结果，交给调用方继续使用。
}

function Test-HttpOk([string]$Url) { # 定义 Test-HttpOk 函数，把这段处理逻辑封装成可复用入口。
    try { # 调用这行代码对应的处理能力，推进当前业务流程。
        $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2 # 设置 $response，保存后续处理需要使用的值。
        return $response.StatusCode -ge 200 -and $response.StatusCode -lt 500 # 返回计算或组装后的结果，交给调用方继续使用。
    } catch { # 调用这行代码对应的处理能力，推进当前业务流程。
        return $false # 返回计算或组装后的结果，交给调用方继续使用。
    }
}

function Wait-Http([string]$Url, [int]$Seconds) { # 定义 Wait-Http 函数，把这段处理逻辑封装成可复用入口。
    $deadline = (Get-Date).AddSeconds($Seconds) # 设置 $deadline，保存后续处理需要使用的值。
    while ((Get-Date) -lt $deadline) { # 在条件满足时持续循环，用于连续读取或重复处理。
        if (Test-HttpOk $Url) { # 判断条件是否成立，从而选择要执行的分支逻辑。
            return $true # 返回计算或组装后的结果，交给调用方继续使用。
        }
        Start-Sleep -Milliseconds 700 # 调用这行代码对应的处理能力，推进当前业务流程。
    }
    return $false # 返回计算或组装后的结果，交给调用方继续使用。
}

function Get-NodeExe { # 定义 Get-NodeExe 函数，把这段处理逻辑封装成可复用入口。
    $localNode = Join-Path $Root "backend\venv\Lib\site-packages\playwright\driver\node.exe" # 设置 $localNode，保存后续处理需要使用的值。
    if (Test-Path $localNode) { # 判断条件是否成立，从而选择要执行的分支逻辑。
        return $localNode # 返回计算或组装后的结果，交给调用方继续使用。
    }

    $pathNode = Get-Command node.exe -ErrorAction SilentlyContinue # 设置 $pathNode，保存后续处理需要使用的值。
    if ($pathNode) { # 判断条件是否成立，从而选择要执行的分支逻辑。
        return $pathNode.Source # 返回计算或组装后的结果，交给调用方继续使用。
    }

    return $null # 返回计算或组装后的结果，交给调用方继续使用。
}

function Start-ServiceWindow([string]$Title, [string]$WorkingDirectory, [string]$Command) { # 定义 Start-ServiceWindow 函数，把这段处理逻辑封装成可复用入口。
    $quotedTitle = $Title.Replace("'", "''") # 设置 $quotedTitle，保存后续处理需要使用的值。
    $quotedWorkingDirectory = $WorkingDirectory.Replace("'", "''") # 设置 $quotedWorkingDirectory，保存后续处理需要使用的值。
    $script = "`$Host.UI.RawUI.WindowTitle = '$quotedTitle'; Set-Location -LiteralPath '$quotedWorkingDirectory'; $Command" # 设置 $script，保存后续处理需要使用的值。
    Start-Process -FilePath $PowerShellExe -ArgumentList @("-NoExit", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", $script) -WorkingDirectory $WorkingDirectory # 调用 VS Code 或系统默认方式打开命中的源码文件。
}

Write-Info "Project root: $Root" # 调用这行代码对应的处理能力，推进当前业务流程。

$pythonExe = Join-Path $BackendDir "venv\Scripts\python.exe" # 设置 $pythonExe，保存后续处理需要使用的值。
if (-not (Test-Path $pythonExe)) { # 判断条件是否成立，从而选择要执行的分支逻辑。
    Fail "Backend venv was not found: $pythonExe. Create backend\venv and install backend\requirements.txt first." # 调用这行代码对应的处理能力，推进当前业务流程。
}

$nodeExe = Get-NodeExe # 设置 $nodeExe，保存后续处理需要使用的值。
if (-not $nodeExe) { # 判断条件是否成立，从而选择要执行的分支逻辑。
    Fail "node.exe was not found. Install Node.js or keep the Playwright bundled node.exe inside backend\venv." # 调用这行代码对应的处理能力，推进当前业务流程。
}

$viteJs = Join-Path $Root "node_modules\vite\bin\vite.js" # 设置 $viteJs，保存后续处理需要使用的值。
if (-not (Test-Path $viteJs)) { # 判断条件是否成立，从而选择要执行的分支逻辑。
    Fail "Frontend dependency was not found: $viteJs. Run npm install in the project root first." # 调用这行代码对应的处理能力，推进当前业务流程。
}

$uvicornCheck = & $pythonExe -c "import uvicorn" 2>$null # 设置 $uvicornCheck，保存后续处理需要使用的值。
if ($LASTEXITCODE -ne 0) { # 判断条件是否成立，从而选择要执行的分支逻辑。
    Fail "uvicorn is missing from backend venv. Run backend\venv\Scripts\python.exe -m pip install -r backend\requirements.txt." # 调用这行代码对应的处理能力，推进当前业务流程。
}

if (Test-PortListening $BackendPort) { # 判断条件是否成立，从而选择要执行的分支逻辑。
    if (Test-HttpOk $BackendHealthUrl) { # 判断条件是否成立，从而选择要执行的分支逻辑。
        Write-Info "Backend is already running: $BackendHealthUrl" # 调用这行代码对应的处理能力，推进当前业务流程。
    } else { # 调用这行代码对应的处理能力，推进当前业务流程。
        Fail "Port $BackendPort is occupied, but it is not a usable backend for this project. Close that process first." # 调用这行代码对应的处理能力，推进当前业务流程。
    }
} else { # 调用这行代码对应的处理能力，推进当前业务流程。
    Write-Info "Starting backend: http://127.0.0.1:$BackendPort" # 调用这行代码对应的处理能力，推进当前业务流程。
    $backendCommand = "& '$pythonExe' -m uvicorn app.main:app --host 127.0.0.1 --port $BackendPort" # 设置 $backendCommand，保存后续处理需要使用的值。
    Start-ServiceWindow "ARetrospective Backend :$BackendPort" $BackendDir $backendCommand # 调用这行代码对应的处理能力，推进当前业务流程。
}

if (Test-PortListening $FrontendPort) { # 判断条件是否成立，从而选择要执行的分支逻辑。
    if (Test-HttpOk $FrontendUrl) { # 判断条件是否成立，从而选择要执行的分支逻辑。
        Write-Info "Frontend is already running: $FrontendUrl" # 调用这行代码对应的处理能力，推进当前业务流程。
    } else { # 调用这行代码对应的处理能力，推进当前业务流程。
        Fail "Port $FrontendPort is occupied, but it is not a usable frontend for this project. Close that process first." # 调用这行代码对应的处理能力，推进当前业务流程。
    }
} else { # 调用这行代码对应的处理能力，推进当前业务流程。
    Write-Info "Starting frontend: $FrontendUrl" # 调用这行代码对应的处理能力，推进当前业务流程。
    $frontendCommand = "& '$nodeExe' '$viteJs' --host 127.0.0.1 --port $FrontendPort --strictPort" # 设置 $frontendCommand，保存后续处理需要使用的值。
    Start-ServiceWindow "ARetrospective Frontend :$FrontendPort" $Root $frontendCommand # 调用这行代码对应的处理能力，推进当前业务流程。
}

Write-Info "Waiting for services..." # 调用这行代码对应的处理能力，推进当前业务流程。
$backendReady = Wait-Http $BackendHealthUrl 45 # 设置 $backendReady，保存后续处理需要使用的值。
$frontendReady = Wait-Http $FrontendUrl 45 # 设置 $frontendReady，保存后续处理需要使用的值。

if (-not $backendReady) { # 判断条件是否成立，从而选择要执行的分支逻辑。
    Write-Host "[warn] Backend did not pass health check within 45 seconds. Check the Backend window." -ForegroundColor Yellow # 向终端输出提示或检索结果，方便用户查看。
}
if (-not $frontendReady) { # 判断条件是否成立，从而选择要执行的分支逻辑。
    Write-Host "[warn] Frontend did not respond within 45 seconds. Check the Frontend window." -ForegroundColor Yellow # 向终端输出提示或检索结果，方便用户查看。
}

if ($backendReady -and $frontendReady) { # 判断条件是否成立，从而选择要执行的分支逻辑。
    Write-Info "Ready: $FrontendUrl" # 调用这行代码对应的处理能力，推进当前业务流程。
    if (-not $NoBrowser) { # 判断条件是否成立，从而选择要执行的分支逻辑。
        Start-Process $FrontendUrl # 调用 VS Code 或系统默认方式打开命中的源码文件。
    }
} else { # 调用这行代码对应的处理能力，推进当前业务流程。
    Write-Host "[warn] Start commands were sent, but at least one service is not ready yet." -ForegroundColor Yellow # 向终端输出提示或检索结果，方便用户查看。
}

Write-Host "" # 向终端输出提示或检索结果，方便用户查看。
Write-Host "Frontend: $FrontendUrl" # 向终端输出提示或检索结果，方便用户查看。
Write-Host "Backend health: $BackendHealthUrl" # 向终端输出提示或检索结果，方便用户查看。
Write-Host "To stop the project: close the Backend and Frontend PowerShell windows." # 向终端输出提示或检索结果，方便用户查看。
Write-Host "" # 向终端输出提示或检索结果，方便用户查看。
if (-not $NoPause) { # 判断条件是否成立，从而选择要执行的分支逻辑。
    Write-Host "Press any key to close this launcher. Service windows will keep running..." # 向终端输出提示或检索结果，方便用户查看。
    [void][System.Console]::ReadKey($true) # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
