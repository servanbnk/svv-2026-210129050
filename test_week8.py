"""Week 8 tests for week8/campus_services.py.

Tests all five functions against their Specs at every boundary, rule,
error message, MC/DC decision row (shuttle_fare), and data-flow du-pair (library_fine).
"""
import pytest

from week8.campus_services import (
    club_points,
    gym_fee,
    library_fine,
    printing_cost,
    shuttle_fare,
)


# ===========================================================================
# 1. shuttle_fare(distance_km, is_night, has_pass)
#    MC/DC assigned function for student ID 210129050 (last digit 0)
# ===========================================================================


@pytest.mark.parametrize("distance", [-10, -1, 51, 100])
def test_shuttle_fare_invalid_distance(distance):
    """Spec: distance_km must be 0-50, otherwise ValueError('distance must be 0-50')."""
    with pytest.raises(ValueError, match=r"^distance must be 0-50$"):
        shuttle_fare(distance, False, False)


@pytest.mark.parametrize(
    "distance, is_night, has_pass, expected",
    [
        # Valid distance boundaries (0 and 50) and threshold boundary (10 vs 11)
        (0, False, False, 15),
        (10, False, False, 15),
        (11, False, False, 25),
        (50, False, False, 25),
        # Daytime with pass (no night surcharge either way)
        (0, False, True, 15),
        (10, False, True, 15),
        (11, False, True, 25),
        (50, False, True, 25),
        # Night without pass (+5 TL surcharge for both short and long rides)
        (0, True, False, 20),
        (10, True, False, 20),
        (11, True, False, 30),
        (50, True, False, 30),
        # Night with pass (exempt up to 10 km, +5 TL surcharge above 10 km)
        (0, True, True, 15),
        (10, True, True, 15),
        (11, True, True, 30),
        (50, True, True, 30),
    ],
)
def test_shuttle_fare_boundaries_and_rules(distance, is_night, has_pass, expected):
    """Spec: up to 10 km is 15 TL, >10 km is 25 TL; night adds 5 TL except pass holder <=10 km."""
    assert shuttle_fare(distance, is_night, has_pass) == expected


def test_mcdc_shuttle_fare_m1():
    """MC/DC M1: C1=T (night), C2=F (no pass), C3=T (<=10 km) -> Decision=T, fare=20."""
    assert shuttle_fare(5, True, False) == 20


def test_mcdc_shuttle_fare_m2():
    """MC/DC M2: C1=F (day), C2=F (no pass), C3=T (<=10 km) -> Decision=F, fare=15."""
    assert shuttle_fare(5, False, False) == 15


def test_mcdc_shuttle_fare_m3():
    """MC/DC M3: C1=T (night), C2=T (pass), C3=T (<=10 km) -> Decision=F, fare=15."""
    assert shuttle_fare(5, True, True) == 15


def test_mcdc_shuttle_fare_m4():
    """MC/DC M4: C1=T (night), C2=T (pass), C3=F (>10 km) -> Decision=T, fare=30."""
    assert shuttle_fare(20, True, True) == 30


# ===========================================================================
# 2. library_fine(days_late, is_staff, book_type)
#    Data-flow assigned function (variable: fine) for student ID 210129050
# ===========================================================================


@pytest.mark.parametrize("days_late", [-10, -1])
def test_library_fine_invalid_days_late(days_late):
    """Spec: days_late must be 0 or more, otherwise ValueError('days_late must be 0 or more')."""
    with pytest.raises(ValueError, match=r"^days_late must be 0 or more$"):
        library_fine(days_late, False, "normal")


