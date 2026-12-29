# Entorno compartido de Metamatematico.
# Redirige TODO lo que la app escribe (temporales y cachés) al disco E:,
# porque C: va justo de espacio. Lo cargan Metamatematico.ps1 y launch_local.ps1.

$appDir   = "E:\Metamatematico"
$cacheDir = "$appDir\cache"
$tmpDir   = "$appDir\tmp"

foreach ($d in @($tmpDir, "$cacheDir\huggingface", "$cacheDir\torch", "$cacheDir\pip", "$appDir\logs")) {
    New-Item -ItemType Directory -Force -Path $d | Out-Null
}

# Temporales (Lean escribe .lean via tempfile.NamedTemporaryFile)
$env:TMP  = $tmpDir
$env:TEMP = $tmpDir

# Cachés de modelos y datasets
$env:HF_HOME            = "$cacheDir\huggingface"
$env:HUGGINGFACE_HUB_CACHE = "$cacheDir\huggingface\hub"
$env:TORCH_HOME         = "$cacheDir\torch"
$env:XDG_CACHE_HOME     = $cacheDir
$env:PIP_CACHE_DIR      = "$cacheDir\pip"

# Streamlit: sin telemetria ni carpeta de estado en C:
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = "false"

# Traza detallada del nucleo (area detectada, tactica, resultado de Lean).
# Las librerias de red se mantienen en WARNING desde app.py. Pon "INFO" para
# volver a la traza corta.
$env:NLE_LOG_LEVEL = "DEBUG"

# EL REGISTRO DEL ARRANQUE ANTERIOR SE GUARDA (28-12-2026). Start-Process abre su
# fichero de salida desde cero, asi que cada arranque borraba los errores del
# anterior: tras una sesion con fallos bastaba reiniciar para no poder saber que
# habia pasado. Antes de arrancar se aparta con su fecha en logs\anteriores, y de
# cada registro se conservan los 20 ultimos. Lo llaman los dos lanzadores.
function Save-PreviousLog {
    param([string[]]$Paths, [string]$Folder = "$appDir\logs\anteriores", [int]$Keep = 20)
    New-Item -ItemType Directory -Force -Path $Folder | Out-Null
    foreach ($p in $Paths) {
        $f = Get-Item -LiteralPath $p -ErrorAction SilentlyContinue
        if (-not $f -or $f.Length -eq 0) { continue }
        $name = "{0}_{1:yyyy-MM-dd_HHmmss}{2}" -f $f.BaseName, $f.LastWriteTime, $f.Extension
        Move-Item -LiteralPath $f.FullName -Destination (Join-Path $Folder $name) -Force `
            -ErrorAction SilentlyContinue
        Get-ChildItem -LiteralPath $Folder -Filter "$($f.BaseName)_*$($f.Extension)" |
            Sort-Object Name -Descending | Select-Object -Skip $Keep |
            Remove-Item -Force -ErrorAction SilentlyContinue
    }
}
