"""CampusPass: order rules (Week 7 task, white-box testing).

Every function below has a Spec in its docstring. Your tests take their
expected values from the Spec, and coverage tells you which lines and
branches your tests have run. Do not change this file.
"""


def seat_fee(zone, is_student):
    """Spec: price of one seat.

    Zone "A" costs 120, zone "B" costs 80 and zone "C" costs 50.
    Students pay half price in zones B and C; zone A has no student price.
    Any other zone raises ValueError.
    """
    if zone == "A":
        fee = 120
    elif zone == "B":
        fee = 80
    elif zone == "C":
        fee = 50
    else:
        raise ValueError("unknown zone")
    if is_student and zone != "A":
        fee = fee / 2
    return fee


def refund_amount(price, days_before, status):
    """Spec: money returned when a ticket is cancelled.

    A ticket with status "USED" gets no refund (0).
    A ticket with status "CANCELLED" cannot be cancelled again: ValueError.
    Otherwise: 7 or more days before the event, the full price comes back;
    2 to 6 days before, half of the price; less than 2 days before, nothing.
    """
    if status == "USED":
        return 0
    if status == "CANCELLED":
        raise ValueError("ticket already cancelled")
    if days_before >= 7:
        return price
    if days_before >= 2:
        return price / 2
    return 0


def group_total(prices, coupon):
    """Spec: total price of a group order.

    An empty order costs 0. A negative price anywhere in the order raises
    ValueError. The coupon "CAMPUS10" takes 10 off the total, but only when
    the total is at least 200. Any other coupon changes nothing.
    """
    if not prices:
        return 0
    total = 0
    for price in prices:
        if price < 0:
            raise ValueError("negative price")
        total += price
    if coupon == "CAMPUS10" and total >= 200:
        total -= 10
    return total


def can_enter(ticket_status, has_id, minutes_late):
    """Spec: may this person enter the hall?

    Only a "CONFIRMED" ticket lets a person in, and only with an ID card.
    Doors close 30 minutes after the start: up to 30 minutes late is still
    allowed, more than 30 minutes late is not.
    """
    if ticket_status != "CONFIRMED":
        return False
    if not has_id:
        return False
    if minutes_late > 30:
        return False
    return True


def waitlist_position(queue, student_id):
    """Spec: place of a student in the waiting list.

    The first student in the queue is at position 1. A student who is not
    in the queue gets -1.
    """
    position = 1
    for sid in queue:
        if sid == student_id:
            return position
        position += 1
    return -1


def loyalty_points(amount, is_member, event_count):
    """Spec: loyalty points earned by one purchase.

    An amount of 0 or less earns 0 points. Otherwise every full 10 TL earns
    1 point, and members earn double. A bonus of 50 points is added when the
    buyer has attended 5 or more events, or when the amount is 500 or more.
    """
    if amount <= 0:
        return 0
    points = int(amount // 10)
    if is_member:
        points *= 2
    if event_count >= 5 or amount >= 500:
        points += 50
    return points