@pytest.mark.parametrize(
    "days_late, is_staff, book_type, expected",
    [
        # Boundary days_late = 0 across book types and staff flag
        (0, False, "normal", 0),
        (0, True, "reference", 0),
        (0, False, "thesis", 0),
        # Standard book (2 TL/day): uncapped for non-staff even above 50 TL
        (1, False, "normal", 2),
        (25, False, "normal", 50),
        (26, False, "normal", 52),
        (40, False, "normal", 80),
        # Standard book for staff: capped at 50 TL when fine > 50
        (5, True, "normal", 10),
        (25, True, "normal", 50),
        (26, True, "normal", 50),
        # Thesis item (2 TL/day): capped at 50 TL even for non-staff
        (5, False, "thesis", 10),
        (25, False, "thesis", 50),
        (26, False, "thesis", 50),
        (26, True, "thesis", 50),
        # Reference book (5 TL/day): uncapped for non-staff, capped at 50 TL for staff
        (1, False, "reference", 5),
        (10, False, "reference", 50),
        (11, False, "reference", 55),
        (20, False, "reference", 100),
        (4, True, "reference", 20),
        (10, True, "reference", 50),
        (11, True, "reference", 50),
    ],
)
def test_library_fine_boundaries_and_rules(days_late, is_staff, book_type, expected):
    """Spec: 2 TL/day (5 TL/day for reference); capped at 50 TL for staff and thesis items."""
    assert library_fine(days_late, is_staff, book_type) == expected


def test_dataflow_library_fine_du_pairs():
    """Spec & Data-flow: exercises all five du-pairs (34->37, 34->39, 36->37, 36->39, 38->39)."""
    assert library_fine(30, True, "normal") == 50      # 34->37 (and 38->39)
    assert library_fine(5, False, "normal") == 10      # 34->39 (and 34->37)
    assert library_fine(12, True, "reference") == 50   # 36->37 (and 38->39)
    assert library_fine(4, False, "reference") == 20   # 36->39 (and 36->37)
    assert library_fine(30, False, "thesis") == 50     # 38->39 (and 34->37)


# ===========================================================================
# 3. club_points(events, is_volunteer, streak_weeks)
# ===========================================================================


@pytest.mark.parametrize(
    "events, streak_weeks",
    [
        (-1, 0),
        (0, -1),
        (-1, -1),
        (-5, 4),
        (3, -2),
    ],
)
def test_club_points_invalid_counts(events, streak_weeks):
    """Spec: events and streak_weeks must be 0 or more, otherwise ValueError('counts must be 0 or more')."""
    with pytest.raises(ValueError, match=r"^counts must be 0 or more$"):
        club_points(events, False, streak_weeks)


@pytest.mark.parametrize(
    "events, is_volunteer, streak_weeks, expected",
    [
        # Zero boundaries
        (0, False, 0, 0),
        (0, True, 0, 0),
        (0, False, 4, 0),
        # Non-volunteer across event counts and streak boundaries (3, 4, 5)
        (1, False, 0, 10),
        (2, False, 3, 20),
        (2, False, 4, 40),
        (2, False, 5, 40),
        (3, False, 0, 30),
        (5, False, 0, 50),
        (5, False, 3, 50),
        (5, False, 4, 100),
        # Volunteer bonus boundary (events = 2 vs 3 vs 4) without doubling
        (1, True, 0, 10),
        (2, True, 0, 20),
        (2, True, 3, 20),
        (3, True, 0, 80),
        (3, True, 3, 80),
        (4, True, 0, 90),
        (4, True, 3, 90),
        # Volunteer doubling via streak >= 4 (with events < 5)
        (2, True, 4, 40),
        (3, True, 4, 160),
        (3, True, 5, 160),
        (4, True, 4, 180),
        # Volunteer doubling via events >= 5 (even with streak < 4)
        (5, True, 0, 200),
        (5, True, 3, 200),
        (6, True, 0, 220),
        # Volunteer with both streak >= 4 and events >= 5 (doubled once)
        (5, True, 4, 200),
        (6, True, 5, 220),
    ],
)
def test_club_points_boundaries_and_rules(events, is_volunteer, streak_weeks, expected):
    """Spec: 10 pts/event; +50 for volunteer with >=3 events; doubled for streak >=4 or volunteer with >=5 events."""
    assert club_points(events, is_volunteer, streak_weeks) == expected


# ===========================================================================
# 4. printing_cost(pages, is_color, is_student)
# ===========================================================================


