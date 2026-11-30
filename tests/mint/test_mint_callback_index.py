"""The invoice callback finds its quote through an index on `checking_id` (migration m045)."""

import pytest

from cashu.core.base import MintQuoteState
from cashu.core.db import POSTGRES, SQLITE, LockOptions
from cashu.core.models import PostMintQuoteRequest
from cashu.core.settings import settings
from cashu.mint.ledger import Ledger


def callback_lookups(ledger: Ledger) -> list:
    """The callback's row lock (Postgres only) and its read (cashu/mint/tasks.py), with a
    value in place of the parameter."""
    db = ledger.db
    lookups = ["SELECT * FROM mint_quotes WHERE checking_id = 'c'"]
    if db.type == POSTGRES:
        lock = LockOptions(table="mint_quotes", select_statement="checking_id = 'c'")
        lookups.append(db._lock_statement(lock).rstrip(";"))
    return lookups


@pytest.mark.asyncio
async def test_mint_quote_checking_id_index_exists(ledger: Ledger):
    db = ledger.db
    if db.type == SQLITE:
        query = "SELECT name FROM sqlite_master WHERE type = 'index'"
    else:
        query = "SELECT indexname AS name FROM pg_indexes"
    async with db.connect() as conn:
        names = {row["name"] for row in await conn.fetchall(query)}
    assert "mint_quotes_checking_id_idx" in names


@pytest.mark.asyncio
async def test_callback_lookups_use_an_index(ledger: Ledger):
    db = ledger.db
    for lookup in callback_lookups(ledger):
        async with db.connect() as conn:
            if db.type == POSTGRES:
                # The table is nearly empty, so let only an index's absence force a scan.
                await conn.execute("SET LOCAL enable_seqscan = off")
                rows = await conn.fetchall(f"EXPLAIN {lookup}")
                plan = "\n".join(str(list(row.values())[0]) for row in rows)
                assert "Seq Scan" not in plan, plan
            elif db.type == SQLITE:
                rows = await conn.fetchall(f"EXPLAIN QUERY PLAN {lookup}")
                plan = "\n".join(str(row["detail"]) for row in rows)
                assert "SCAN" not in plan, plan
            else:
                pytest.skip(f"no plan check for {db.type}")


@pytest.mark.asyncio
async def test_callback_marks_quote_paid(ledger: Ledger, monkeypatch):
    monkeypatch.setattr(settings, "fakewallet_brr", False)
    quote = await ledger.mint_quote(PostMintQuoteRequest(unit="sat", amount=8))
    assert quote.state == MintQuoteState.unpaid

    await ledger.invoice_callback_dispatcher(quote.checking_id)

    stored = await ledger.crud.get_mint_quote(quote_id=quote.quote, db=ledger.db)
    assert stored is not None and stored.state == MintQuoteState.paid
