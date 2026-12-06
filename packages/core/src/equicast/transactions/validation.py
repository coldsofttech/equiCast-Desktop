"""Checks of the values of a transaction."""

from __future__ import annotations

from datetime import date

from equicast.errors import ValidationError

SIDES = ("BUY", "SELL")


def validate(
    trade_date: str, side: str, quantity: float, price: float, fx_rate: float | None
) -> tuple[str, str]:
    """Return the date and side in their stored form.

    Raises:
        ValidationError: If the date is not a past or present ``YYYY-MM-DD``, the side is not buy
            or sell, or the quantity, price or rate is not above zero.
    """
    try:
        day = date.fromisoformat(trade_date)
    except ValueError as exc:
        raise ValidationError("date must be YYYY-MM-DD") from exc
    if day > date.today():
        raise ValidationError("date cannot be in the future")
    side = side.strip().upper()
    if side not in SIDES:
        raise ValidationError("type must be buy or sell")
    if quantity <= 0:
        raise ValidationError("shares must be above zero")
    if price <= 0:
        raise ValidationError("price must be above zero")
    if fx_rate is not None and fx_rate <= 0:
        raise ValidationError("FX rate must be above zero")
    return day.isoformat(), side
