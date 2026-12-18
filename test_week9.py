"""Week 9 tests: Test Doubles for TicketShop and TDD unit tests for cancellation_fee."""
from datetime import datetime, timedelta
from unittest.mock import create_autospec

import pytest

from week9.fees import cancellation_fee
from week9.ticket_shop import (
    PaymentDeclined,
    RealMailer,
    RealPaymentGateway,
    TicketShop,
)

NOW = datetime(2026, 12, 20, 10, 0)


class FakeRepo:
    """Fake: keeps orders in a dict instead of a database."""

    def __init__(self):
        self.orders = {}

    def add(self, order):
        order_id = f"O{len(self.orders) + 1}"
        self.orders[order_id] = order
        return order_id

    def get(self, order_id):
        return self.orders.get(order_id)

    def remove(self, order_id):
        del self.orders[order_id]


def make(now=NOW, receipt="R-1"):
    """Build a TicketShop with mock gateway and mailer, fake repo and stub clock."""
    gateway = create_autospec(RealPaymentGateway, instance=True)
    mailer = create_autospec(RealMailer, instance=True)
    gateway.charge.return_value = receipt
    repo = FakeRepo()
    return TicketShop(gateway, mailer, repo, clock=lambda: now), gateway, mailer, repo


def event(price=60, seats_left=10, hours_from_now=100, name="Concert", event_id="E1"):
    """Return a sample event dictionary starting hours_from_now after NOW."""
    return {
        "id": event_id,
        "name": name,
        "price": price,
        "seats_left": seats_left,
        "starts_at": NOW + timedelta(hours=hours_from_now),
    }


# ===========================================================================
# Part 1: TDD unit tests for cancellation_fee(price, hours_before, is_member)
# ===========================================================================


@pytest.mark.parametrize(
    "price, hours_before, is_member",
    [
        (-1, 10, False),
        (-100, 72, True),
        (100, -1, False),
        (0, -1, True),
        (-5, -5, False),
    ],
)
def test_cancellation_fee_invalid_inputs_raise(price, hours_before, is_member):
    """Spec fee 1: negative price or negative hours_before raises ValueError('invalid input')."""
    with pytest.raises(ValueError, match=r"^invalid input$"):
        cancellation_fee(price, hours_before, is_member)


@pytest.mark.parametrize(
    "price, hours_before, is_member",
    [
        (0, 72, False),
        (100, 72, False),
        (400, 72, False),
        (400, 72, True),
        (400, 73, False),
        (99, 120, False),
        (99, 120, True),
    ],
)
def test_cancellation_fee_72_hours_or_more_is_zero(price, hours_before, is_member):
    """Spec fee 2: 72 hours or more before the event incurs no fee (0 TL)."""
    result = cancellation_fee(price, hours_before, is_member)
    assert type(result) is int
    assert result == 0


@pytest.mark.parametrize(
    "price, hours_before, is_member, expected",
    [
        # Non-member: 25% of price (price * 25 // 100) on both boundaries 24 and 71
        (0, 24, False, 0),
        (100, 71, False, 25),
        (100, 24, False, 25),
        (400, 71, False, 100),
        (400, 25, False, 100),
        (400, 24, False, 100),
        (99, 48, False, 24),
        (103, 24, False, 25),
        # Member: half of the 25% fee (fee // 2), including odd intermediate fees
        (0, 30, True, 0),
        (100, 71, True, 12),   # 25 // 2 = 12
        (100, 24, True, 12),   # 25 // 2 = 12
        (400, 48, True, 50),   # 100 // 2 = 50
        (99, 30, True, 12),    # 24 // 2 = 12
        (108, 30, True, 13),   # 27 // 2 = 13
    ],
)
def test_cancellation_fee_between_24_and_71_hours(price, hours_before, is_member, expected):
    """Spec fee 3 and 5: 24 to 71 hours before costs 25% (price * 25 // 100), halved for members."""
    result = cancellation_fee(price, hours_before, is_member)
    assert type(result) is int
    assert result == expected


@pytest.mark.parametrize(
    "price, hours_before, is_member, expected",
    [
        # Non-member: 50% of price (price * 50 // 100) on boundaries 0 and 23
        (0, 0, False, 0),
        (0, 23, False, 0),
        (100, 23, False, 50),
        (100, 0, False, 50),
        (400, 23, False, 200),
        (400, 0, False, 200),
        (99, 23, False, 49),
        (99, 0, False, 49),
        (1, 10, False, 0),
        (2, 10, False, 1),
        # Member: half of the 50% fee (fee // 2), including odd intermediate fees
        (0, 0, True, 0),
        (100, 23, True, 25),   # 50 // 2 = 25
        (100, 0, True, 25),    # 50 // 2 = 25
        (400, 12, True, 100),  # 200 // 2 = 100
        (99, 23, True, 24),    # 49 // 2 = 24
        (99, 0, True, 24),     # 49 // 2 = 24
        (6, 5, True, 1),       # 3 // 2 = 1
    ],
)
def test_cancellation_fee_under_24_hours(price, hours_before, is_member, expected):
    """Spec fee 4 and 5: less than 24 hours before costs 50% (price * 50 // 100), halved for members."""
    result = cancellation_fee(price, hours_before, is_member)
    assert type(result) is int
    assert result == expected


