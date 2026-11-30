import hashlib
import hmac
import os

import pytest

from cashu.core.crypto.b_dhke import (
    DLEQ_NONCE_DST,
    SECP256K1_N,
    alice_verify_dleq,
    hash_e,
    hash_to_curve,
    step1_alice,
    step2_bob,
    step2_bob_dleq,
)
from cashu.core.crypto.secp import PrivateKey, PublicKey


def _reference_step2_bob(B_: PublicKey, a: PrivateKey):
    """step2_bob and step2_bob_dleq as released in 0.22.1, kept to compare against."""
    C_ = B_ * a  # type: ignore
    A = a.public_key
    base = (
        DLEQ_NONCE_DST
        + A.format(compressed=False)
        + B_.format(compressed=False)
        + C_.format(compressed=False)
    )
    for ctr in range(256):
        h = hmac.new(a.secret, base + bytes([ctr]), hashlib.sha256).digest()
        r = int.from_bytes(h, "big")
        if 0 < r < SECP256K1_N:
            p = PrivateKey(r.to_bytes(32, "big"))
            break
    R1 = p.public_key
    R2 = B_ * p  # type: ignore
    e = hash_e(R1, R2, A, C_)
    s = p.add(bytes.fromhex(a.multiply(e).to_hex()))
    return C_, PrivateKey(e), PrivateKey(bytes.fromhex(s.to_hex()))


def _random_output() -> PublicKey:
    B_, _ = step1_alice(os.urandom(16).hex())
    return B_


def test_step2_bob_matches_the_released_code():
    for _ in range(50):
        a = PrivateKey()
        for _ in range(4):
            B_ = _random_output()
            C_, e, s = step2_bob(B_, a)
            C_ref, e_ref, s_ref = _reference_step2_bob(B_, a)
            assert C_.format() == C_ref.format()
            assert e.to_hex() == e_ref.to_hex()
            assert s.to_hex() == s_ref.to_hex()
            assert alice_verify_dleq(B_, C_, e, s, a.public_key)  # type: ignore


def test_step2_bob_dleq_without_c_matches_with_it():
    a = PrivateKey()
    B_ = _random_output()
    C_ = B_ * a  # type: ignore
    e1, s1 = step2_bob_dleq(B_, a)
    e2, s2 = step2_bob_dleq(B_, a, C_=C_)
    assert (e1.to_hex(), s1.to_hex()) == (e2.to_hex(), s2.to_hex())


def test_e_and_s_still_give_their_public_keys():
    a = PrivateKey()
    B_ = _random_output()
    _, e, s = step2_bob(B_, a)
    for key in (e, s):
        assert isinstance(key, PrivateKey)
        full = PrivateKey(key.secret)
        assert key.public_key.format() == full.public_key.format()
        assert key.public_key_xonly.format() == full.public_key_xonly.format()


def test_p_bytes_out_of_range_is_refused_as_before():
    a = PrivateKey()
    B_ = hash_to_curve(b"test_message")
    with pytest.raises(ValueError):
        step2_bob_dleq(B_, a, SECP256K1_N.to_bytes(32, "big"))
