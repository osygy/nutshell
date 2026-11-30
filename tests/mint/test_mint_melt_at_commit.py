"""A melt's keyset balance changes are applied at commit on Postgres, as a swap's are: the
transaction that sets a melt pending, and the one that finalizes it, leave the keyset row
unlocked until their commit (cashu/mint/keyset_balance.py)."""

import pytest

from cashu.core.base import Proof
from cashu.core.crypto.b_dhke import hash_to_curve
from cashu.core.db import Connection
from cashu.core.models import PostMeltQuoteRequest, PostMintQuoteRequest
from cashu.mint.ledger import Ledger
from tests.helpers import is_postgres

pytestmark = pytest.mark.skipif(
    not is_postgres, reason="balance changes are applied at commit on Postgres only"
)


def _proof(ledger: Ledger, amount: int, secret: str) -> Proof:
    C = (
        (hash_to_curve(secret.encode()) * ledger.keyset.private_keys[amount])
        .format()
        .hex()
    )
    return Proof(id=ledger.keyset.id, amount=amount, secret=secret, C=C)


async def _keyset_row_is_free(ledger: Ledger) -> None:
    """Update the keyset row from another transaction, failing if it waits for a lock."""
    async with ledger.db.connect() as other:
        await other.execute("SET LOCAL lock_timeout = '500ms'")
        await other.execute(
            f"UPDATE {ledger.db.table_with_schema('keysets')} SET balance = balance"
            " WHERE id = :id",
            {"id": ledger.keyset.id},
        )


@pytest.mark.asyncio
async def test_melt_reservation_leaves_the_keyset_row_unlocked(
    ledger: Ledger, monkeypatch
):
    amount = 8
    proof = _proof(ledger, amount, "melt-at-commit-proof")
    await ledger.crud.bump_keyset_balance(
        db=ledger.db, keyset=ledger.keyset, amount=amount
    )
    mint_quote = await ledger.mint_quote(
        PostMintQuoteRequest(amount=amount, unit="sat")
    )
    melt_quote = await ledger.melt_quote(
        PostMeltQuoteRequest(request=mint_quote.request, unit="sat")
    )

    # Runs inside the transaction that sets the melt pending, after its reservation.
    set_pending = ledger.db_write._set_melt_quote_pending
    checked = []

    async def check_then_set_pending(*args, **kwargs):
        await _keyset_row_is_free(ledger)
        checked.append(True)
        return await set_pending(*args, **kwargs)

    monkeypatch.setattr(
        ledger.db_write, "_set_melt_quote_pending", check_then_set_pending
    )

    await ledger.melt(proofs=[proof], quote=melt_quote.quote)

    assert checked == [True]
    assert (await ledger.get_melt_quote(melt_quote.quote)).paid
    balance, _ = await ledger.crud.get_balance(ledger.keyset, ledger.db)
    assert balance.amount == 0
    assert not await ledger.crud.get_proofs_pending(Ys=[proof.Y], db=ledger.db)
    assert await ledger.crud.get_proofs_used(Ys=[proof.Y], db=ledger.db)


@pytest.mark.asyncio
async def test_melt_input_fees_are_added_at_commit(ledger: Ledger):
    amount = 8
    proof = _proof(ledger, amount, "melt-fees-at-commit-proof")
    await ledger.crud.bump_keyset_balance(
        db=ledger.db, keyset=ledger.keyset, amount=amount
    )
    await ledger.db_write._verify_spent_proofs_and_set_pending(
        [proof], keysets=ledger.keysets
    )
    _, fees_before = await ledger.crud.get_balance(ledger.keyset, ledger.db)

    conn: Connection
    async with ledger.db.connect() as conn:
        await ledger.db_write.finalize_pending_proofs(
            [proof],
            keysets=ledger.keysets,
            keyset_fees={ledger.keyset.id: 1},
            conn=conn,
            emit_events=False,
        )
        await _keyset_row_is_free(ledger)

    balance, fees = await ledger.crud.get_balance(ledger.keyset, ledger.db)
    assert balance.amount == 0
    assert fees.amount == fees_before.amount + 1
    assert await ledger.crud.get_proofs_used(Ys=[proof.Y], db=ledger.db)
