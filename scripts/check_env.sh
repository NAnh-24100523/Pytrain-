#!/usr/bin/env bash
# Kiểm tra nhanh môi trường Python (Linux/macOS). Chạy từ thư mục pychain: bash scripts/check_env.sh
[ -f pyproject.toml ] || { echo "[LỖI] Hãy chạy từ thư mục gốc pychain."; exit 1; }
command -v uv >/dev/null 2>&1 || { echo "[LỖI] Chưa có uv: curl -LsSf https://astral.sh/uv/install.sh | sh  (rồi mở terminal mới)"; exit 1; }
echo "[OK] $(uv --version)"
uv sync --frozen || { echo "[LỖI] uv sync thất bại"; exit 1; }
uv run --frozen python scripts/check_env.py
