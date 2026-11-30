"""The columns a melt looks rows up by are indexed (migration m044), and its lookups use them."""

import pytest

from cashu.core.db import POSTGRES, SQLITE
from cashu.mint.ledger import Ledger

INDEXES = {
    "melt_quotes_checking_id_idx",
    "melt_quotes_request_idx",
    "mint_quotes_request_idx",
    "promises_melt_quote_idx",
}

# The melt's lookups by these columns (cashu/mint/crud.py, and the row lock in
# cashu/mint/db/write.py), with values in place of their parameters.
LOOKUPS = [
    "SELECT 1 FROM melt_quotes WHERE checking_id = 'c' OR request = 'r'",
    "SELECT * FROM melt_quotes WHERE checking_id = 'c'",
    "SELECT * FROM melt_quotes WHERE request = 'r'",
    "SELECT * FROM mint_quotes WHERE request = 'r'",
    "SELECT * FROM promises WHERE melt_quote = 'q' AND c_ IS NULL ORDER BY order_index ASC",
    "DELETE FROM promises WHERE melt_quote = 'q' AND c_ IS NULL",
]


@pytest.mark.asyncio
async def test_melt_lookup_indexes_exist(ledger: Ledger):
    db = ledger.db
    if db.type == SQLITE:
        query = "SELECT name FROM sqlite_master WHERE type = 'index'"
    else:
        query = "SELECT indexname AS name FROM pg_indexes"
    async with db.connect() as conn:
        names = {row["name"] for row in await conn.fetchall(query)}
    assert INDEXES <= names


@pytest.mark.asyncio
@pytest.mark.parametrize("lookup", LOOKUPS)
async def test_melt_lookups_use_an_index(ledger: Ledger, lookup: str):
    db = ledger.db
    async with db.connect() as conn:
        if db.type == POSTGRES:
            # The tables are nearly empty, so let only an index's absence force a scan.
            await conn.execute("SET LOCAL enable_seqscan = off")
            rows = await conn.fetchall(f"EXPLAIN {lookup}")
            plan = "\n".join(str(list(row.values())[0]) for row in rows)
            assert "Seq Scan" not in plan, plan
        elif db.type == SQLITE:
            rows = await conn.fetchall(f"EXPLAIN QUERY PLAN {lookup}")
            plan = "\n".join(str(row["detail"]) for row in rows)
            assert "SCAN" not in plan.replace("SCAN CONSTANT ROW", ""), plan
        else:
            pytest.skip(f"no plan check for {db.type}")