# ===========================================================================
# Part 2: TicketShop.buy tests with mocks, fake repo and stub clock
# ===========================================================================


def test_buy_charges_saves_and_emails():
    """Spec buy 3, 4 and 5: charge seats * price, save full order in repo, send confirmation e-mail."""
    shop, gateway, mailer, repo = make(receipt="RCPT-42")
    ev = event(price=60, seats_left=10, name="Concert")

    order_id = shop.buy("S1", "s1@uni.edu", "4111", ev, 2)

    assert order_id == "O1"
    gateway.charge.assert_called_once_with("4111", 120)
    assert list(repo.orders.keys()) == ["O1"]
    assert repo.orders["O1"] == {
        "student_id": "S1",
        "email": "s1@uni.edu",
        "event": ev,
        "seats": 2,
        "amount": 120,
        "receipt": "RCPT-42",
        "is_member": False,
    }
    mailer.send.assert_called_once_with(
        "s1@uni.edu", "Order O1: 2 ticket(s) for Concert, 120 TL"
    )


def test_buy_stores_member_flag_and_increments_order_ids():
    """Spec buy 5: buying multiple orders saves each order under its new id and preserves is_member."""
    shop, gateway, mailer, repo = make()
    ev = event(price=50, seats_left=10, name=" Gala ")

    first_id = shop.buy("S1", "s1@uni.edu", "4111", ev, 1, is_member=True)
    second_id = shop.buy("S2", "s2@uni.edu", "5222", ev, 1, is_member=False)

    assert first_id == "O1"
    assert second_id == "O2"
    assert repo.orders["O1"]["is_member"] is True
    assert repo.orders["O2"]["is_member"] is False
    assert gateway.charge.call_count == 2
    assert mailer.send.call_count == 2


def test_buy_open_at_21_59_just_before_closing():
    """Spec buy 1 boundary: at 21:59 (hour 21) the shop is still open and processes the purchase."""
    open_time = datetime(2026, 12, 20, 21, 59, 59)
    shop, gateway, mailer, repo = make(now=open_time)
    ev = event(price=40, seats_left=5, name="Cinema")

    order_id = shop.buy("S1", "s1@uni.edu", "4111", ev, 1)

    assert order_id == "O1"
    gateway.charge.assert_called_once_with("4111", 40)
    assert "O1" in repo.orders
    mailer.send.assert_called_once_with(
        "s1@uni.edu", "Order O1: 1 ticket(s) for Cinema, 40 TL"
    )


@pytest.mark.parametrize(
    "closed_time",
    [
        datetime(2026, 12, 20, 22, 0, 0),
        datetime(2026, 12, 20, 22, 30, 0),
        datetime(2026, 12, 20, 23, 59, 0),
    ],
)
def test_buy_closed_from_22_00_raises_and_has_no_side_effects(closed_time):
    """Spec buy 1: from 22:00 onwards the shop raises ValueError('shop is closed') without charging."""
    shop, gateway, mailer, repo = make(now=closed_time)
    ev = event(price=60, seats_left=10)

    with pytest.raises(ValueError, match=r"^shop is closed$"):
        shop.buy("S1", "s1@uni.edu", "4111", ev, 2)

    gateway.charge.assert_not_called()
    assert repo.orders == {}
    mailer.send.assert_not_called()


@pytest.mark.parametrize(
    "seats, seats_left",
    [
        (-1, 10),  # negative seats
        (0, 10),   # boundary below 1
        (7, 10),   # boundary above 6
        (8, 10),   # well above 6
        (4, 3),    # valid 1-6 range, but 1 more than seats_left
        (6, 5),    # valid max 6, but 1 more than seats_left
        (2, 0),    # sold-out event
    ],
)
def test_buy_invalid_seats_raises_and_has_no_side_effects(seats, seats_left):
    """Spec buy 2: seats outside 1-6 or above seats_left raises ValueError('invalid seats')."""
    shop, gateway, mailer, repo = make()
    ev = event(price=50, seats_left=seats_left)

    with pytest.raises(ValueError, match=r"^invalid seats$"):
        shop.buy("S1", "s1@uni.edu", "4111", ev, seats)

    gateway.charge.assert_not_called()
    assert repo.orders == {}
    mailer.send.assert_not_called()


