"""Business-rule and aggregation tests (Rules 5–6, dashboard consistency)."""
from datetime import date

from django.test import Client, TestCase

from marks.models import Author, Paper
from marks import reporting


class GraceMarksModelTests(TestCase):
    """Rule 5: grace_marks = contribution_pct × 0.10 per author row."""

    def test_grace_marks_formula(self):
        p = Paper.objects.create(
            title="T",
            publication_name="P",
            category="Journal",
            pub_date=date(2026, 1, 1),
            status="Published",
            scopus_proof="x",
            semester="S1",
        )
        a = Author.objects.create(
            paper=p,
            name="Student One",
            category="Student",
            branch="CSE",
            student_id="ID001",
            contribution_pct=35,
        )
        self.assertEqual(a.grace_marks, 3.5)


class ReportingAggregationTests(TestCase):
    """Rules 6A–6C: dashboard math matches manual expectations."""

    def setUp(self):
        # Paper 1 — CSE, Journal, two students 60 + 40
        self.p1 = Paper.objects.create(
            title="Paper Alpha",
            publication_name="Venue A",
            category="Journal",
            pub_date=date(2026, 2, 1),
            status="Published",
            scopus_proof="proof1",
            semester="Spring 2026",
        )
        Author.objects.create(
            paper=self.p1,
            name="Alice",
            category="Student",
            branch="CSE",
            student_id="S001",
            contribution_pct=60,
        )
        Author.objects.create(
            paper=self.p1,
            name="Bob",
            category="Student",
            branch="CSE",
            student_id="S002",
            contribution_pct=40,
        )

        # Paper 2 — CSE, Conference, S001 solo 100%
        self.p2 = Paper.objects.create(
            title="Paper Beta",
            publication_name="Venue B",
            category="Conference",
            pub_date=date(2026, 3, 1),
            status="Presented",
            scopus_proof="proof2",
            semester="Spring 2026",
        )
        Author.objects.create(
            paper=self.p2,
            name="Alice",
            category="Student",
            branch="CSE",
            student_id="S001",
            contribution_pct=100,
        )

        # Paper 3 — ECE, Journal, one student
        self.p3 = Paper.objects.create(
            title="Paper Gamma",
            publication_name="Venue C",
            category="Journal",
            pub_date=date(2025, 10, 1),
            status="Published",
            scopus_proof="proof3",
            semester="Fall 2025",
        )
        Author.objects.create(
            paper=self.p3,
            name="Carol",
            category="Student",
            branch="ECE",
            student_id="S003",
            contribution_pct=100,
        )

    def test_landing_counts(self):
        counts = reporting.get_landing_counts()
        self.assertEqual(counts["total_papers"], 3)
        self.assertEqual(counts["total_students"], 3)

    def test_student_report_totals(self):
        rows = reporting.build_student_report_data()
        by_id = {r["student_id"]: r for r in rows}

        # S001: 60 + 100 = 160 → 16.0 grace
        self.assertAlmostEqual(by_id["S001"]["total_grace"], 16.0, places=5)
        # S002: 40 → 4.0
        self.assertAlmostEqual(by_id["S002"]["total_grace"], 4.0, places=5)
        # S003: 100 → 10.0
        self.assertAlmostEqual(by_id["S003"]["total_grace"], 10.0, places=5)

        # Row grace marks sum matches total for S001
        s001_rows = by_id["S001"]["papers"]
        manual = sum(a.grace_marks for a in s001_rows)
        self.assertAlmostEqual(manual, by_id["S001"]["total_grace"], places=5)

    def test_branch_stats_distinct_papers(self):
        stats = list(reporting.build_branch_stats())
        by_branch = {s["branch"]: s for s in stats}

        cse = by_branch["CSE"]
        self.assertEqual(cse["total_papers"], 2)
        self.assertEqual(cse["journal_count"], 1)
        self.assertEqual(cse["conf_count"], 1)

        ece = by_branch["ECE"]
        self.assertEqual(ece["total_papers"], 1)
        self.assertEqual(ece["journal_count"], 1)
        self.assertEqual(ece["conf_count"], 0)

    def test_branch_student_report_matches_student_totals(self):
        branch_data = reporting.build_branch_student_report_data()
        student_rows = reporting.build_student_report_data()

        # Global: sum of per-student totals from 6A
        global_student_sum = sum(r["total_grace"] for r in student_rows)

        # Sum of branch_aggregated_score (each student in one branch in this fixture)
        branch_sum = sum(b["branch_aggregated_score"] for b in branch_data)

        self.assertAlmostEqual(global_student_sum, branch_sum, places=5)

        # CSE: Alice 16 + Bob 4 = 20
        cse = next(b for b in branch_data if b["branch_name"] == "CSE")
        self.assertAlmostEqual(cse["branch_aggregated_score"], 20.0, places=5)


