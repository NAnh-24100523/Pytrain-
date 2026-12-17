from dataclasses import replace

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from labs.a02_minichain.minichain import (
    MAX_DIFFICULTY,
    Chain,
    avalanche,
    canonical,
    digest,
    mine,
)

texts = st.lists(st.text(max_size=30), min_size=1, max_size=4).map(tuple)


def test_known_vectors():
    assert digest(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert digest(b"abc", "sha3_256") == "3a985da74fe225b2045c172d6bd390bd855f086e3e9d525b46bfe24511431532"


def test_canonical_is_order_independent_and_preserves_vietnamese():
    assert canonical({"b": 1, "a": "Việt"}) == canonical({"a": "Việt", "b": 1})
    assert canonical({"a": "Việt"}) == '{"a":"Việt"}'.encode()


def test_mine_meets_difficulty():
    block = mine(1, ("x",), "0" * 64, 3, 1.0)
    assert block.hash.startswith("000")
    assert block.hash == block.compute_hash()


def test_validate_ok_and_detects_tamper():
    chain = Chain(difficulty=2)
    chain.add(["tx1"], 1.0)
    chain.add(["tx2"], 2.0)
    assert chain.validate() == []
    chain.blocks[1] = replace(chain.blocks[1], data=("tx1-sửa",))
    assert any("khối 1" in error for error in chain.validate())


def test_remined_block_breaks_link():
    chain = Chain(difficulty=2)
    chain.add(["a"], 1.0)
    chain.add(["b"], 2.0)
    old = chain.blocks[1]
    chain.blocks[1] = mine(1, ("giả",), old.prev_hash, 2, old.timestamp)
    assert chain.validate() == ["khối 2: prev_hash không khớp"]


@settings(max_examples=60, deadline=None)
@given(data=texts, timestamp=st.floats(0, 2e9, allow_nan=False, allow_infinity=False))
def test_hash_is_deterministic(data, timestamp):
    assert mine(1, data, "0" * 64, 1, timestamp) == mine(1, data, "0" * 64, 1, timestamp)


@settings(max_examples=60, deadline=None)
@given(first=texts, second=texts)
def test_different_data_changes_computed_hash(first, second):
    if first != second:
        block = mine(1, first, "0" * 64, 1, 0.0)
        assert block.compute_hash() != replace(block, data=second).compute_hash()


@settings(max_examples=40, deadline=None)
@given(data=st.binary(min_size=1, max_size=64), seed=st.integers(0, 10_000))
def test_avalanche_roughly_half(data, seed):
    bit = seed % (len(data) * 8)
    for algorithm in ("sha256", "sha3_256"):
        assert 80 <= avalanche(data, bit, algorithm) <= 176


@settings(max_examples=25, deadline=None)
@given(n=st.integers(1, 4), victim=st.integers(0, 3), new=st.text(min_size=1, max_size=10))
def test_any_tamper_is_detected(n, victim, new):
    chain = Chain(difficulty=1)
    for index in range(n):
        chain.add([f"tx{index}"], float(index))
    position = victim % len(chain.blocks)
    if chain.blocks[position].data != (new,):
        chain.blocks[position] = replace(chain.blocks[position], data=(new,))
        assert chain.validate() != []


def test_invalid_difficulty_is_rejected():
    with pytest.raises(ValueError):
        Chain(difficulty=-1)
    with pytest.raises(ValueError):
        mine(1, ("x",), "0" * 64, MAX_DIFFICULTY + 1)


def test_invalid_avalanche_bit_is_rejected():
    with pytest.raises(ValueError):
        avalanche(b"x", 8)
    with pytest.raises(ValueError):
        avalanche(b"x", -1)


def test_validate_reports_wrong_index():
    chain = Chain(difficulty=1)
    chain.add(["tx"], 1.0)
    chain.blocks[1] = replace(chain.blocks[1], index=7)
    assert any("chỉ số sai" in error for error in chain.validate())


def test_anchor_detects_truncation_and_remined_history():
    chain = Chain(difficulty=2)
    for index in range(4):
        chain.add([f"A gửi B {index + 1}"], 1700000000.0 + index)
    anchor = chain.trusted_anchor()

    truncated = Chain(difficulty=2, blocks=chain.blocks[:-1])
    assert truncated.validate() == []
    assert not truncated.matches_anchor(anchor)

    forged_blocks = [chain.blocks[0]]
    for block in chain.blocks[1:]:
        data = ("A gửi B 1000",) if block.index == 2 else block.data
        forged_blocks.append(
            mine(
                block.index,
                data,
                forged_blocks[-1].hash,
                block.difficulty,
                block.timestamp,
                block.alg,
            )
        )
    forged = Chain(difficulty=2, blocks=forged_blocks)
    assert forged.validate() == []
    assert not forged.matches_anchor(anchor)


@settings(max_examples=25, deadline=None)
@given(
    count=st.integers(min_value=2, max_value=5),
    victim=st.integers(min_value=1, max_value=4),
    replacement=st.text(min_size=1, max_size=12),
)
def test_security_remining_changes_trusted_tip(count, victim, replacement):
    """B4.3: re-mining a changed historical block changes the anchored tip."""
    chain = Chain(difficulty=1)
    for index in range(count):
        chain.add([f"original-{index}"], 1700000100.0 + index)
    anchor = chain.trusted_anchor()

    position = 1 + (victim % (len(chain.blocks) - 1))
    if chain.blocks[position].data == (replacement,):
        replacement += "!"

    forged_blocks = list(chain.blocks[:position])
    previous_hash = forged_blocks[-1].hash
    for old_block in chain.blocks[position:]:
        data = (replacement,) if old_block.index == position else old_block.data
        new_block = mine(
            old_block.index,
            data,
            previous_hash,
            old_block.difficulty,
            old_block.timestamp,
            old_block.alg,
        )
        forged_blocks.append(new_block)
        previous_hash = new_block.hash

    forged = Chain(difficulty=1, blocks=forged_blocks)
    assert forged.validate() == []
    assert not forged.matches_anchor(anchor)