@pytest.mark.parametrize(
    "seats, seats_left, price, expected_amount",
    [
        (1, 1, 75, 75),     # min seats = 1 and exact seats_left = 1 (no discount)
        (3, 3, 100, 300),   # boundary 3 seats and exact seats_left = 3 (no discount)
        (4, 4, 100, 360),   # boundary 4 seats and exact seats_left = 4 (10% discount: 360)
        (4, 10, 33, 118),   # non-whole discount: 4 * 33 = 132 -> 132 * 90 // 100 = 118
        (5, 10, 100, 450),  # 5 seats (10% discount: 450)
        (6, 6, 100, 540),   # max seats = 6 and exact seats_left = 6 (10% discount: 540)
    ],
)
def test_buy_seat_boundaries_and_group_discount(seats, seats_left, price, expected_amount):
    """Spec buy 2 and 3: valid seat edges (1, 3, 4, 6, exact seats_left) and 10% floor discount at 4+ seats."""
    shop, gateway, mailer, repo = make()
    ev = event(price=price, seats_left=seats_left, name="Theatre")

    order_id = shop.buy("S9", "s9@uni.edu", "4999", ev, seats)

    assert order_id == "O1"
    gateway.charge.assert_called_once_with("4999", expected_amount)
    assert type(repo.orders["O1"]["amount"]) is int
    assert repo.orders["O1"]["amount"] == expected_amount
    mailer.send.assert_called_once_with(
        "s9@uni.edu",
        f"Order O1: {seats} ticket(s) for Theatre, {expected_amount} TL",
    )


def test_buy_payment_declined_propagates_without_saving_or_emailing():
    """Spec buy 4: when gateway.charge raises PaymentDeclined, nothing is saved and no e-mail is sent."""
    shop, gateway, mailer, repo = make()
    gateway.charge.side_effect = PaymentDeclined("refused")

    with pytest.raises(PaymentDeclined, match="refused"):
        shop.buy("S1", "s1@uni.edu", "4111", event(price=60), 2)

    gateway.charge.assert_called_once_with("4111", 120)
    assert repo.orders == {}
    mailer.send.assert_not_called()


# ===========================================================================
# Part 3: TicketShop.cancel tests
# ===========================================================================


def test_cancel_unknown_order_raises_without_side_effects():
    """Spec cancel 1: cancelling an unknown order id raises ValueError('no such order')."""
    shop, gateway, mailer, repo = make()
    shop.buy("S1", "s1@uni.edu", "4111", event(price=100), 1)
    mailer.reset_mock()

    with pytest.raises(ValueError, match=r"^no such order$"):
        shop.cancel("O999")

    assert "O1" in repo.orders
    gateway.refund.assert_not_called()
    mailer.send.assert_not_called()


@pytest.mark.parametrize(
    "elapsed",
    [
        timedelta(hours=2, seconds=1),   # 1 second after start
        timedelta(hours=2, minutes=1),   # 1 minute after start (-60 s // 3600 == -1)
        timedelta(hours=5),              # 3 hours after start (-3 h)
    ],
)
def test_cancel_after_event_started_raises_without_refund_or_removal(elapsed):
    """Spec cancel 2: negative whole hours_before means the event started and raises ValueError."""
    shop, gateway, mailer, repo = make()
    shop.buy("S1", "s1@uni.edu", "4111", event(price=100, hours_from_now=2), 1)
    mailer.reset_mock()
    shop.clock = lambda: NOW + elapsed

    with pytest.raises(ValueError, match=r"^event already started$"):
        shop.cancel("O1")

    assert "O1" in repo.orders
    gateway.refund.assert_not_called()
    mailer.send.assert_not_called()


def test_cancel_at_exact_start_time_is_allowed_with_50_percent_fee():
    """Spec cancel 2, 3, 4 and 5: 0 hours before start is allowed, refunds 50%, removes order and emails."""
    shop, gateway, mailer, repo = make(receipt="R-77")
    shop.buy("S1", "s1@uni.edu", "4111", event(price=100, hours_from_now=3), 2)
    mailer.reset_mock()
    shop.clock = lambda: NOW + timedelta(hours=3)  # 0 seconds remaining -> 0 hours_before

    refund = shop.cancel("O1")

    assert refund == 100  # amount=200, fee=100, refund=100
    gateway.refund.assert_called_once_with("R-77", 100)
    assert repo.get("O1") is None
    assert repo.orders == {}
    mailer.send.assert_called_once_with(
        "s1@uni.edu", "Order O1 cancelled, refund 100 TL"
    )


