param([string]$Csv = "", [switch]$SoloInforme)
$ErrorActionPreference = "Stop"
$pythonProyecto = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonProyecto)) {
    throw 'Cree el entorno .venv e instale requirements.txt siguiendo README.md.'
}
Push-Location $PSScriptRoot
try {
    if (-not $SoloInforme) {
        if ($Csv) {
            & $pythonProyecto -m src.preparar_datos --csv $Csv
            if ($LASTEXITCODE) { throw 'Falló la preparación de datos.' }
        }
        & $pythonProyecto -m unittest discover -s tests -v
        if ($LASTEXITCODE) { throw 'Falló una prueba del modelo.' }
        & $pythonProyecto -u -m src.experimentos
        if ($LASTEXITCODE) { throw 'Falló un experimento.' }
        & $pythonProyecto -u -m src.comparar_perdidas
        if ($LASTEXITCODE) { throw 'Falló la comparación de pérdidas.' }
    }
    & $pythonProyecto -m src.verificar_resultados
    if ($LASTEXITCODE) { throw 'Falló la verificación de resultados.' }
    & $pythonProyecto -m src.verificar_comparacion
    if ($LASTEXITCODE) { throw 'Falló la verificación de pérdidas.' }
    & $pythonProyecto -m src.informe_comparacion
    if ($LASTEXITCODE) { throw 'Falló la nota técnica.' }
    & $pythonProyecto -m src.figuras
    if ($LASTEXITCODE) { throw 'Falló la generación de figuras.' }
    & $pythonProyecto -m src.informe
    if ($LASTEXITCODE) { throw 'Falló la generación del informe.' }
    & $pythonProyecto compilar_articulo.py
    if ($LASTEXITCODE) { throw 'Falló la compilación del artículo.' }
} finally {
    Pop-Location
}
