from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st

from labs.a02_minichain.minichain import Chain, avalanche, canonical, digest, mine

texts = st.lists(st.text(max_size=30), min_size=1, max_size=4).map(tuple)


def test_known_vectors():
    assert digest(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert digest(b"abc", "sha3_256") == "3a985da74fe225b2045c172d6bd390bd855f086e3e9d525b46bfe24511431532"


def test_canonical_is_order_independent():
    assert canonical({"b": 1, "a": "Việt"}) == canonical({"a": "Việt", "b": 1}) == '{"a":"Việt","b":1}'.encode()


def test_mine_meets_difficulty():
    b = mine(1, ("x",), "0" * 64, 3, 1.0)
    assert b.hash.startswith("000") and b.hash == b.compute_hash()


def test_validate_ok_and_detects_tamper():
    c = Chain(difficulty=2)
    c.add(["tx1"], 1.0)
    c.add(["tx2"], 2.0)
    assert c.validate() == []
    c.blocks[1] = replace(c.blocks[1], data=("tx1-sửa",))
    errs = c.validate()
    assert any("khối 1" in e for e in errs)


def test_remined_block_breaks_link():
    c = Chain(difficulty=2)
    c.add(["a"], 1.0)
    c.add(["b"], 2.0)
    old = c.blocks[1]
    c.blocks[1] = mine(1, ("giả",), old.prev_hash, 2, old.timestamp)
    assert c.validate() == ["khối 2: prev_hash không khớp"]


@settings(max_examples=60, deadline=None)
@given(data=texts, ts=st.floats(0, 2e9, allow_nan=False))
def test_hash_is_deterministic(data, ts):
    assert mine(1, data, "0" * 64, 1, ts) == mine(1, data, "0" * 64, 1, ts)


@settings(max_examples=60, deadline=None)
@given(a=texts, b=texts)
def test_different_data_different_hash(a, b):
    if a != b:
        assert (
            mine(1, a, "0" * 64, 1, 0.0).compute_hash() != replace(mine(1, a, "0" * 64, 1, 0.0), data=b).compute_hash()
        )


@settings(max_examples=40, deadline=None)
@given(data=st.binary(min_size=1, max_size=64), seed=st.integers(0, 10_000))
def test_avalanche_roughly_half(data, seed):
    bit = seed % (len(data) * 8)
    for alg in ("sha256", "sha3_256"):
        assert 80 <= avalanche(data, bit, alg) <= 176  # 128 ± 6σ (σ = 8)


@settings(max_examples=25, deadline=None)
@given(n=st.integers(1, 4), victim=st.integers(0, 3), new=st.text(min_size=1, max_size=10))
def test_any_tamper_is_detected(n, victim, new):
    c = Chain(difficulty=1)
    for i in range(n):
        c.add([f"tx{i}"], float(i))
    v = victim % len(c.blocks)
    if c.blocks[v].data != (new,):
        c.blocks[v] = replace(c.blocks[v], data=(new,))
        assert c.validate() != []