def test_cancel_exactly_72_hours_before_gives_full_refund():
    """Spec cancel 2 and 3: exactly 72 hours before start charges 0 fee and refunds full amount."""
    shop, gateway, mailer, repo = make(receipt="R-72")
    shop.buy("S1", "s1@uni.edu", "4111", event(price=200, hours_from_now=72), 1)
    mailer.reset_mock()

    refund = shop.cancel("O1")

    assert refund == 200
    gateway.refund.assert_called_once_with("R-72", 200)
    assert repo.get("O1") is None
    mailer.send.assert_called_once_with(
        "s1@uni.edu", "Order O1 cancelled, refund 200 TL"
    )


def test_cancel_71_hours_59_minutes_counts_as_71_whole_hours():
    """Spec cancel 2 and 3: 71h 59m before start is 71 whole hours, incurring the 25% fee."""
    shop, gateway, mailer, repo = make(receipt="R-71")
    shop.buy("S1", "s1@uni.edu", "4111", event(price=200, hours_from_now=72), 1)
    mailer.reset_mock()
    shop.clock = lambda: NOW + timedelta(minutes=1)  # 71h 59m remaining -> 71 whole hours

    refund = shop.cancel("O1")

    assert refund == 150  # amount=200, 25% fee=50, refund=150
    gateway.refund.assert_called_once_with("R-71", 150)
    assert repo.get("O1") is None
    mailer.send.assert_called_once_with(
        "s1@uni.edu", "Order O1 cancelled, refund 150 TL"
    )


@pytest.mark.parametrize(
    "elapsed, expected_refund",
    [
        (timedelta(minutes=0), 150),  # exactly 24h remaining -> 25% fee (50) -> refund 150
        (timedelta(minutes=1), 100),  # 23h 59m remaining -> 23 whole hours -> 50% fee (100) -> refund 100
    ],
)
def test_cancel_24_hour_boundary_whole_hours(elapsed, expected_refund):
    """Spec cancel 2 and 3: 24h gives 25% fee while 23h 59m truncates to 23 whole hours (50% fee)."""
    shop, gateway, mailer, repo = make(receipt="R-24")
    shop.buy("S1", "s1@uni.edu", "4111", event(price=200, hours_from_now=24), 1)
    mailer.reset_mock()
    shop.clock = lambda: NOW + elapsed

    refund = shop.cancel("O1")

    assert refund == expected_refund
    gateway.refund.assert_called_once_with("R-24", expected_refund)
    assert repo.get("O1") is None
    mailer.send.assert_called_once_with(
        "s1@uni.edu", f"Order O1 cancelled, refund {expected_refund} TL"
    )


def test_cancel_member_vs_non_member_applies_member_discount_on_fee():
    """Spec cancel 3: cancel passes order['is_member'] to cancellation_fee so members pay half fee."""
    shop, gateway, mailer, repo = make(receipt="R-MEM")
    shop.buy("S1", "m@uni.edu", "4111", event(price=200, hours_from_now=30), 1, is_member=True)
    mailer.reset_mock()

    refund = shop.cancel("O1")

    # 30 hours before: regular fee = 50, member fee = 25 -> refund = 175
    assert refund == 175
    gateway.refund.assert_called_once_with("R-MEM", 175)
    assert repo.get("O1") is None
    mailer.send.assert_called_once_with(
        "m@uni.edu", "Order O1 cancelled, refund 175 TL"
    )


def test_cancel_zero_refund_does_not_call_gateway_refund():
    """Spec cancel 4 and 5: when refund is 0 TL, gateway.refund is not called, order is removed and email sent."""
    shop, gateway, mailer, repo = make()
    shop.buy("S1", "free@uni.edu", "4111", event(price=0, hours_from_now=10, name="Free Seminar"), 1)
    mailer.reset_mock()

    refund = shop.cancel("O1")

    assert refund == 0
    gateway.refund.assert_not_called()
    assert repo.get("O1") is None
    mailer.send.assert_called_once_with(
        "free@uni.edu", "Order O1 cancelled, refund 0 TL"
    )


def test_cancel_one_tl_refund_calls_gateway_refund_once():
    """Spec cancel 4 boundary: a refund of exactly 1 TL (> 0) calls gateway.refund once with 1 TL."""
    shop, gateway, mailer, repo = make(receipt="R-ONE")
    # price=2, seats=1 -> amount=2; at 10 hours before (non-member), fee = 2 * 50 // 100 = 1 -> refund = 1
    shop.buy("S1", "one@uni.edu", "4111", event(price=2, hours_from_now=10), 1)
    mailer.reset_mock()

    refund = shop.cancel("O1")

    assert refund == 1
    gateway.refund.assert_called_once_with("R-ONE", 1)
    assert repo.get("O1") is None
    mailer.send.assert_called_once_with(
        "one@uni.edu", "Order O1 cancelled, refund 1 TL"
    )
