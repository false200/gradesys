"""
Populate the database with realistic demo papers and authors for UI testing.
Student contribution totals are always 100% per paper (Rule 3).
"""
from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from marks.models import Paper, Author


def paper(title, pub_name, category, pub_date, status, semester, authors_spec):
    """
    authors_spec: list of dicts with keys:
      name, category, branch, student_id (optional), contribution_pct
    Student rows must sum to 100.
    """
    p = Paper.objects.create(
        title=title,
        publication_name=pub_name,
        category=category,
        pub_date=pub_date,
        status=status,
        scopus_proof=f"https://example.org/scopus/demo-{title[:20].replace(' ', '-')}.pdf",
        semester=semester,
    )
    for row in authors_spec:
        Author.objects.create(
            paper=p,
            name=row["name"],
            category=row["category"],
            branch=row["branch"],
            student_id=row.get("student_id") or "",
            contribution_pct=row["contribution_pct"],
        )
    return p


class Command(BaseCommand):
    help = "Insert demo grace-marks data (papers + authors). Use --clear to wipe existing marks first."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete all papers (and authors) before seeding.",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            with transaction.atomic():
                Paper.objects.all().delete()
                self.stdout.write(self.style.WARNING("Cleared existing papers and authors."))
        elif Paper.objects.exists():
            self.stdout.write(
                self.style.WARNING(
                    "Database already has papers. Pass --clear to replace with demo data."
                )
            )
            return

        with transaction.atomic():
            # --- Spring 2026 ---
            paper(
                "Adaptive Routing for IoT Mesh Networks",
                "IEEE Internet of Things Journal",
                "Journal",
                date(2026, 2, 15),
                "Published",
                "Spring 2026",
                [
                    {"name": "Priya Nair", "category": "Student", "branch": "CSE", "student_id": "AM.EN.U4CSE21001", "contribution_pct": 60},
                    {"name": "Dr. Kumar", "category": "Faculty", "branch": "CSE", "contribution_pct": 0},
                    {"name": "Rahul Singh", "category": "Student", "branch": "CSE", "student_id": "AM.EN.U4CSE21007", "contribution_pct": 40},
                ],
            )
            paper(
                "Low-Latency Edge Inference Using Quantised CNNs",
                "ACM MobiSys",
                "Conference",
                date(2026, 3, 2),
                "Presented",
                "Spring 2026",
                [
                    {"name": "Priya Nair", "category": "Student", "branch": "CSE", "student_id": "AM.EN.U4CSE21001", "contribution_pct": 100},
                ],
            )
            paper(
                "MEMS Resonator Characterisation under Thermal Stress",
                "Journal of Microelectromechanical Systems",
                "Journal",
                date(2026, 1, 20),
                "Published",
                "Spring 2026",
                [
                    {"name": "Arjun Menon", "category": "Student", "branch": "ECE", "student_id": "AM.EN.U4ECE21002", "contribution_pct": 55},
                    {"name": "Neha Iyer", "category": "Student", "branch": "ECE", "student_id": "AM.EN.U4ECE21009", "contribution_pct": 45},
                ],
            )
            paper(
                "Blockchain-Audit Trails for Academic Credential Sharing",
                "IEEE Blockchain",
                "Conference",
                date(2026, 4, 5),
                "Accepted",
                "Spring 2026",
                [
                    {"name": "Sneha Reddy", "category": "Student", "branch": "CSE", "student_id": "AM.EN.U4CSE21003", "contribution_pct": 70},
                    {"name": "Faculty Advisor", "category": "Faculty", "branch": "CSE", "contribution_pct": 0},
                    {"name": "Vikram Das", "category": "Student", "branch": "CSE", "student_id": "AM.EN.U4CSE21014", "contribution_pct": 30},
                ],
            )

            # --- Fall 2025 ---
            paper(
                "Hybrid Composite Structures for UAV Landing Gear",
                "Composite Structures",
                "Journal",
                date(2025, 11, 8),
                "Published",
                "Fall 2025",
                [
                    {"name": "Ananya Krishnan", "category": "Student", "branch": "MECH", "student_id": "AM.EN.U4MECH20044", "contribution_pct": 100},
                ],
            )
            paper(
                "Explainable AI for Chest X-Ray Screening",
                "Medical Image Analysis",
                "Journal",
                date(2025, 10, 22),
                "Published",
                "Fall 2025",
                [
                    {"name": "Sneha Reddy", "category": "Student", "branch": "CSE", "student_id": "AM.EN.U4CSE21003", "contribution_pct": 50},
                    {"name": "Karthik Rao", "category": "Student", "branch": "CSE", "student_id": "AM.EN.U4CSE21021", "contribution_pct": 50},
                ],
            )
            paper(
                "Wide-Bandgap GaN Converter Topology Survey",
                "IEEE Transactions on Power Electronics",
                "Journal",
                date(2025, 9, 14),
                "Published",
                "Fall 2025",
                [
                    {"name": "Divya Suresh", "category": "Student", "branch": "EEE", "student_id": "AM.EN.U4EEE20031", "contribution_pct": 100},
                ],
            )

            # Extra conference row for branch analytics variety
            paper(
                "Student Mental-Health Signals from Campus Wi-Fi Mobility",
                "ACM CHI Workshops",
                "Conference",
                date(2025, 12, 1),
                "Presented",
                "Fall 2025",
                [
                    {"name": "Meera Joseph", "category": "Student", "branch": "CSE", "student_id": "AM.EN.U4CSE21008", "contribution_pct": 40},
                    {"name": "Tom External", "category": "External", "branch": "External", "contribution_pct": 0},
                    {"name": "Aditya Pillai", "category": "Student", "branch": "CSE", "student_id": "AM.EN.U4CSE21019", "contribution_pct": 60},
                ],
            )

        count_p = Paper.objects.count()
        count_a = Author.objects.count()
        self.stdout.write(self.style.SUCCESS(f"Demo data ready: {count_p} papers, {count_a} author rows."))
