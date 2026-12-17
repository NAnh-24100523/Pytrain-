# pychain – Thực hành Blockchain bằng Python (FIS702017)

12 lab (A1–A12), mỗi lab một thư mục trong `labs/`. Học phần *Công nghệ chuỗi khối ứng dụng trong an ninh mạng* – Trường Đại học Phenikaa.

> Chỉ chạy trên máy cá nhân, chuỗi giả lập trong bộ nhớ hoặc Anvil/testnet. Không tấn công hệ thống thật,
> không dùng tài sản thật, KHÔNG đưa khóa bí mật hay cụm từ khôi phục vào mã, báo cáo, ảnh chụp, Git.

## 1. Cài đặt (một lần) – xem chi tiết `00_CaiDat_MoiTruong_Python.docx`

```text
# Cài uv (quản lý Python + thư viện)
Windows : powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
mac/Linux: curl -LsSf https://astral.sh/uv/install.sh | sh
# Mở terminal MỚI, vào thư mục pychain rồi:
uv sync              # tự tải Python 3.12 (theo .python-version) + đúng phiên bản thư viện trong uv.lock
Windows : powershell -ExecutionPolicy Bypass -File scripts\check_env.ps1
mac/Linux: bash scripts/check_env.sh
```

Không dùng được uv? `python -m venv .venv`, kích hoạt, rồi `pip install --no-deps -r requirements.txt`
(BẮT BUỘC `--no-deps`: tệp đã chứa đủ mọi gói đã ghim; bỏ cờ này pip sẽ kéo gói cần trình biên dịch C).

Không xóa `uv.lock`, `.python-version`, `requirements.txt`; không chạy `uv lock --upgrade` / `pip install -U`.

## 2. Cấu trúc

| Thư mục | Lab | Nội dung | Lệnh chạy |
|---|---|---|---|
| labs/a01_explorer | A1 | web3.py đọc khối/giao dịch, kiểm liên kết | `uv run python -m labs.a01_explorer.explorer` |
| labs/a02_minichain | A2 | Chuỗi khối có kiểu, hypothesis, SHA-256 vs SHA3 | `uv run python -m labs.a02_minichain.minichain` |
| labs/a03_merkle | A3 | Merkle có sắp xếp: thuộc/không thuộc; CID IPFS | `uv run pytest labs/a03_merkle` |
| labs/a04_wallet | A4 | Ví HD BIP-39/44, EIP-191, EIP-712, lặp nonce | `uv run python -m labs.a04_wallet.wallet` |
| labs/a05_asyncnet | A5 | Mạng PoW asyncio: lan truyền, fork, reorg | `uv run python -m labs.a05_asyncnet.network` |
| labs/a06_pbft | A6 | PBFT có chữ ký Ed25519, view change, lỗi Byzantine | `uv run python -m labs.a06_pbft.pbft` |
| labs/a07_onchain | A7 | Đồ thị giao dịch, truy vết, nối ví, IsolationForest | `uv run python -m labs.a07_onchain.analysis` |
| labs/a08_reorg | A8 | Giám sát reorg, cảnh báo 51 %, Monte Carlo numpy | `uv run python -m labs.a08_reorg.montecarlo` |
| labs/a09_vyper | A9 | DocumentRegistry + ERC-20 bằng Vyper, titanoboa | `uv run pytest labs/a09_vyper` |
| labs/a10_reentrancy | A10 | Reentrancy trong vault Vyper, kiểm thử có trạng thái | `uv run pytest labs/a10_reentrancy` |
| labs/a11_fastapi | A11 | Đăng nhập bằng ví, token-gated, Travel Rule (PyNaCl) | `uv run uvicorn labs.a11_fastapi.app:demo_app --factory` |
| labs/a12_evidence | A12 | Kho theo CID, Merkle root vụ việc, neo lên chuỗi | `uv run python -m labs.a12_evidence.evidence --demo` |
| labs/common | – | Hợp đồng dùng chung + tiện ích biên dịch/triển khai (hoàn chỉnh) | – |

Mọi lệnh chạy **từ thư mục `pychain`** (để Python tìm thấy gói `labs`).

## 3. Quy trình làm một lab

1. Tìm các chỗ `TODO(Ax.y)` – mỗi chỗ có `raise NotImplementedError(...)` (Python) hoặc `raise "TODO Ax.y"` (Vyper).
2. `uv run pytest labs/a0X_…` → lúc đầu test **đỏ** với “NotImplementedError: Ax.y” là ĐÚNG.
3. Làm từng TODO đến khi xanh. Có thể chạy một test: `uv run pytest labs/a02_minichain -k tamper`.
4. Trước khi nộp: `uv run ruff format labs/a0X_…` và `uv run ruff check labs/a0X_…` phải sạch
   (các dòng `# noqa: … (dùng khi làm TODO)` có thể xóa khi đã dùng tới import đó).
