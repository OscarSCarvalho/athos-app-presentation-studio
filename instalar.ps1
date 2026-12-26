# Instalador do Athos App Presentation Studio para Windows.
# Uso: powershell -ExecutionPolicy Bypass -File instalar.ps1
# (Sem acentos de proposito: o PowerShell 5 le este arquivo como ANSI.)
param([switch]$SemSkill)
$ErrorActionPreference = "Stop"
$raiz = $PSScriptRoot

function Atualizar-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User") + ";" + $env:Path
}
function Tem($nome) { return [bool](Get-Command $nome -ErrorAction SilentlyContinue) }
function Instalar($id, $nome) {
    if (-not (Tem "winget")) { throw "Instale $nome manualmente: o winget nao existe neste Windows." }
    Write-Host "Instalando $nome..."
    winget install --id $id --exact --silent --accept-package-agreements --accept-source-agreements
    Atualizar-Path
}
function Node-Serve {
    if (-not (Tem "node")) { return $false }
    $v = [version]((node --version).TrimStart("v"))
    return $v -ge [version]"22.19.0"
}

Atualizar-Path
Write-Host "== Programas de base"
if (-not (Tem "uv")) { Instalar "astral-sh.uv" "uv" }
if (Tem "node") {
    if (-not (Node-Serve)) { throw "O Node.js instalado ($(node --version)) e antigo. Este projeto precisa do 22.19 ou mais novo. Atualize com: winget upgrade OpenJS.NodeJS.LTS" }
} else { Instalar "OpenJS.NodeJS.LTS" "Node.js" }
if (-not ((Tem "ffmpeg") -and (Tem "ffprobe"))) { Instalar "Gyan.FFmpeg" "FFmpeg" }
foreach ($p in "uv", "node", "npm", "ffmpeg", "ffprobe") {
    if (-not (Tem $p)) { throw "$p ainda nao aparece. Feche este terminal, abra outro e rode o instalador de novo." }
}

Write-Host "`n== Ambiente Python isolado"
$py = Join-Path $raiz ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { uv venv --python 3.12 (Join-Path $raiz ".venv"); if ($LASTEXITCODE) { throw "Falha ao criar o ambiente Python." } }
uv pip install --python $py -r (Join-Path $raiz "requirements.txt")
if ($LASTEXITCODE) { throw "Falha ao instalar as bibliotecas Python." }

Push-Location $raiz
try { & $py -m studio.instalar; if ($LASTEXITCODE) { throw "A instalacao terminou com problemas. Veja a mensagem acima." } }
finally { Pop-Location }

if (-not $SemSkill) {
    $skills = Join-Path $env:USERPROFILE ".claude\skills"
    $atalho = Join-Path $skills "athos-app-presentation-studio"
    New-Item -ItemType Directory -Force $skills | Out-Null
    if ((-not (Test-Path $atalho)) -and ($raiz -ne $atalho)) {
        New-Item -ItemType Junction -Path $atalho -Target $raiz | Out-Null
        Write-Host "Skill ligada ao Claude Code em $atalho"
    }
}
Write-Host "`nInstalacao concluida."
