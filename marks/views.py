from django.shortcuts import render, redirect
from django.contrib import messages
from .constants import (
    MAX_PAPERS_PER_STUDENT_PER_SEMESTER,
    REQUIRED_STUDENT_CONTRIBUTION_TOTAL,
)
from .forms import PaperForm, AuthorFormSet
from .models import Author

from . import reporting


def submit_paper(request):
    if request.method == 'POST':
        form = PaperForm(request.POST)
        formset = AuthorFormSet(request.POST)
        
        if form.is_valid() and formset.is_valid():
            authors_data = formset.cleaned_data
            current_semester = form.cleaned_data.get('semester')
            active_authors = [a for a in authors_data if a and not a.get('DELETE')]

            # --- RULE 4: MANDATORY STUDENT ID CHECK ---
            for sa in active_authors:
                if sa.get('category') == 'Student' and not sa.get('student_id'):
                    messages.error(request, "Submission Rejected: Student ID is mandatory.")
                    return render(request, 'marks/submit_paper.html', {'form': form, 'formset': formset, 'active_nav': 'submit'})

            # --- RULE 3: 100% CONTRIBUTION CHECK ---
            student_authors = [a for a in active_authors if a.get('category') == 'Student']
            student_total = sum(a.get('contribution_pct', 0) for a in student_authors)
            if student_total != REQUIRED_STUDENT_CONTRIBUTION_TOTAL:
                messages.error(request, f"Contribution must be 100% (Current: {student_total}%).")
                return render(request, 'marks/submit_paper.html', {'form': form, 'formset': formset, 'active_nav': 'submit'})

            # --- RULE 4: NO DUPLICATE AUTHORS ---
            names_list = [a.get('name').strip().lower() for a in active_authors if a.get('name')]
            if len(names_list) != len(set(names_list)):
                messages.error(request, "Duplicate author entries found.")
                return render(request, 'marks/submit_paper.html', {'form': form, 'formset': formset, 'active_nav': 'submit'})

            # --- RULE 4: MAX 2 PAPERS PER SEMESTER ---
            for sa in student_authors:
                sid = sa.get('student_id')
                count = Author.objects.filter(student_id=sid, paper__semester=current_semester, category='Student').count()
                if count >= MAX_PAPERS_PER_STUDENT_PER_SEMESTER:
                    messages.error(request, f"Student {sid} has already submitted 2 papers for Semester {current_semester}.")
                    return render(request, 'marks/submit_paper.html', {'form': form, 'formset': formset, 'active_nav': 'submit'})

            # --- RULE 4: NO REUSE (DATABASE SAVE) ---
            try:
                paper = form.save()
                formset.instance = paper
                formset.save()
                messages.success(request, "Submission Successful")
                return redirect('student_report')
            except Exception:
                # This catches the unique_together constraint in models.py
                messages.error(request, "Error: This paper title and publication name already exist in our records.")
                return render(request, 'marks/submit_paper.html', {'form': form, 'formset': formset, 'active_nav': 'submit'})
        else:
            messages.error(request, "Please fill in all mandatory fields correctly.")
            
    else:
        form = PaperForm()
        formset = AuthorFormSet()
    
    return render(request, 'marks/submit_paper.html', {'form': form, 'formset': formset, 'active_nav': 'submit'})


def branch_report(request):
    branch_stats = reporting.build_branch_stats()
    return render(request, 'marks/branch_report.html', {'branch_stats': branch_stats, 'active_nav': 'branch'})


def student_report(request):
    report_data = reporting.build_student_report_data()
    return render(request, 'marks/student_report.html', {'report_data': report_data, 'active_nav': 'student'})


def branch_student_report(request):
    report_data = reporting.build_branch_student_report_data()
    return render(request, 'marks/branch_student_report.html', {'report_data': report_data, 'active_nav': 'branch_student'})


def landing_page(request):
    ctx = reporting.get_landing_counts()
    ctx['active_nav'] = 'landing'
    return render(request, 'marks/landing.html', ctx)
