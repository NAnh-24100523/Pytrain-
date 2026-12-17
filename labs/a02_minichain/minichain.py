"""Lab A2 – Chuỗi khối mini có kiểu (dataclass + type hints) và kiểm thử thuộc tính (hypothesis).

Chạy:  uv run python -m labs.a02_minichain.minichain
Tham khảo: Kok (2024) Ch.1 (ký dữ liệu, từ linked list tới blockchain);
Mangrulkar & Chavan (2024) Lab 2.7 (SHA-3, bài toán số 0 đầu); Porter & Zingaro (2024) Ch.6 (kiểm thử).
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Literal

HashAlg = Literal["sha256", "sha3_256"]

GENESIS_PREV = "0" * 64


def canonical(obj: Any) -> bytes:
    """A2.1: Tuần tự hóa chuẩn tắc sang UTF-8 bytes."""
    return json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def _digest_bytes(data: bytes, alg: HashAlg = "sha256") -> bytes:
    if alg == "sha256":
        return hashlib.sha256(data).digest()
    if alg == "sha3_256":
        return hashlib.sha3_256(data).digest()
    raise ValueError(f"Thuật toán không hỗ trợ: {alg}")


def digest(data: bytes, alg: HashAlg = "sha256") -> str:
    """Trả về mã băm dạng chuỗi hex."""
    return _digest_bytes(data, alg).hex()


def compute_hash(
    index: int,
    data: tuple[str, ...],
    prev_hash: str,
    difficulty: int,
    timestamp: float,
    nonce: int,
    alg: HashAlg = "sha256",
) -> str:
    payload = {
        "index": index,
        "timestamp": timestamp,
        "data": list(data),
        "prev_hash": prev_hash,
        "difficulty": difficulty,
        "nonce": nonce,
        "alg": alg,
    }
    return _digest_bytes(canonical(payload), alg).hex()


@dataclass(frozen=True)
class Block:
    index: int
    timestamp: float
    data: tuple[str, ...]
    prev_hash: str
    difficulty: int
    nonce: int = 0
    alg: HashAlg = "sha256"
    hash: str = ""

    def compute_hash(self) -> str:
        return compute_hash(
            index=self.index,
            data=self.data,
            prev_hash=self.prev_hash,
            difficulty=self.difficulty,
            timestamp=self.timestamp,
            nonce=self.nonce,
            alg=self.alg,
        )


def mine(
    index: int,
    data: Iterable[str],
    prev_hash: str,
    difficulty: int,
    timestamp: float | None = None,
    alg: HashAlg = "sha256",
) -> Block:
    """A2.2: Đào khối với độ khó `difficulty` chữ số hex 0 đầu."""
    ts = time.time() if timestamp is None else float(timestamp)
    data_tuple = tuple(data)
    target = "0" * difficulty
    nonce = 0

    while True:
        h = compute_hash(
            index=index,
            data=data_tuple,
            prev_hash=prev_hash,
            difficulty=difficulty,
            timestamp=ts,
            nonce=nonce,
            alg=alg,
        )
        if h.startswith(target):
            return Block(
                index=index,
                timestamp=ts,
                data=data_tuple,
                prev_hash=prev_hash,
                difficulty=difficulty,
                nonce=nonce,
                alg=alg,
                hash=h,
            )
        nonce += 1


@dataclass
class Chain:
    difficulty: int = 3
    alg: HashAlg = "sha256"
    blocks: list[Block] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.blocks:
            genesis = mine(
                index=0,
                data=("genesis",),
                prev_hash=GENESIS_PREV,
                difficulty=self.difficulty,
                timestamp=1700000000.0,
                alg=self.alg,
            )
            self.blocks.append(genesis)

    @property
    def tip(self) -> Block:
        return self.blocks[-1]

    def add(self, data: Iterable[str], timestamp: float | None = None) -> Block:
        prev = self.tip
        block = mine(
            index=prev.index + 1,
            data=tuple(data),
            prev_hash=prev.hash,
            difficulty=self.difficulty,
            timestamp=timestamp,
            alg=self.alg,
        )
        self.blocks.append(block)
        return block

    def validate(self) -> list[str]:
        """A2.3: Kiểm tra toàn bộ chuỗi và trả về danh sách lỗi."""
        errors: list[str] = []
        for i, b in enumerate(self.blocks):
            if b.hash != b.compute_hash():
                errors.append(f"khối {i}: hash không khớp nội dung")

            if not b.hash.startswith("0" * b.difficulty):
                errors.append(f"khối {i}: không đủ độ khó PoW ({b.difficulty})")

            if b.index != i:
                errors.append(f"khối {i}: chỉ số sai (index={b.index})")

            expected_prev = GENESIS_PREV if i == 0 else self.blocks[i - 1].hash
            if b.prev_hash != expected_prev:
                errors.append(f"khối {i}: prev_hash không khớp")

        return errors


def avalanche(data: bytes, bit: int, alg: HashAlg = "sha256") -> int:
    """A2.4: Lật đúng 1 bit tại vị trí `bit` và trả về số bit đầu ra đổi."""
    base = _digest_bytes(data, alg)
    mutated = bytearray(data)
    mutated[bit // 8] ^= 1 << (bit % 8)
    other = _digest_bytes(bytes(mutated), alg)
    return sum((x ^ y).bit_count() for x, y in zip(base, other, strict=True))


def main() -> None:
    for alg in ("sha256", "sha3_256"):
        t0 = time.perf_counter()
        c = Chain(difficulty=4, alg=alg)
        for i in range(3):
            c.add([f"A gửi B {i + 1}"])
        dt = time.perf_counter() - t0
        nonces = [b.nonce for b in c.blocks[1:]]
        print(f"[{alg}] 3 khối độ khó 4 trong {dt:.2f}s; nonce = {nonces}; lỗi = {c.validate()}")

    # Mô phỏng sửa khối 1
    c = Chain(difficulty=4, alg="sha256")
    c.add(["A gửi B 1"])
    c.add(["B gửi C 2"])
    c.blocks[1] = dataclasses.replace(c.blocks[1], data=("A gửi B 999",))
    print(f"Sau khi sửa khối 1: {c.validate()}")

    # Tuyết lở
    msg = b"phenikaa-blockchain-"
    avg = sum(avalanche(msg, i, "sha256") for i in range(len(msg) * 8)) / (len(msg) * 8)
    print(f"Tuyết lở SHA-256: trung bình {avg:.1f}/256 bit đổi (lý thuyết 128)")
