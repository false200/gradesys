"""
Grace Marks Management System — constants aligned with the official problem statement.

Rule 5 — Grace marks (per student author row):
    marks = (student contribution %) × 10 / 100
    Example: 40% → 4 marks. Maximum one student can earn on a single paper = 10 (at 100%).

Rule 4 — Limits enforced in submit_paper view + DB unique_together on (title, publication_name).
"""
# Maximum grace marks attributable to students on one paper (when student contributions sum to 100%).
MAX_GRACE_MARKS_PER_PAPER = 10

# Multiplier in marks = contribution_pct * MULTIPLIER / 100  (same as contribution_pct * 0.10)
GRACE_MARKS_MULTIPLIER = MAX_GRACE_MARKS_PER_PAPER

# Marks per 1% contribution (Rule 5): 10 / 100 = 0.1
GRACE_MARKS_FACTOR = GRACE_MARKS_MULTIPLIER / 100

# Maximum papers one student may appear on per semester (student rows counted).
MAX_PAPERS_PER_STUDENT_PER_SEMESTER = 2

# Student contributions on a single paper must sum to this percentage.
REQUIRED_STUDENT_CONTRIBUTION_TOTAL = 100
