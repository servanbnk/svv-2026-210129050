# Week 8 analysis

Student ID: 210129050
MC/DC function: shuttle_fare
Data-flow function: library_fine

<!-- Find your two functions in the table in the Task Guide (last digit of your student number).
     Keep the headings and the line labels exactly as they are: the grader reads them. -->

## MC/DC

Decision: `is_night and not (has_pass and distance_km <= 10)`

Conditions, in the order they appear in the decision:
- C1: `is_night`
- C2: `has_pass`
- C3: `distance_km <= 10`

| Test | Call | C1 | C2 | C3 | Decision |
|------|------|----|----|----|----------|
| M1 | shuttle_fare(5, True, False) | T | F | T | T |
| M2 | shuttle_fare(5, False, False) | F | F | T | F |
| M3 | shuttle_fare(5, True, True) | T | T | T | F |
| M4 | shuttle_fare(20, True, True) | T | T | F | T |

Independence pairs:
- C1: M1 and M2
- C2: M1 and M3
- C3: M3 and M4

## Data-flow

Variable: `fine`
Definitions: 34, 36, 38
Uses: 37, 39
du-pairs: 34->37, 34->39, 36->37, 36->39, 38->39

| du-pair | Test call that exercises it |
|---------|-----------------------------|
| 34->37 | library_fine(30, True, "normal") |
| 34->39 | library_fine(5, False, "normal") |
| 36->37 | library_fine(12, True, "reference") |
| 36->39 | library_fine(4, False, "reference") |
| 38->39 | library_fine(30, False, "thesis") |

## Survivors

<!-- One line for every mutant that is still in "survivors" in your week8_mutation.json:
     - <mutant id>: equivalent: <why no test can ever kill it>
     If a survivor is not equivalent, do not list it as equivalent: write a test that kills it. -->
- library_fine.18: equivalent: when fine == 50, entering the branch sets fine = 50, which returns the exact same value 50 as skipping it.
- library_fine.19: equivalent: for any integer days_late >= 0, fine is either a multiple of 2 or a multiple of 5 and can never equal 51, so fine > 51 and fine > 50 hold for the exact same inputs.
- library_fine.20: equivalent: for any integer days_late >= 0, fine is an integer so the only value with fine > 49 and not fine > 50 is fine == 50, where setting fine = 50 still returns 50.
- printing_cost.27: equivalent: cost is pages * 50 or pages * 200, so cost * 80 is always a multiple of 100 and / and // give the same number.
