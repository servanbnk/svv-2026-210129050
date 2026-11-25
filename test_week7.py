"""Week 7: white-box tests for week7/campus_orders.py.

All tests assert exact expected values based on the function specifications,
providing 100% branch coverage and robust testing for all six functions.
"""
import pytest
from week7.campus_orders import (
    can_enter,
    group_total,
    loyalty_points,
    refund_amount,
    seat_fee,
    waitlist_position,
)


# ===========================================================================
# 1. seat_fee tests (assigned function for ID ending in 0)
# ===========================================================================

def test_seat_fee_p1_zone_a_standard():
    """seat_fee P1: Zone A with non-student pays full price 120."""
    assert seat_fee("A", False) == 120


def test_seat_fee_p2_zone_b_student():
    """seat_fee P2: Zone B with student receives half price discount (40.0)."""
    assert seat_fee("B", True) == 40.0


def test_seat_fee_p3_zone_c_standard():
    """seat_fee P3: Zone C with non-student pays standard 50."""
    assert seat_fee("C", False) == 50


def test_seat_fee_p4_unknown_zone_raises():
    """seat_fee P4: Unknown zone 'D' raises ValueError."""
    with pytest.raises(ValueError, match="unknown zone"):
        seat_fee("D", False)


def test_seat_fee_p5_zone_a_student_no_discount():
    """seat_fee P5: Zone A with student has no student price, pays full 120."""
    assert seat_fee("A", True) == 120


def test_seat_fee_zone_b_non_student():
    """seat_fee: Zone B non-student pays full standard price 80."""
    assert seat_fee("B", False) == 80


def test_seat_fee_zone_c_student():
    """seat_fee: Zone C student pays half price (25.0)."""
    assert seat_fee("C", True) == 25.0


def test_seat_fee_empty_zone_raises():
    """seat_fee: Empty string zone raises ValueError."""
    with pytest.raises(ValueError, match="unknown zone"):
        seat_fee("", True)


# ===========================================================================
# 2. can_enter tests (assigned function for ID ending in 0)
# ===========================================================================

def test_can_enter_p1_unconfirmed_status():
    """can_enter P1: Ticket with unconfirmed status cannot enter."""
    assert can_enter("PENDING", True, 10) is False


def test_can_enter_p2_missing_id():
    """can_enter P2: Confirmed ticket but without ID card cannot enter."""
    assert can_enter("CONFIRMED", False, 10) is False


def test_can_enter_p3_on_time_with_id():
    """can_enter P4: Confirmed ticket with ID and on-time (<=30 min) can enter."""
    assert can_enter("CONFIRMED", True, 20) is True


def test_can_enter_p4_minutes_late_exceeded():
    """can_enter P3: Confirmed ticket with ID but minutes_late > 30 cannot enter."""
    assert can_enter("CONFIRMED", True, 35) is False


def test_can_enter_boundary_exactly_30_minutes_late():
    """can_enter: Exactly 30 minutes late is allowed to enter (boundary 30)."""
    assert can_enter("CONFIRMED", True, 30) is True


def test_can_enter_boundary_31_minutes_late_rejected():
    """can_enter: More than 30 minutes late (31 min) cannot enter."""
    assert can_enter("CONFIRMED", True, 31) is False


def test_can_enter_zero_minutes_late():
    """can_enter: Zero minutes late (on time) with ID can enter."""
    assert can_enter("CONFIRMED", True, 0) is True


def test_can_enter_negative_minutes_late_early():
    """can_enter: Arriving early (-5 min) with ID can enter."""
    assert can_enter("CONFIRMED", True, -5) is True


def test_can_enter_cancelled_ticket():
    """can_enter: CANCELLED ticket status cannot enter."""
    assert can_enter("CANCELLED", True, 0) is False


# ===========================================================================
# 3. refund_amount tests
# ===========================================================================

def test_refund_amount_used_ticket():
    """refund_amount: Ticket with status USED gets zero refund."""
    assert refund_amount(100, 10, "USED") == 0


def test_refund_amount_cancelled_ticket_raises():
    """refund_amount: Ticket with status CANCELLED raises ValueError."""
    with pytest.raises(ValueError, match="ticket already cancelled"):
        refund_amount(100, 10, "CANCELLED")


def test_refund_amount_boundary_7_days_before_full():
    """refund_amount: Boundary 7 days before gives full refund."""
    assert refund_amount(100, 7, "ACTIVE") == 100


def test_refund_amount_more_than_7_days_before_full():
    """refund_amount: 14 days before gives full refund."""
    assert refund_amount(150, 14, "CONFIRMED") == 150


def test_refund_amount_boundary_6_days_before_half():
    """refund_amount: Boundary 6 days before gives half refund."""
    assert refund_amount(100, 6, "ACTIVE") == 50.0


def test_refund_amount_boundary_2_days_before_half():
    """refund_amount: Boundary 2 days before gives half refund."""
    assert refund_amount(80, 2, "ACTIVE") == 40.0


