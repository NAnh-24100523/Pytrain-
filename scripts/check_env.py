"""Kiểm tra môi trường Python cho lộ trình thực hành Python (FIS702017).

Chạy từ thư mục pychain:   uv run python scripts/check_env.py
(Không dùng uv: kích hoạt .venv rồi `python scripts/check_env.py`.)
"""

from __future__ import annotations

import importlib.metadata as md
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ok = True


def p(tag: str, msg: str) -> None:
    global ok
    color = {"OK": "\033[32m", "LỖI": "\033[31m", "CHÚ Ý": "\033[33m"}[tag]
    if tag == "LỖI":
        ok = False
    print(f"{color}[{tag}]\033[0m {msg}")


def main() -> None:
    os.chdir(ROOT)
    v = sys.version_info
    if (3, 10) <= v[:2] <= (3, 12):
        p("OK" if v[:2] == (3, 12) else "CHÚ Ý", f"Python {v.major}.{v.minor}.{v.micro} (khuyến nghị 3.12)")
    else:
        p("LỖI", f"Python {v.major}.{v.minor} – cần 3.10–3.12. Chạy bằng `uv run …` để uv tự dùng 3.12.")
    if ".venv" not in sys.prefix:
        p("CHÚ Ý", f"Không chạy trong môi trường ảo của dự án ({sys.prefix}). Dùng `uv run python …`.")
    else:
        p("OK", "Đang dùng môi trường ảo .venv của dự án")
    here = str(ROOT)
    if re.search(r"[^\x00-\x7f]", here) or " " in here or "OneDrive" in here:
        p("CHÚ Ý", f"Đường dẫn '{here}' có dấu/khoảng trắng/OneDrive – nên đặt tại C:\\pychain hoặc ~/pychain")
    else:
        p("OK", f"Đường dẫn dự án: {here}")

    pins = dict(
        re.findall(r'"([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?==([^"]+)"', (ROOT / "pyproject.toml").read_text("utf-8"))
    )
    bad = []
    for name, want in pins.items():
        try:
            have = md.version(name)
            if have != want:
                bad.append(f"{name} {have} (cần {want})")
        except md.PackageNotFoundError:
            bad.append(f"{name} CHƯA CÀI")
    if bad:
        p("LỖI", "Sai/thiếu gói: " + "; ".join(bad[:8]) + " → chạy `uv sync`")
    else:
        p("OK", f"{len(pins)} gói đúng phiên bản ghim")

    try:
        from eth_hash.auto import keccak

        assert keccak(b"").hex().startswith("c5d2460186f7233c")
        p("OK", "Keccak-256 (eth-hash, backend pycryptodome)")
    except Exception as e:  # noqa: BLE001
        p("LỖI", f"eth-hash không hoạt động: {e}")
    try:
        from web3 import EthereumTesterProvider, Web3

        w3 = Web3(EthereumTesterProvider())
        assert w3.eth.block_number == 0
        p("OK", "web3.py + eth-tester (chuỗi giả lập trong bộ nhớ)")
    except Exception as e:  # noqa: BLE001
        p("LỖI", f"web3/eth-tester lỗi: {e}")
    try:
        from labs.common.evm import CONTRACTS, compile_vyper

        abi, _ = compile_vyper(str(CONTRACTS / "LabToken.vy"))
        p("OK", f"Trình biên dịch Vyper {md.version('vyper')} ({len(abi)} mục ABI)")
    except Exception as e:  # noqa: BLE001
        p("LỖI", f"Biên dịch Vyper lỗi: {e}")
    try:
        import boa

        c = boa.loads("x: public(uint256)\n@external\ndef s(v: uint256):\n    self.x = v\n")
        c.s(7)
        assert c.x() == 7
        p("OK", "titanoboa (EVM trong tiến trình Python)")
    except Exception as e:  # noqa: BLE001
        p("LỖI", f"titanoboa lỗi: {e}")
    for t in ("anvil", "cast"):
        p(
            "OK" if shutil.which(t) else "CHÚ Ý",
            f"{t}: {'có' if shutil.which(t) else 'chưa có (chỉ cần cho phần chạy trên Anvil ở A1, A8, A9, A12 – tùy chọn)'}",
        )
    free = shutil.disk_usage(ROOT).free / 2**30
    p("OK" if free >= 2 else "CHÚ Ý", f"Ổ đĩa trống: {free:.1f} GB")
    print(
        "\n\033[32mMôi trường SẴN SÀNG.\033[0m" if ok else "\n\033[31mCòn lỗi – sửa theo hướng dẫn rồi chạy lại.\033[0m"
    )
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main()
