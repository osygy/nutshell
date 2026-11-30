import pytest
from sqlalchemy.exc import OperationalError

from cashu.core.base import Proof
from cashu.core.crypto.b_dhke import hash_to_curve
from cashu.mint.db import write as db_write
from cashu.mint.ledger import Ledger


def _unissued_proof(ledger: Ledger, amount: int, secret: str) -> Proof:
    """A valid proof without a recorded issuance."""
    C = (
        (hash_to_curve(secret.encode()) * ledger.keyset.private_keys[amount])
        .format()
        .hex()
    )
    return Proof(id=ledger.keyset.id, amount=amount, secret=secret, C=C)


async def _reserve(ledger: Ledger, proofs):
    total = sum(p.amount for p in proofs)
    await ledger.crud.bump_keyset_balance(
        db=ledger.db, keyset=ledger.keyset, amount=total
    )
    balance_before, _ = await ledger.crud.get_balance(ledger.keyset, ledger.db)
    await ledger.db_write._verify_spent_proofs_and_set_pending(
        proofs, keysets=ledger.keysets
    )
    return balance_before.amount


@pytest.mark.asyncio
async def test_release_retries_until_it_gets_a_connection(ledger: Ledger, monkeypatch):
    proofs = [
        _unissued_proof(ledger, 8, "release-retry-proof-1"),
        _unissued_proof(ledger, 8, "release-retry-proof-2"),
    ]
    balance_before = await _reserve(ledger, proofs)

    # The first two tries fail as when the pool or Postgres has no connection to give.
    original = ledger.crud.unset_proofs_pending
    tries = []

    async def flaky(**kwargs):
        tries.append(1)
        if len(tries) <= 2:
            raise OperationalError("DELETE", {}, Exception("too many clients already"))
        return await original(**kwargs)

    async def no_wait(_):
        return None

    monkeypatch.setattr(ledger.crud, "unset_proofs_pending", flaky)
    monkeypatch.setattr(db_write.asyncio, "sleep", no_wait)
    await ledger.db_write._unset_proofs_pending(
        proofs, keysets=ledger.keysets, spent=False
    )

    assert len(tries) == 3
    assert not await ledger.crud.get_proofs_pending(
        Ys=[p.Y for p in proofs], db=ledger.db
    )
    balance, _ = await ledger.crud.get_balance(ledger.keyset, ledger.db)
    assert balance.amount == balance_before


@pytest.mark.asyncio
async def test_release_gives_up_after_the_retry_window(ledger: Ledger, monkeypatch):
    proofs = [_unissued_proof(ledger, 8, "release-give-up-proof")]
    await _reserve(ledger, proofs)

    async def broken(**kwargs):
        raise OperationalError("DELETE", {}, Exception("connection refused"))

    async def no_wait(_):
        return None

    monkeypatch.setattr(ledger.crud, "unset_proofs_pending", broken)
    monkeypatch.setattr(db_write.asyncio, "sleep", no_wait)
    monkeypatch.setattr(db_write, "RELEASE_RETRY_SECONDS", 0)
    with pytest.raises(OperationalError):
        await ledger.db_write._unset_proofs_pending(
            proofs, keysets=ledger.keysets, spent=False
        )
    assert await ledger.crud.get_proofs_pending(Ys=[p.Y for p in proofs], db=ledger.db)


@pytest.mark.asyncio
async def test_release_credits_only_what_it_deletes(ledger: Ledger):
    proofs = [
        _unissued_proof(ledger, 8, "release-twice-proof-1"),
        _unissued_proof(ledger, 16, "release-twice-proof-2"),
    ]
    balance_before = await _reserve(ledger, proofs)
    reserved, _ = await ledger.crud.get_balance(ledger.keyset, ledger.db)
    assert reserved.amount == balance_before - 24

    await ledger.db_write._unset_proofs_pending(
        proofs, keysets=ledger.keysets, spent=False
    )
    balance, _ = await ledger.crud.get_balance(ledger.keyset, ledger.db)
    assert balance.amount == balance_before

    # A second release of the same proofs, as a retry after a lost commit reply would be,
    # deletes nothing and credits nothing.
    await ledger.db_write._unset_proofs_pending(
        proofs, keysets=ledger.keysets, spent=False
    )
    balance, _ = await ledger.crud.get_balance(ledger.keyset, ledger.db)
    assert balance.amount == balance_before
