import pytest

from cashu.core.base import Proof
from cashu.core.crypto.b_dhke import hash_to_curve
from cashu.mint.ledger import Ledger


def _proof(ledger: Ledger, amount: int, secret: str) -> Proof:
    C = (
        (hash_to_curve(secret.encode()) * ledger.keyset.private_keys[amount])
        .format()
        .hex()
    )
    return Proof(id=ledger.keyset.id, amount=amount, secret=secret, C=C)


@pytest.mark.asyncio
async def test_unset_proofs_pending_deletes_only_the_given_proofs(ledger: Ledger):
    proofs = [
        _proof(ledger, 8, "pending-delete-1"),
        _proof(ledger, 16, "pending-delete-2"),
        _proof(ledger, 32, "pending-delete-3"),
    ]
    await ledger.crud.set_proofs_pending(db=ledger.db, proofs=proofs)

    deleted = await ledger.crud.unset_proofs_pending(db=ledger.db, proofs=proofs[:2])
    assert sorted(deleted) == sorted([(ledger.keyset.id, 8), (ledger.keyset.id, 16)])

    left = await ledger.crud.get_proofs_pending(
        Ys=[p.Y for p in proofs], db=ledger.db
    )
    assert [p.secret for p in left] == ["pending-delete-3"]

    # Deleting them again deletes nothing.
    assert await ledger.crud.unset_proofs_pending(db=ledger.db, proofs=proofs[:2]) == []
    await ledger.crud.unset_proofs_pending(db=ledger.db, proofs=proofs[2:])


@pytest.mark.asyncio
async def test_unset_proof_pending_deletes_one_proof(ledger: Ledger):
    proofs = [
        _proof(ledger, 8, "pending-delete-single-1"),
        _proof(ledger, 8, "pending-delete-single-2"),
    ]
    await ledger.crud.set_proofs_pending(db=ledger.db, proofs=proofs)
    await ledger.crud.unset_proof_pending(proof=proofs[0], db=ledger.db)
    left = await ledger.crud.get_proofs_pending(
        Ys=[p.Y for p in proofs], db=ledger.db
    )
    assert [p.secret for p in left] == ["pending-delete-single-2"]
    await ledger.crud.unset_proofs_pending(db=ledger.db, proofs=proofs[1:])
