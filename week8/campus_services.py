"""CampusPass services (Week 8 task). Do NOT change this file: test it.

Every function has a Spec in its docstring. Your tests must check the values the
Spec gives, not the values the code happens to return.
"""


def shuttle_fare(distance_km, is_night, has_pass):
    """Fare in TL for one campus shuttle ride.

    distance_km must be 0-50, otherwise ValueError("distance must be 0-50").
    A ride of up to 10 km costs 15 TL; a longer ride costs 25 TL.
    A night ride costs 5 TL extra, except for a pass holder riding at most 10 km.
    """
    if distance_km < 0 or distance_km > 50:
        raise ValueError("distance must be 0-50")
    fare = 15
    if distance_km > 10:
        fare = 25
    if is_night and not (has_pass and distance_km <= 10):
        fare += 5
    return fare


def library_fine(days_late, is_staff, book_type):
    """Fine in TL for a library item returned late.

    days_late must be 0 or more, otherwise ValueError("days_late must be 0 or more").
    The fine is 2 TL per day; a "reference" book costs 5 TL per day.
    A fine above 50 TL is capped at 50 TL for staff and for "thesis" items.
    """
    if days_late < 0:
        raise ValueError("days_late must be 0 or more")
    fine = days_late * 2
    if book_type == "reference":
        fine = days_late * 5
    if fine > 50 and (is_staff or book_type == "thesis"):
        fine = 50
    return fine


def club_points(events, is_volunteer, streak_weeks):
    """Reward points for a student club member.

    events and streak_weeks must be 0 or more, otherwise ValueError("counts must be 0 or more").
    Every event gives 10 points. A volunteer who attended at least 3 events gets 50 bonus points.
    The points are doubled for a streak of at least 4 weeks, or for a volunteer
    who attended at least 5 events.
    """
    if events < 0 or streak_weeks < 0:
        raise ValueError("counts must be 0 or more")
    points = events * 10
    if is_volunteer and events >= 3:
        points += 50
    if streak_weeks >= 4 or (is_volunteer and events >= 5):
        points = points * 2
    return points


def printing_cost(pages, is_color, is_student):
    """Cost in kurus of a print job.

    pages must be 1-500, otherwise ValueError("pages must be 1-500").
    A black-and-white page costs 50 kurus; a color page costs 200 kurus.
    Students get 20% off when the job is black-and-white or has at least 100 pages.
    """
    if pages < 1 or pages > 500:
        raise ValueError("pages must be 1-500")
    cost = pages * 50
    if is_color:
        cost = pages * 200
    if is_student and (pages >= 100 or not is_color):
        cost = cost * 80 // 100
    return cost


def gym_fee(age, is_member, guests):
    """Gym entry fee in TL.

    age must be at least 16 and guests 0-5, otherwise ValueError("age must be 16+ and guests 0-5").
    Entry costs 30 TL, free for members. Every guest costs 20 TL.
    A visit with at least 3 guests gets 20 TL off when the visitor is a member or is 65 or older.
    """
    if age < 16 or guests < 0 or guests > 5:
        raise ValueError("age must be 16+ and guests 0-5")
    fee = 30
    if is_member:
        fee = 0
    fee += guests * 20
    if guests >= 3 and (is_member or age >= 65):
        fee -= 20
    return fee