class PublicViewSmokeTests(TestCase):
    """All pages are public — no auth required."""

    def setUp(self):
        p = Paper.objects.create(
            title="X",
            publication_name="Y",
            category="Journal",
            pub_date=date(2026, 1, 1),
            status="Published",
            scopus_proof="z",
            semester="S",
        )
        Author.objects.create(
            paper=p,
            name="N",
            category="Student",
            branch="CSE",
            student_id="Z1",
            contribution_pct=100,
        )

    def test_views_200(self):
        c = Client()
        for path in (
            "/",
            "/submit/",
            "/report/students/",
            "/report/branches/",
            "/report/branch-students/",
        ):
            with self.subTest(path=path):
                r = c.get(path)
                self.assertEqual(r.status_code, 200)


from django.db import IntegrityError

from marks.constants import (
    GRACE_MARKS_FACTOR,
    MAX_PAPERS_PER_STUDENT_PER_SEMESTER,
    REQUIRED_STUDENT_CONTRIBUTION_TOTAL,
)


class ProblemStatementRuleTests(TestCase):
    """Locks requirements from the official problem brief (Rules 4–5)."""

    def test_rule_5_example_from_spec(self):
        """40% contribution → 4 marks (marks = contribution × 10 / 100)."""
        self.assertAlmostEqual(40 * GRACE_MARKS_FACTOR, 4.0)
        self.assertAlmostEqual(GRACE_MARKS_FACTOR, 0.1)

    def test_rule_4_unique_title_plus_publication_global(self):
        """Same paper title + publication cannot be stored twice (any semester)."""
        Paper.objects.create(
            title="Duplicate Test",
            publication_name="IEEE Access",
            category="Journal",
            pub_date=date(2026, 1, 1),
            status="Published",
            scopus_proof="x",
            semester="Spring 2026",
        )
        with self.assertRaises(IntegrityError):
            Paper.objects.create(
                title="Duplicate Test",
                publication_name="IEEE Access",
                category="Conference",
                pub_date=date(2027, 1, 1),
                status="Accepted",
                scopus_proof="y",
                semester="Fall 2027",
            )

    def test_constants_match_problem_statement(self):
        self.assertEqual(MAX_PAPERS_PER_STUDENT_PER_SEMESTER, 2)
        self.assertEqual(REQUIRED_STUDENT_CONTRIBUTION_TOTAL, 100)


import re

from django.core.management import call_command


def _norm(html):
    """Collapse whitespace so number/label assertions don't depend on formatting."""
    return re.sub(r"\s+", " ", html)


