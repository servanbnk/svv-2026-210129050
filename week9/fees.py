"""Cancellation fee (Week 9 task). Write this function with TDD: one failing test, then the
simplest code that passes it, then refactor. Replace the body below; keep the name and arguments.

Spec: cancellation_fee(price, hours_before, is_member) -> fee in TL (an int)
  1. price and hours_before must be 0 or more, otherwise ValueError("invalid input").
  2. 72 hours or more before the event: no fee (0).
  3. 24 hours or more, but less than 72: 25% of the price (price * 25 // 100).
  4. Less than 24 hours: 50% of the price (price * 50 // 100).
  5. Members pay half of that fee (fee // 2).
"""


def cancellation_fee(price, hours_before, is_member):
    """Return the cancellation fee in TL according to the Spec."""
    if price < 0 or hours_before < 0:
        raise ValueError("invalid input")
    if hours_before >= 72:
        return 0
    if hours_before >= 24:
        fee = price * 25 // 100
    else:
        fee = price * 50 // 100
    if is_member:
        fee = fee // 2
    return fee
