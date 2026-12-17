# Kiem tra nhanh moi truong Python (Windows). Chay tu thu muc pychain:
#   powershell -ExecutionPolicy Bypass -File scripts\check_env.ps1
# (Tep nay co y viet khong dau de tranh loi ma hoa tren PowerShell 5.1.)
if (-not (Test-Path "pyproject.toml")) { Write-Host "[LOI] Hay chay tu thu muc goc pychain." -ForegroundColor Red; exit 1 }
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  Write-Host "[LOI] Chua co uv. Cai: powershell -ExecutionPolicy ByPass -c ""irm https://astral.sh/uv/install.ps1 | iex"" roi MO LAI terminal." -ForegroundColor Red
  exit 1
}
Write-Host ("[OK] " + (uv --version)) -ForegroundColor Green
$env:PYTHONIOENCODING = "utf-8"
uv sync --frozen
if ($LASTEXITCODE -ne 0) { Write-Host "[LOI] uv sync that bai - xem thong bao phia tren." -ForegroundColor Red; exit 1 }
uv run --frozen python scripts/check_env.py
exit $LASTEXITCODE
