"""
Centralised aggregation logic for dashboards and reports (Rules 5–6).

All grace-mark totals use: sum(contribution_pct) × GRACE_MARKS_FACTOR
(same as problem statement: marks = (contribution %) × 10 / 100).
"""
from django.db.models import Count, Q, Sum

from .constants import GRACE_MARKS_FACTOR
from .models import Author, Paper


def student_author_queryset():
    """Student author rows with a non-empty student_id (registry rows)."""
    return Author.objects.filter(category="Student").exclude(student_id="")


def get_landing_counts():
    """Portal home: paper count + distinct student IDs with submissions."""
    total_papers = Paper.objects.count()
    total_students = (
        student_author_queryset().values("student_id").distinct().count()
    )
    return {"total_papers": total_papers, "total_students": total_students}


def build_student_report_data():
    """
    Rule 6A: per-student rows, total grace = sum(contribution_pct) × 0.1
    across all that student's Author rows.
    """
    unique_ids = (
        student_author_queryset()
        .values_list("student_id", flat=True)
        .distinct()
    )
    report_data = []
    for sid in unique_ids:
        records = (
            Author.objects.filter(student_id=sid, category="Student")
            .order_by("paper_id", "id")
        )
        if not records.exists():
            continue
        total_contribution = (
            records.aggregate(s=Sum("contribution_pct"))["s"] or 0
        )
        total_grace = total_contribution * GRACE_MARKS_FACTOR
        report_data.append(
            {
                "student_id": sid,
                "name": records.first().name,
                "papers": records,
                "total_grace": total_grace,
            }
        )
    return report_data


def build_branch_stats():
    """
    Rule 6B: per branch, distinct paper counts by category (student rows only).
    """
    return (
        student_author_queryset()
        .values("branch")
        .annotate(
            total_papers=Count("paper", distinct=True),
            conf_count=Count(
                "paper", filter=Q(paper__category="Conference"), distinct=True
            ),
            journal_count=Count(
                "paper", filter=Q(paper__category="Journal"), distinct=True
            ),
        )
        .order_by("branch")
    )


def build_branch_student_report_data():
    """
    Rule 6C: per branch, each student's total_grace = Sum(contribution_pct)×0.1;
    branch_aggregated_score = sum of those student totals in the branch.
    """
    branches = (
        student_author_queryset()
        .values_list("branch", flat=True)
        .distinct()
    )
    report_data = []
    for b_name in branches:
        students = (
            Author.objects.filter(branch=b_name, category="Student")
            .exclude(student_id="")
            .values("student_id", "name")
            .annotate(total_grace=Sum("contribution_pct") * GRACE_MARKS_FACTOR)
            .order_by("-total_grace")
        )
        branch_total = sum(
            (row["total_grace"] or 0) for row in students
        )
        report_data.append(
            {
                "branch_name": b_name,
                "students": students,
                "branch_aggregated_score": branch_total,
            }
        )
    return report_data