class FrontendBackendParityTests(TestCase):
    """
    Render every page and assert the visible values are identical to what
    reporting.* computes from the database (no UI hardcoding).
    """

    def setUp(self):
        # Same fixture shape as ReportingAggregationTests so expected math is well-known.
        self.p1 = Paper.objects.create(
            title="Paper Alpha",
            publication_name="Venue A",
            category="Journal",
            pub_date=date(2026, 2, 1),
            status="Published",
            scopus_proof="proof1",
            semester="Spring 2026",
        )
        Author.objects.create(paper=self.p1, name="Alice", category="Student",
                              branch="CSE", student_id="S001", contribution_pct=60)
        Author.objects.create(paper=self.p1, name="Bob", category="Student",
                              branch="CSE", student_id="S002", contribution_pct=40)

        self.p2 = Paper.objects.create(
            title="Paper Beta",
            publication_name="Venue B",
            category="Conference",
            pub_date=date(2026, 3, 1),
            status="Presented",
            scopus_proof="proof2",
            semester="Spring 2026",
        )
        Author.objects.create(paper=self.p2, name="Alice", category="Student",
                              branch="CSE", student_id="S001", contribution_pct=100)

        self.p3 = Paper.objects.create(
            title="Paper Gamma",
            publication_name="Venue C",
            category="Journal",
            pub_date=date(2025, 10, 1),
            status="Published",
            scopus_proof="proof3",
            semester="Fall 2025",
        )
        Author.objects.create(paper=self.p3, name="Carol", category="Student",
                              branch="ECE", student_id="S003", contribution_pct=100)

        self.client = Client()

    # ---------- Landing page (/) ----------
    def test_landing_renders_exact_counts(self):
        expected = reporting.get_landing_counts()
        html = _norm(self.client.get("/").content.decode())

        self.assertIn(f">{expected['total_papers']}<", html)
        self.assertIn(f">{expected['total_students']}<", html)
        # Sanity vs known fixture: 3 papers, 3 distinct students.
        self.assertEqual(expected["total_papers"], 3)
        self.assertEqual(expected["total_students"], 3)

    # ---------- Student report (/report/students/) ----------
    def test_student_report_renders_per_paper_and_totals(self):
        expected = reporting.build_student_report_data()
        html = _norm(self.client.get("/report/students/").content.decode())

        for row in expected:
            self.assertIn(row["student_id"], html, msg="student_id missing")
            self.assertIn(row["name"], html, msg="student name missing")
            # Total grace marks (e.g. "16.0", "4.0", "10.0")
            self.assertIn(str(row["total_grace"]), html)
            for a in row["papers"]:
                self.assertIn(a.paper.title, html, "paper title missing")
                self.assertIn(f"Sem {a.paper.semester}", html, "semester label missing")
                self.assertIn(f"{a.contribution_pct}%", html, "contribution % missing")
                self.assertIn(str(a.grace_marks), html, "row grace marks missing")

    # ---------- Branch report (/report/branches/) ----------
    def test_branch_report_renders_exact_counts(self):
        stats = list(reporting.build_branch_stats())
        html = _norm(self.client.get("/report/branches/").content.decode())

        for s in stats:
            self.assertIn(s["branch"], html)
            # Numbers can repeat across rows; assertIn is enough — full row math
            # is already covered by ReportingAggregationTests.
            self.assertIn(f">{s['total_papers']}<", html)
            self.assertIn(f">{s['conf_count']}<", html)
            self.assertIn(f">{s['journal_count']}<", html)

    # ---------- Branch performance (/report/branch-students/) ----------
    def test_branch_student_report_renders_aggregated_score_and_students(self):
        data = reporting.build_branch_student_report_data()
        html = _norm(self.client.get("/report/branch-students/").content.decode())

        for branch in data:
            self.assertIn(branch["branch_name"], html)
            self.assertIn(str(branch["branch_aggregated_score"]), html,
                          msg=f"aggregated score missing for {branch['branch_name']}")
            for st in branch["students"]:
                self.assertIn(st["student_id"], html)
                self.assertIn(st["name"], html)
                self.assertIn(str(st["total_grace"]), html)

    # ---------- Public access (no auth wall) ----------
    def test_pages_are_public(self):
        for path in ("/", "/submit/", "/report/students/",
                     "/report/branches/", "/report/branch-students/"):
            with self.subTest(path=path):
                r = self.client.get(path)
                self.assertEqual(r.status_code, 200)


class SeedDemoDataTests(TestCase):
    """
    The shipped `seed_demo` command must produce data that makes the dashboard
    add up: every paper's student contributions sum to 100 (Rule 3).
    """

    def test_seed_demo_inserts_consistent_data(self):
        call_command("seed_demo", "--clear", verbosity=0)

        self.assertEqual(Paper.objects.count(), 8)

        for p in Paper.objects.all():
            student_total = sum(
                a.contribution_pct
                for a in p.authors.filter(category="Student")
            )
            self.assertEqual(
                student_total,
                100,
                msg=f"Paper '{p.title}' student contribution = {student_total}, expected 100",
            )

        # Per Rule 4, no student should have > 2 papers in the same semester
        from collections import Counter
        rows = (
            Author.objects.filter(category="Student")
            .exclude(student_id="")
            .values_list("student_id", "paper__semester")
        )
        counts = Counter(rows)
        for (sid, sem), n in counts.items():
            self.assertLessEqual(
                n,
                MAX_PAPERS_PER_STUDENT_PER_SEMESTER,
                msg=f"{sid} has {n} papers in {sem} (max {MAX_PAPERS_PER_STUDENT_PER_SEMESTER})",
            )