def test_refund_amount_boundary_1_day_before_no_refund():
    """refund_amount: Less than 2 days before (1 day) gives 0 refund."""
    assert refund_amount(100, 1, "ACTIVE") == 0


def test_refund_amount_zero_days_before_no_refund():
    """refund_amount: Event day (0 days before) gives 0 refund."""
    assert refund_amount(100, 0, "ACTIVE") == 0


def test_refund_amount_negative_days_before_no_refund():
    """refund_amount: After event (-1 days before) gives 0 refund."""
    assert refund_amount(100, -1, "ACTIVE") == 0


# ===========================================================================
# 4. group_total tests
# ===========================================================================

def test_group_total_empty_prices_returns_zero():
    """group_total: An empty order list costs 0."""
    assert group_total([], "CAMPUS10") == 0


def test_group_total_negative_price_raises_error():
    """group_total: A negative price anywhere in order raises ValueError."""
    with pytest.raises(ValueError, match="negative price"):
        group_total([50, -10, 80], "CAMPUS10")


def test_group_total_coupon_applied_at_boundary_200():
    """group_total: Coupon CAMPUS10 applied when total is exactly 200 (gives 190)."""
    assert group_total([100, 100], "CAMPUS10") == 190


def test_group_total_coupon_applied_above_200():
    """group_total: Coupon CAMPUS10 applied when total is 250 (gives 240)."""
    assert group_total([150, 100], "CAMPUS10") == 240


def test_group_total_coupon_not_applied_below_200():
    """group_total: Coupon CAMPUS10 not applied when total is 199 (below 200)."""
    assert group_total([100, 99], "CAMPUS10") == 199


def test_group_total_different_coupon_not_applied():
    """group_total: Unknown coupon code changes nothing even when total >= 200."""
    assert group_total([120, 100], "OTHER10") == 220


def test_group_total_no_coupon_standard_sum():
    """group_total: None coupon code preserves original total sum."""
    assert group_total([50, 70], None) == 120


def test_group_total_zero_price_items_allowed():
    """group_total: Zero price item does not raise error and is summed."""
    assert group_total([0, 50], None) == 50


# ===========================================================================
# 5. waitlist_position tests
# ===========================================================================

def test_waitlist_position_first_student():
    """waitlist_position: The first student in queue is at position 1."""
    assert waitlist_position(["s1", "s2", "s3"], "s1") == 1


def test_waitlist_position_middle_student():
    """waitlist_position: A middle student in queue returns their exact index."""
    assert waitlist_position(["s1", "s2", "s3"], "s2") == 2


def test_waitlist_position_last_student():
    """waitlist_position: The last student in queue returns correct position."""
    assert waitlist_position(["s1", "s2", "s3"], "s3") == 3


def test_waitlist_position_not_in_queue_returns_negative_one():
    """waitlist_position: A student not in queue returns -1."""
    assert waitlist_position(["s1", "s2"], "s99") == -1


def test_waitlist_position_empty_queue_returns_negative_one():
    """waitlist_position: Searching in an empty queue returns -1."""
    assert waitlist_position([], "s1") == -1


# ===========================================================================
# 6. loyalty_points tests
# ===========================================================================

def test_loyalty_points_zero_amount_earns_zero():
    """loyalty_points: Amount of 0 earns 0 points."""
    assert loyalty_points(0, False, 10) == 0


def test_loyalty_points_negative_amount_earns_zero():
    """loyalty_points: Negative amount earns 0 points."""
    assert loyalty_points(-50, True, 10) == 0


def test_loyalty_points_regular_non_member_no_bonus():
    """loyalty_points: 95 TL non-member with 3 events earns 9 points."""
    assert loyalty_points(95, False, 3) == 9


def test_loyalty_points_member_earns_double():
    """loyalty_points: 100 TL member earns double base points (20)."""
    assert loyalty_points(100, True, 2) == 20


def test_loyalty_points_bonus_at_boundary_5_events():
    """loyalty_points: Attending exactly 5 events adds 50 points bonus."""
    # 100 TL non-member -> 10 base + 50 bonus = 60
    assert loyalty_points(100, False, 5) == 60


def test_loyalty_points_no_bonus_at_boundary_4_events():
    """loyalty_points: Attending 4 events (< 5) and < 500 TL gets no bonus."""
    assert loyalty_points(100, False, 4) == 10


def test_loyalty_points_bonus_at_boundary_500_tl():
    """loyalty_points: Amount of exactly 500 TL adds 50 points bonus."""
    # 500 TL non-member -> 50 base + 50 bonus = 100
    assert loyalty_points(500, False, 0) == 100


def test_loyalty_points_no_bonus_at_boundary_499_tl():
    """loyalty_points: Amount of 499 TL and 0 events gets no bonus (49 pts)."""
    assert loyalty_points(499, False, 0) == 49


def test_loyalty_points_member_with_both_bonus_conditions():
    """loyalty_points: Member with both amount >= 500 and events >= 5 gets single bonus."""
    # 600 TL member -> (60 * 2) + 50 bonus = 170
    assert loyalty_points(600, True, 7) == 170
