"""A mint reads its quote's invoice amount from the invoice's human-readable part, which gives
what a full `bolt11.decode` gives, without decoding the rest of the invoice."""

import time
from uuid import uuid4

import bolt11
import pytest
import pytest_asyncio
from bolt11.exceptions import Bolt11Exception

from cashu.core.base import MintQuoteState, Unit
from cashu.core.models import PostMintQuoteRequest
from cashu.core.settings import settings
from cashu.mint.ledger import Ledger
from cashu.mint.verification import invoice_amount_msat
from tests.mint.invoice_amount_helpers import issue, make_outputs


def encode(amount_msat, currency: str = "bcrt") -> str:
    invoice = bolt11.Bolt11(
        currency=currency,
        date=int(time.time()),
        amount_msat=bolt11.MilliSatoshi(amount_msat)
        if amount_msat is not None
        else None,
        tags=bolt11.Tags(
            [
                bolt11.Tag(bolt11.TagChar.payment_hash, uuid4().hex * 2),
                bolt11.Tag(bolt11.TagChar.payment_secret, "22" * 32),
                bolt11.Tag(bolt11.TagChar.description, "amount from the prefix"),
            ]
        ),
    )
    return bolt11.encode(invoice, "11" * 32)


AMOUNTS = [None, 0, 1, 999, 1000, 1001, 8000, 20_000_001, 100_000_000_000]


@pytest.mark.parametrize("currency", ["bc", "tb", "bcrt"])
@pytest.mark.parametrize("amount_msat", AMOUNTS)
def test_prefix_amount_matches_full_decode(amount_msat, currency):
    request = encode(amount_msat, currency)
    for r in (request, request.upper()):
        assert invoice_amount_msat(r) == bolt11.decode(r).amount_msat
    if amount_msat:
        assert invoice_amount_msat(request) == amount_msat


def broken_checksum(request: str) -> str:
    last = request[-1]
    return request[:-1] + ("q" if last != "q" else "p")


@pytest.mark.parametrize(
    "request_",
    [
        "",
        "invalid-bolt11",
        "lnbc1",
        "Lnbc10n1" + "q" * 60,
        broken_checksum(encode(1000)),
    ],
)
def test_prefix_amount_rejects_what_full_decode_rejects(request_):
    with pytest.raises(Bolt11Exception) as full:
        bolt11.decode(request_)
    with pytest.raises(Bolt11Exception) as prefix:
        invoice_amount_msat(request_)
    assert type(prefix.value) is type(full.value)


@pytest_asyncio.fixture
async def unpaid_ledger(ledger: Ledger, monkeypatch):
    monkeypatch.setattr(settings, "fakewallet_brr", False)
    return ledger


@pytest.mark.asyncio
@pytest.mark.parametrize("batch", [False, True], ids=["single", "batch"])
async def test_mint_does_not_decode_the_invoice(
    unpaid_ledger: Ledger, monkeypatch, batch
):
    ledger = unpaid_ledger
    quote = await ledger.mint_quote(PostMintQuoteRequest(unit="sat", amount=8))
    quote.state = MintQuoteState.paid
    await ledger.crud.update_mint_quote(quote=quote, db=ledger.db)
    outputs, _ = make_outputs(ledger, 8, Unit.sat)

    def no_decode(*args, **kwargs):
        raise AssertionError("the mint decoded the invoice in full")

    monkeypatch.setattr(bolt11, "decode", no_decode)
    promises = await issue(ledger, [quote], outputs, batch)

    assert sum(p.amount for p in promises) == 8
    assert (await ledger.get_mint_quote(quote.quote)).issued
