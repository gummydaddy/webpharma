from decimal import ROUND_HALF_UP, Decimal


def calculate_tax(
    *,
    amount: Decimal | str | float,
    gst_rate: Decimal | str | float,
    intra_state: bool = True,
    tax_inclusive: bool = False,
) -> dict:
    """Server-side GST calculation helper (illustrative; verify statutory rounding with CA)."""
    amt = Decimal(str(amount))
    rate = Decimal(str(gst_rate))
    quant = Decimal("0.01")

    if tax_inclusive:
        divisor = Decimal("1") + (rate / Decimal("100"))
        taxable_value = (amt / divisor).quantize(quant, rounding=ROUND_HALF_UP)
        total_tax = (amt - taxable_value).quantize(quant, rounding=ROUND_HALF_UP)
        total = amt.quantize(quant, rounding=ROUND_HALF_UP)
    else:
        taxable_value = amt.quantize(quant, rounding=ROUND_HALF_UP)
        total_tax = (taxable_value * rate / Decimal("100")).quantize(quant, rounding=ROUND_HALF_UP)
        total = (taxable_value + total_tax).quantize(quant, rounding=ROUND_HALF_UP)

    if intra_state:
        cgst = (total_tax / Decimal("2")).quantize(quant, rounding=ROUND_HALF_UP)
        sgst = (total_tax - cgst).quantize(quant, rounding=ROUND_HALF_UP)
        igst = Decimal("0.00")
    else:
        cgst = Decimal("0.00")
        sgst = Decimal("0.00")
        igst = total_tax

    return {
        "taxable_value": str(taxable_value),
        "gst_rate": str(rate),
        "cgst": str(cgst),
        "sgst": str(sgst),
        "igst": str(igst),
        "total_tax": str(total_tax),
        "total": str(total),
    }
