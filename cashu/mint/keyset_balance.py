"""Keyset balance changes applied at commit (Postgres).

Every swap changes its keyset's balance twice: the checked debit when its proofs are reserved,
and the credit when its outputs are signed. Each takes the keyset row's lock, and keeps it to
the end of the transaction. Updated directly, the row stays locked until the mint has read the
UPDATE's result and sent COMMIT, which under load includes the wait for the mint's event loop.
All swaps of a keyset queue on that one row. So do its melts: a melt's checked debit comes in the
transaction that sets its quote pending, and its input fees in the one that finalizes it.

So on Postgres these changes are written to keyset_balance_changes, and a deferred constraint
trigger applies each to keysets inside COMMIT: the row is locked only while the commit runs. The
debit's check is the same `balance >= amount` under the row lock, at commit; a debit that fails
it fails the commit (and the transaction rolls back), with the same message. The table only ever
holds a transaction's own rows until its commit, so it's unlogged.
"""

from ..core.db import KEYSET_BALANCE_INSUFFICIENT, POSTGRES, Database


async def create_keyset_balance_changes(db: Database) -> None:
    """Creates keyset_balance_changes and the trigger that applies it at commit (Postgres only;
    other databases keep updating keysets directly)."""
    if db.type != POSTGRES:
        return
    changes = db.table_with_schema("keyset_balance_changes")
    keysets = db.table_with_schema("keysets")
    apply = db.table_with_schema("apply_keyset_balance_change")
    async with db.connect() as conn:
        await conn.execute(
            f"""
            CREATE UNLOGGED TABLE IF NOT EXISTS {changes} (
                id BIGSERIAL PRIMARY KEY,
                keyset_id TEXT NOT NULL,
                balance_change BIGINT NOT NULL,
                fees_change BIGINT NOT NULL DEFAULT 0,
                checked BOOLEAN NOT NULL DEFAULT FALSE
            )
            """
        )
        # A checked change is a debit: it applies only if the balance stays at 0 or above,
        # as `UPDATE ... WHERE balance >= :amount` did.
        await conn.execute(
            f"""
            CREATE OR REPLACE FUNCTION {apply}() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                UPDATE {keysets}
                SET balance = balance + NEW.balance_change,
                    fees_paid = fees_paid + NEW.fees_change
                WHERE id = NEW.keyset_id
                  AND (NOT NEW.checked OR balance + NEW.balance_change >= 0);
                IF NEW.checked AND NOT FOUND THEN
                    RAISE EXCEPTION '{KEYSET_BALANCE_INSUFFICIENT}';
                END IF;
                DELETE FROM {changes} WHERE id = NEW.id;
                RETURN NULL;
            END
            $$
            """
        )
        await conn.execute(
            f"""
            CREATE CONSTRAINT TRIGGER keyset_balance_change_at_commit
            AFTER INSERT ON {changes}
            DEFERRABLE INITIALLY DEFERRED
            FOR EACH ROW EXECUTE FUNCTION {apply}()
            """
        )
