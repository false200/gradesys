from django import forms
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory

from .models import Paper, Author


class PaperForm(forms.ModelForm):
    """Requirement 1 — paper metadata including semester (current-semester scope)."""

    class Meta:
        model = Paper
        fields = "__all__"
        widgets = {
            "pub_date": forms.DateInput(attrs={"type": "date"}),
        }
        labels = {
            "title": "Paper title",
            "category": "Publication category",
            "publication_name": "Name of publication (conference / journal)",
            "pub_date": "Date of publication or presentation",
            "status": "Status",
            "scopus_proof": "Scopus proof (link or file name)",
            "semester": "Semester",
        }
        help_texts = {
            "category": "Conference or Journal.",
            "scopus_proof": "Link to Scopus listing or local proof file name.",
            "semester": "Academic semester this work belongs to (e.g. Spring 2026).",
        }


class AuthorForm(forms.ModelForm):
    """Requirement 2 — authors; Rule 3 fields validated per row."""

    class Meta:
        model = Author
        fields = ["name", "category", "branch", "student_id", "contribution_pct"]
        widgets = {
            "contribution_pct": forms.NumberInput(
                attrs={"min": 0, "max": 100, "step": 1}
            ),
        }
        labels = {
            "name": "Author name",
            "category": "Author category",
            "branch": "Branch / department",
            "student_id": "Student ID",
            "contribution_pct": "Contribution % (students only)",
        }
        help_texts = {
            "branch": "Academic branch for reporting (e.g. CSE).",
            "contribution_pct": "Student authors only: percentages across all students on this paper must total 100%.",
        }

    def clean(self):
        cleaned = super().clean()
        cat = cleaned.get("category")
        name = (cleaned.get("name") or "").strip()
        sid = (cleaned.get("student_id") or "").strip()
        pct = cleaned.get("contribution_pct")

        if not name:
            self.add_error("name", "Author name is required.")

        if cat == "Student":
            if not sid:
                self.add_error(
                    "student_id",
                    "Student ID is mandatory for student authors.",
                )
            if pct is None:
                self.add_error(
                    "contribution_pct",
                    "Contribution % is required for student authors.",
                )
            elif pct < 0 or pct > 100:
                self.add_error(
                    "contribution_pct",
                    "Contribution must be between 0 and 100.",
                )
        return cleaned


AuthorFormSet = inlineformset_factory(
    Paper, Author, form=AuthorForm, extra=0, can_delete=True
)
