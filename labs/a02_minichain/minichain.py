"""Lab A2: mini blockchain, canonical JSON, PoW and hash avalanche.

Run from the repository root:
    uv run pytest labs/a02_minichain
    uv run python -m labs.a02_minichain.minichain

Educational in-memory model only; not production blockchain software.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Literal, TypeAlias

HashAlg = Literal["sha256", "sha3_256"]
Anchor: TypeAlias = tuple[int, str]
GENESIS_PREV = "0" * 64
MAX_DIFFICULTY = 4


def _check_alg(alg: str) -> None:
    if alg not in ("sha256", "sha3_256"):
        raise ValueError(f"Thuật toán không hỗ trợ: {alg}")


def _check_difficulty(difficulty: int) -> None:
    if isinstance(difficulty, bool) or not isinstance(difficulty, int):
        raise TypeError("difficulty phải là số nguyên")
    if not 0 <= difficulty <= MAX_DIFFICULTY:
        raise ValueError(f"difficulty phải nằm trong khoảng 0..{MAX_DIFFICULTY}")


def _check_hash(value: str, name: str = "hash") -> None:
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError(f"{name} phải có đúng 64 ký tự hex")
    try:
        bytes.fromhex(value)
    except ValueError as exc:
        raise ValueError(f"{name} không phải chuỗi hex hợp lệ") from exc


def canonical(obj: Any) -> bytes:
    """A2.1: deterministic JSON serialization encoded as UTF-8."""
    try:
        text = json.dumps(
            obj,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Không thể tuần tự hóa canonical: {exc}") from exc
    return text.encode("utf-8")


def _digest_bytes(data: bytes, alg: HashAlg = "sha256") -> bytes:
    _check_alg(alg)
    if not isinstance(data, bytes):
        raise TypeError("data phải có kiểu bytes")
    if alg == "sha256":
        return hashlib.sha256(data).digest()
    return hashlib.sha3_256(data).digest()


def digest(data: bytes, alg: HashAlg = "sha256") -> str:
    """Return a hash as lowercase hexadecimal."""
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
    """Hash all consensus-relevant block fields except the hash itself."""
    _check_difficulty(difficulty)
    _check_alg(alg)
    _check_hash(prev_hash, "prev_hash")
    if isinstance(index, bool) or not isinstance(index, int) or index < 0:
        raise ValueError("index phải là số nguyên không âm")
    if isinstance(nonce, bool) or not isinstance(nonce, int) or nonce < 0:
        raise ValueError("nonce phải là số nguyên không âm")
    if not isinstance(timestamp, (int, float)) or not math.isfinite(timestamp):
        raise ValueError("timestamp phải là số hữu hạn")
    if not isinstance(data, tuple) or not all(isinstance(x, str) for x in data):
        raise TypeError("data phải là tuple[str, ...]")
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
    """Immutable block; edits must create a replacement block."""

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
            self.index,
            self.data,
            self.prev_hash,
            self.difficulty,
            self.timestamp,
            self.nonce,
            self.alg,
        )


def mine(
    index: int,
    data: Iterable[str],
    prev_hash: str,
    difficulty: int,
    timestamp: float | None = None,
    alg: HashAlg = "sha256",
) -> Block:
    """A2.2: mine until the digest has N leading hexadecimal zeroes."""
    _check_difficulty(difficulty)
    _check_alg(alg)
    _check_hash(prev_hash, "prev_hash")
    if isinstance(index, bool) or not isinstance(index, int) or index < 0:
        raise ValueError("index phải là số nguyên không âm")
    if isinstance(data, (str, bytes)):
        raise TypeError("data phải là iterable các chuỗi giao dịch")
    transactions = tuple(data)
    if not all(isinstance(x, str) for x in transactions):
        raise TypeError("mọi giao dịch phải là str")
    ts = time.time() if timestamp is None else float(timestamp)
    if not math.isfinite(ts):
        raise ValueError("timestamp phải là số hữu hạn")

    target = "0" * difficulty
    nonce = 0
    while True:
        block_hash = compute_hash(
            index,
            transactions,
            prev_hash,
            difficulty,
            ts,
            nonce,
            alg,
        )
        if block_hash.startswith(target):
            return Block(
                index,
                ts,
                transactions,
                prev_hash,
                difficulty,
                nonce,
                alg,
                block_hash,
            )
        nonce += 1


@dataclass
class Chain:
    difficulty: int = 3
    alg: HashAlg = "sha256"
    blocks: list[Block] = field(default_factory=list)

    def __post_init__(self) -> None:
        _check_difficulty(self.difficulty)
        _check_alg(self.alg)
        self.blocks = list(self.blocks)
        if not self.blocks:
            self.blocks.append(
                mine(
                    0,
                    ("genesis",),
                    GENESIS_PREV,
                    self.difficulty,
                    1700000000.0,
                    self.alg,
                )
            )

    @property
    def tip(self) -> Block:
        if not self.blocks:
            raise ValueError("Chuỗi không có khối")
        return self.blocks[-1]

    def add(self, data: Iterable[str], timestamp: float | None = None) -> Block:
        previous = self.tip
        block = mine(
            previous.index + 1,
            data,
            previous.hash,
            self.difficulty,
            timestamp,
            self.alg,
        )
        self.blocks.append(block)
        return block

    def trusted_anchor(self) -> Anchor:
        """Return (block count, tip hash) for storage outside this chain."""
        return len(self.blocks), self.tip.hash

    def matches_anchor(self, anchor: Anchor) -> bool:
        """Check against an independently stored trusted anchor."""
        if (
            not isinstance(anchor, tuple)
            or len(anchor) != 2
            or isinstance(anchor[0], bool)
            or not isinstance(anchor[0], int)
            or not isinstance(anchor[1], str)
        ):
            return False
        return bool(self.blocks) and len(self.blocks) == anchor[0] and self.tip.hash == anchor[1]

    def validate(self) -> list[str]:
        """A2.3: return errors in the handout's order.

        Internal consistency alone cannot detect a truncated or fully re-mined
        history. Use matches_anchor() with a separately trusted tip for that.
        """
        errors: list[str] = []
        if not self.blocks:
            return ["chuỗi không có khối genesis"]

        for position, block in enumerate(self.blocks):
            if not isinstance(block, Block):
                errors.append(f"khối {position}: kiểu dữ liệu không hợp lệ")
                continue
            try:
                if block.hash != block.compute_hash():
                    errors.append(f"khối {position}: hash không khớp nội dung")
            except (TypeError, ValueError, OverflowError):
                errors.append(f"khối {position}: dữ liệu đầu vào không hợp lệ")

            try:
                _check_difficulty(block.difficulty)
                if not block.hash.startswith("0" * block.difficulty):
                    errors.append(f"khối {position}: không đủ độ khó PoW ({block.difficulty})")
            except (TypeError, ValueError):
                errors.append(f"khối {position}: difficulty không hợp lệ")

            if block.index != position:
                errors.append(f"khối {position}: chỉ số sai (index={block.index})")
            expected_prev = GENESIS_PREV if position == 0 else self.blocks[position - 1].hash
            if block.prev_hash != expected_prev:
                errors.append(f"khối {position}: prev_hash không khớp")
        return errors


def avalanche(data: bytes, bit: int, alg: HashAlg = "sha256") -> int:
    """A2.4: flip one input bit and count changed output bits."""
    if not isinstance(data, bytes):
        raise TypeError("data phải có kiểu bytes")
    if not data:
        raise ValueError("data không được rỗng")
    if isinstance(bit, bool) or not isinstance(bit, int):
        raise TypeError("bit phải là số nguyên")
    if not 0 <= bit < len(data) * 8:
        raise ValueError(f"bit phải nằm trong khoảng 0..{len(data) * 8 - 1}")
    before = _digest_bytes(data, alg)
    changed = bytearray(data)
    changed[bit // 8] ^= 1 << (bit % 8)
    after = _digest_bytes(bytes(changed), alg)
    return sum((a ^ b).bit_count() for a, b in zip(before, after, strict=True))


def main() -> None:
    for alg in ("sha256", "sha3_256"):
        started = time.perf_counter()
        chain = Chain(difficulty=4, alg=alg)
        for number in range(3):
            chain.add([f"A gửi B {number + 1}"])
        elapsed = time.perf_counter() - started
        nonces = [block.nonce for block in chain.blocks[1:]]
        print(f"[{alg}] 3 khối độ khó 4 trong {elapsed:.2f}s; nonce = {nonces}; lỗi = {chain.validate()}")

    chain = Chain(difficulty=3)
    chain.add(["A gửi B 1"], 1700000001.0)
    chain.add(["B gửi C 2"], 1700000002.0)
    chain.blocks[1] = dataclasses.replace(chain.blocks[1], data=("A gửi B 999",))
    print(f"Sau khi sửa khối 1: {chain.validate()}")

    message = b"phenikaa-blockchain-"
    for alg in ("sha256", "sha3_256"):
        samples = [avalanche(message, bit, alg) for bit in range(len(message) * 8)]
        mean = sum(samples) / len(samples)
        variance = sum((x - mean) ** 2 for x in samples) / len(samples)
        print(f"Tuyết lở {alg}: trung bình {mean:.1f}/256 bit; độ lệch chuẩn {math.sqrt(variance):.1f}")


if __name__ == "__main__":
    main()
