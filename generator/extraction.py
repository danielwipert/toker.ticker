"""Seeded synthetic-document extraction tasks."""

from __future__ import annotations

from generator.models import TaskInstance, make_task
from generator.randomness import rng_for

SUPPLIERS = ("Northstar Components", "Juniper Works", "Marble Peak Supply", "Cobalt River Labs")
CURRENCIES = ("USD", "CAD", "EUR", "GBP")


def generate_extraction_task(seed: int) -> TaskInstance:
    rng = rng_for(seed, "extraction")
    supplier = rng.choice(SUPPLIERS)
    currency = rng.choice(CURRENCIES)
    order_id = f"PO-{rng.randint(10000, 99999)}"
    invoice_id = f"INV-{rng.randint(1000, 9999)}"
    total_cents = rng.randint(12_500, 925_000)
    year = 2027
    month = rng.randint(1, 12)
    day = rng.randint(1, 28)
    due_date = f"{year:04d}-{month:02d}-{day:02d}"
    contact_extension = rng.randint(100, 999)

    lines = [
        "PROCUREMENT RECORD — SYNTHETIC TRAINING DOCUMENT",
        f"Invoice reference: {invoice_id}",
        f"Supplier legal name: {supplier}",
        f"Purchase order: {order_id}",
        f"Settlement currency: {currency}",
        f"Amount due (minor units): {total_cents}",
        f"Payment due date: {due_date}",
        f"Accounts-payable extension: {contact_extension}",
        "Status note: approval pending; do not infer a different due date.",
    ]
    middle = lines[1:8]
    rng.shuffle(middle)
    document = "\n".join([lines[0], *middle, lines[8]])

    expected = {
        "order_id": order_id,
        "supplier": supplier,
        "currency": currency,
        "total_cents": total_cents,
        "due_date": due_date,
    }
    prompt = f"""Extract the requested fields from the synthetic document below.
Return exactly one JSON object with these keys in any order: `order_id`, `supplier`,
`currency`, `total_cents`, and `due_date`. Preserve strings exactly and return
`total_cents` as an integer. Do not add commentary.

--- DOCUMENT ---
{document}
--- END DOCUMENT ---

The task is self-contained: do not use tools, files, or network access."""

    return make_task(
        category="extraction",
        template_id="purchase-order-v0",
        seed=seed,
        prompt=prompt,
        ground_truth={"expected": expected},
        metadata={"document_lines": len(document.splitlines())},
    )
