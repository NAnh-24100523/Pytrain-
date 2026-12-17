"""Tiện ích dùng chung (ĐÃ HOÀN CHỈNH): biên dịch Vyper và triển khai bằng web3.py.

Không dùng khóa bí mật: với chuỗi giả lập (eth-tester) hoặc Anvil, các tài khoản thử nghiệm được
mở khóa sẵn nên chỉ cần `eth_sendTransaction` từ `w3.eth.accounts[i]`.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

import vyper
from web3 import EthereumTesterProvider, Web3
from web3.contract import Contract

CONTRACTS = Path(__file__).parent / "contracts"


@cache
def compile_vyper(path: str | Path) -> tuple[list, str]:
    """Trả về (abi, bytecode hex). Kết quả được cache để test chạy nhanh."""
    src = Path(path).read_text(encoding="utf-8")
    out = vyper.compile_code(src, output_formats=["abi", "bytecode"])
    return out["abi"], out["bytecode"]


def local_chain() -> Web3:
    return Web3(EthereumTesterProvider())


def deploy(w3: Web3, path: str | Path, *args, sender: str | None = None) -> Contract:
    abi, bytecode = compile_vyper(str(path))
    sender = sender or w3.eth.accounts[0]
    tx = w3.eth.contract(abi=abi, bytecode=bytecode).constructor(*args).transact({"from": sender})
    rc = w3.eth.wait_for_transaction_receipt(tx)
    return w3.eth.contract(address=rc["contractAddress"], abi=abi)