@pytest.mark.parametrize("pages", [-5, 0, 501, 600])
def test_printing_cost_invalid_pages(pages):
    """Spec: pages must be 1-500, otherwise ValueError('pages must be 1-500')."""
    with pytest.raises(ValueError, match=r"^pages must be 1-500$"):
        printing_cost(pages, False, False)


@pytest.mark.parametrize(
    "pages, is_color, is_student, expected",
    [
        # Non-student black-and-white (50 kurus/page) at boundaries 1, 99, 100, 101, 500
        (1, False, False, 50),
        (2, False, False, 100),
        (99, False, False, 4950),
        (100, False, False, 5000),
        (500, False, False, 25000),
        # Non-student color (200 kurus/page) at boundaries 1, 99, 100, 500
        (1, True, False, 200),
        (2, True, False, 400),
        (99, True, False, 19800),
        (100, True, False, 20000),
        (500, True, False, 100000),
        # Student black-and-white: always 20% off (40 kurus/page) regardless of page count
        (1, False, True, 40),
        (10, False, True, 400),
        (99, False, True, 3960),
        (100, False, True, 4000),
        (101, False, True, 4040),
        (500, False, True, 20000),
        # Student color: full price below 100 pages, 20% off (160 kurus/page) for >=100 pages
        (1, True, True, 200),
        (10, True, True, 2000),
        (99, True, True, 19800),
        (100, True, True, 16000),
        (101, True, True, 16160),
        (500, True, True, 80000),
    ],
)
def test_printing_cost_boundaries_and_rules(pages, is_color, is_student, expected):
    """Spec: B&W 50 kurus, color 200 kurus; students get 20% off for B&W or >=100 pages."""
    assert printing_cost(pages, is_color, is_student) == expected


# ===========================================================================
# 5. gym_fee(age, is_member, guests)
# ===========================================================================


@pytest.mark.parametrize(
    "age, guests",
    [
        (15, 0),
        (0, 0),
        (-1, 2),
        (16, -1),
        (20, -5),
        (16, 6),
        (30, 10),
        (15, -1),
        (15, 6),
    ],
)
def test_gym_fee_invalid_inputs(age, guests):
    """Spec: age must be 16+ and guests 0-5, otherwise ValueError('age must be 16+ and guests 0-5')."""
    with pytest.raises(ValueError, match=r"^age must be 16\+ and guests 0-5$"):
        gym_fee(age, False, guests)


@pytest.mark.parametrize(
    "age, is_member, guests, expected",
    [
        # Valid age boundary 16 and guest boundaries 0, 2, 3, 4, 5 for non-member < 65
        (16, False, 0, 30),
        (20, False, 1, 50),
        (20, False, 2, 70),
        (20, False, 3, 90),
        (20, False, 5, 130),
        # Age boundary 64 vs 65 vs 66 for non-member (20 TL off when guests >= 3 and age >= 65)
        (64, False, 3, 90),
        (64, False, 5, 130),
        (65, False, 0, 30),
        (65, False, 2, 70),
        (65, False, 3, 70),
        (65, False, 4, 90),
        (65, False, 5, 110),
        (66, False, 2, 70),
        (66, False, 3, 70),
        (66, False, 4, 90),
        # Member < 65: free entry (0 TL), 20 TL/guest, 20 TL off when guests >= 3
        (16, True, 0, 0),
        (20, True, 1, 20),
        (20, True, 2, 40),
        (20, True, 3, 40),
        (20, True, 4, 60),
        (20, True, 5, 80),
        # Member >= 65: free entry, 20 TL off once when guests >= 3
        (65, True, 2, 40),
        (65, True, 3, 40),
        (70, True, 5, 80),
    ],
)
def test_gym_fee_boundaries_and_rules(age, is_member, guests, expected):
    """Spec: 30 TL entry (0 for member) + 20 TL/guest; 20 TL off for >=3 guests if member or age >=65."""
    assert gym_fee(age, is_member, guests) == expected
