# Week 7 design

Student ID: 210129050

<!--
Fill in one section for EACH of your two assigned functions (see the table in the task guide:
the last digit of your student ID decides them). Keep the headings, the field names and the
table layout exactly as they are: the grader reads this file automatically.

- Decisions: every if, elif, for and while counts as one decision
  (an 'and' / 'or' inside one if is still ONE decision in the CFG).
- Nodes (N) and Edges (E): count them on the control flow graph you drew.
- V(G): E - N + 2 must give the same number as decisions + 1.
- radon: the number radon prints for this function:  radon cc week7/campus_orders.py -s
- Basis paths: exactly V(G) rows. The Test column names the test function in test_week7.py
  that follows this path (one test may not be used for two different paths).
-->

## Function: seat_fee

- Decisions: 4
- Nodes (N): 8
- Edges (E): 11
- V(G): 5
- radon: 6

| Path | Decisions taken | Input | Expected (from the Spec) | Test |
|---|---|---|---|---|
| P1 | zone == "A" (True), is_student (False) | ("A", False) | 120 | test_seat_fee_p1_zone_a_standard |
| P2 | zone == "A" (False), zone == "B" (True), is_student and zone != "A" (True) | ("B", True) | 40.0 | test_seat_fee_p2_zone_b_student |
| P3 | zone == "A" (False), zone == "B" (False), zone == "C" (True), is_student and zone != "A" (False) | ("C", False) | 50 | test_seat_fee_p3_zone_c_standard |
| P4 | zone == "A" (False), zone == "B" (False), zone == "C" (False) | ("D", False) | ValueError | test_seat_fee_p4_unknown_zone_raises |
| P5 | zone == "A" (True), is_student (True) | ("A", True) | 120 | test_seat_fee_p5_zone_a_student_no_discount |

## Function: can_enter

- Decisions: 3
- Nodes (N): 6
- Edges (E): 8
- V(G): 4
- radon: 4

| Path | Decisions taken | Input | Expected (from the Spec) | Test |
|---|---|---|---|---|
| P1 | ticket_status != "CONFIRMED" (True) | ("PENDING", True, 10) | False | test_can_enter_p1_unconfirmed_status |
| P2 | ticket_status != "CONFIRMED" (False), not has_id (True) | ("CONFIRMED", False, 10) | False | test_can_enter_p2_missing_id |
| P3 | ticket_status != "CONFIRMED" (False), not has_id (False), minutes_late > 30 (True) | ("CONFIRMED", True, 35) | False | test_can_enter_p4_minutes_late_exceeded |
| P4 | ticket_status != "CONFIRMED" (False), not has_id (False), minutes_late > 30 (False) | ("CONFIRMED", True, 20) | True | test_can_enter_p3_on_time_with_id |
