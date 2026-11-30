$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "`n[1/4] Python unit tests" -ForegroundColor Magenta
python -m unittest discover -s tests -v

Write-Host "`n[2/4] Python compile check" -ForegroundColor Magenta
python -m compileall -q draven tests benchmarks
if ($LASTEXITCODE -eq 0) { Write-Host "compile OK" -ForegroundColor Green }

Write-Host "`n[3/4] Frontend production build" -ForegroundColor Magenta
Set-Location "$root\app"
& 'C:\Program Files\nodejs\npm.cmd' run build

Write-Host "`n[4/4] C++ engine self-check (if built)" -ForegroundColor Magenta
Set-Location "$root\cpp"
if (Test-Path build\CTestTestfile.cmake) {
  & cmake --build build | Out-Null
  & ctest --test-dir build --output-on-failure
} else {
  Write-Host "C++ build directory not present; run cmake configure first." -ForegroundColor Yellow
}
