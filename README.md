# Grace Marks Management System (GMMS)

**Team 16 · Amrita Vishwa Vidyapeetham**
A full-stack Django + MySQL web application that automates the awarding of academic *grace marks* to students based on the research papers they author, in strict compliance with the institute's policy rules.

---

## 1. Problem Statement (in plain English)

The university wants to reward students who contribute to research with a small number of "grace marks" added to their overall semester score. The amount of grace earned depends on:

1. **How much the student contributed** to a paper (a percentage),
2. **Whether the paper is real** (must list a Scopus proof, publication name, status, etc.), and
3. **Anti-abuse limits** (no double counting, no reusing old papers, no fabricated sole-authorship spam).

Manually checking these rules is slow and error-prone. GMMS solves it: authorised users submit each paper once with all its co-authors, and the system applies every business rule, persists the data, and produces three live analytic reports for the academic office.

### Business Rules Implemented (the official spec, end-to-end)

| Rule | Description | Enforced where |
| ---- | ----------- | -------------- |
| **R1** | Capture full paper metadata: title, publication name, category (Journal / Conference), publication date, status (Published / Accepted / Presented), Scopus proof, semester. | `Paper` model + `PaperForm` |
| **R2** | Capture every author: name, category (Student / Faculty / External), branch, ID (for Student/Faculty), contribution %. | `Author` model + `AuthorForm` + inline formset |
| **R3** | The contributions of all *student* authors on one paper must sum to **exactly 100 %**. | Live JS counter + server-side check in `submit_paper` view |
| **R4a** | A student may appear on at most **2 papers per semester**. | DB count query before save |
| **R4b** | A paper title + publication pair cannot be reused. | `unique_together = ('title', 'publication_name')` on the `Paper` table |
| **R4c** | The same author name cannot appear twice on the same paper. | Case-insensitive set comparison in the view |
| **R4d** | Mandatory fields for student authors: `student_id` and `contribution_pct`. | `AuthorForm.clean()` + view guard |
| **R5** | `grace_marks = contribution_pct × 10 / 100` per student-author row. **Spec example:** 40 % → 4 marks. | `Author.grace_marks` model property + `GRACE_MARKS_FACTOR` constant |
| **R6A** | Per-student report: every paper they're on, the % they contributed, and total grace earned across the registry. | `reporting.build_student_report_data()` |
| **R6B** | Per-branch report: distinct papers per department, split into Journal vs Conference. | `reporting.build_branch_stats()` |
| **R6C** | Per-branch performance: each student's total grace + the branch-level aggregate, ranked highest first. | `reporting.build_branch_student_report_data()` |

Each rule has at least one matching unit test in `marks/tests.py` (see §11).

---

## 2. Tech Stack

| Layer | Choice | Reason |
| ----- | ------ | ------ |
| Language | **Python 3.11** | Native Django support, mature ecosystem |
| Web framework | **Django 5.2.13** | Batteries-included: ORM, forms, formsets, templates, admin, migrations, testing |
| Database | **MySQL 8** | Relational store, ACID, easy to demo via Workbench |
| DB driver | **PyMySQL** (configured to mimic `MySQLdb`) | Works on Windows without compiling C extensions |
| Frontend | **Pure HTML5 + CSS3 + vanilla JS (ES6+)** | Zero npm / build pipeline. Loads instantly. Easy to reason about for a viva. |
| Templating | **Django Template Language** with template inheritance | One `base.html`, every page extends it |
| Config | **`python-dotenv`** (optional, available) | Local secrets without committing them |
| Testing | **`django.test.TestCase` + `Client`** | 15 tests covering models, aggregations, views, frontend-backend parity, seed data |

There is **no** React / Vue / Bootstrap / Tailwind / jQuery. Everything visual is hand-rolled CSS in the templates.

---

## 3. High-Level Architecture

```text
                    ┌──────────────────────────────────────────────┐
                    │                Browser (Client)              │
                    │  HTML + CSS + vanilla JS (formset, toasts,   │
                    │  live contribution counter, category logic)  │
                    └───────────────┬──────────────────────────────┘
                                    │  HTTP (form-encoded POSTs, GETs)
                                    ▼
   ┌──────────────────────────────────────────────────────────────────────┐
   │                       Django (grace_marks_system)                    │
   │                                                                      │
   │  urls.py ─► views.py ─► forms.py ─► models.py ─► MySQL (gracemark)   │
   │                │                                                     │
   │                └──► reporting.py ──► aggregated dashboards           │
   │                └──► constants.py ──► policy thresholds               │
   │                └──► templates/marks/ ──► HTML rendered with context  │
   │                                                                      │
   │  Cross-cutting: Django messages framework → global toast in base.html│
   └──────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                            ┌───────────────┐
                            │  MySQL 8.x    │
                            │  - marks_paper│
                            │  - marks_author│
                            └───────────────┘
```

### Request lifecycle for a paper submission

1. User opens `/submit/`. The view renders an empty `PaperForm` and a single-row `AuthorFormSet`.
2. JavaScript on the page lets the user **add / remove author rows** dynamically and shows a **live "student contribution = X %" badge** that turns green only when the total hits 100 %.
3. On submit, the browser POSTs **one form per author + the paper form**. Django parses both via the `PaperForm` and the inline `AuthorFormSet`.
4. `submit_paper` view runs the **rule pipeline** in order: (R4d) student id → (R3) 100 % sum → (R4c) duplicate names → (R4a) 2-papers-per-semester DB check → (R4b) unique paper save (caught at IntegrityError).
5. On success the view calls `messages.success(request, "Submission Successful")` and redirects to `/report/students/`. The base template's global toast block picks up the message and displays it as a green slide-in notification that auto-dismisses.
6. If any rule fails, `messages.error(...)` is set and the form is re-rendered with the user's input intact + an inline error toast.

---

## 4. Repository Layout

```text
Team 16- Grace Marks Management System/
├── grace_marks_system/                  # Django project (config, not code)
│   ├── settings.py                      # MySQL DB, INSTALLED_APPS, middleware
│   ├── urls.py                          # Top-level routing → marks app
│   ├── wsgi.py / asgi.py                # Server gateways
│
├── marks/                               # The single Django app: all business logic
│   ├── models.py                        # Paper, Author models + grace_marks property
│   ├── forms.py                         # PaperForm, AuthorForm, AuthorFormSet (inline)
│   ├── views.py                         # 5 views: landing, submit, 3 report views
│   ├── reporting.py                     # Centralised aggregation queries (Rules 6A-C)
│   ├── constants.py                     # GRACE_MARKS_FACTOR, MAX_PAPERS_PER_STUDENT_PER_SEMESTER, …
│   ├── tests.py                         # 15 unit + integration tests
│   ├── admin.py                         # Registers Paper, Author with Django admin
│   ├── apps.py                          # AppConfig
│   ├── migrations/0001_initial.py       # DB schema migration
│   ├── management/commands/seed_demo.py # `python manage.py seed_demo` → 8 demo papers
│   └── templates/marks/
│       ├── base.html                    # Shared layout, toast system, navbar, footer
│       ├── landing.html                 # Home dashboard (paper count, student count)
│       ├── submit_paper.html            # Dynamic submission form
│       ├── student_report.html          # Rule 6A — per student
│       ├── branch_report.html           # Rule 6B — per branch (J vs C split)
│       └── branch_student_report.html   # Rule 6C — branch-wise performance
│
├── manage.py                            # Django CLI utility
├── requirements.txt                     # Django, PyMySQL, python-dotenv
└── README.md                            # This file
```

The app is deliberately **single-app, no microservices**. Everything related to "marks" lives in one place so a viva examiner can read it linearly.

---

## 5. Database Schema (full, with every key and index)

The application owns **two domain tables** in the `gracemark` MySQL database, related one-to-many: one `Paper` has many `Author` rows. (Django adds its own infrastructure tables — see §5.5.)

### 5.1. Entity-Relationship Diagram

```text
       ┌─────────────────────────────────────────────────┐
       │                  marks_paper                    │
       │─────────────────────────────────────────────────│
       │ PK  id                BIGINT AUTO_INCREMENT     │
       │     title             VARCHAR(255)  NOT NULL    │
       │     publication_name  VARCHAR(255)  NOT NULL    │
       │     category          VARCHAR(20)   NOT NULL    │
       │     pub_date          DATE          NOT NULL    │
       │     status            VARCHAR(20)   NOT NULL    │
       │     scopus_proof      VARCHAR(255)  NOT NULL    │
       │     semester          VARCHAR(20)   NOT NULL    │
       │ UK  (title, publication_name)                   │   ← Rule 4b
       └─────────────────────────────────────────────────┘
                        ▲   1
                        │
                        │   has many
                        │
                        │   ∞
       ┌─────────────────────────────────────────────────┐
       │                 marks_author                    │
       │─────────────────────────────────────────────────│
       │ PK  id                BIGINT AUTO_INCREMENT     │
       │ FK  paper_id          BIGINT NOT NULL  → marks_paper(id) │
       │     name              VARCHAR(100)  NOT NULL    │
       │     category          VARCHAR(20)   NOT NULL    │   ← Student / Faculty / External
       │     branch            VARCHAR(50)   NOT NULL    │
       │     student_id        VARCHAR(50)   NULL        │   ← stores Student ID or Faculty ID
       │     contribution_pct  INT           NOT NULL    │   ← Rule 5 input (0–100)
       └─────────────────────────────────────────────────┘
```

### 5.2. Exact `CREATE TABLE` SQL (as Django emits it for MySQL/InnoDB)

This is the verbatim output of `python manage.py sqlmigrate marks 0001`. It's what hits the `gracemark` schema when you run `migrate`.

```sql
-- Create model Paper -----------------------------------------------------
CREATE TABLE `marks_paper` (
    `id`               BIGINT AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `title`            VARCHAR(255) NOT NULL,
    `category`         VARCHAR(20)  NOT NULL,
    `publication_name` VARCHAR(255) NOT NULL,
    `pub_date`         DATE         NOT NULL,
    `status`           VARCHAR(20)  NOT NULL,
    `scopus_proof`     VARCHAR(255) NOT NULL,
    `semester`         VARCHAR(20)  NOT NULL
);

-- Create model Author ----------------------------------------------------
CREATE TABLE `marks_author` (
    `id`               BIGINT AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `name`             VARCHAR(100) NOT NULL,
    `category`         VARCHAR(20)  NOT NULL,
    `branch`           VARCHAR(50)  NOT NULL,
    `student_id`       VARCHAR(50)  NULL,
    `contribution_pct` INTEGER      NOT NULL,
    `paper_id`         BIGINT       NOT NULL
);

-- Composite unique key — implements Rule 4b (no paper reuse) -------------
ALTER TABLE `marks_paper`
    ADD CONSTRAINT `marks_paper_title_publication_name_de045b16_uniq`
    UNIQUE (`title`, `publication_name`);

-- Foreign key — one Paper, many Authors ----------------------------------
ALTER TABLE `marks_author`
    ADD CONSTRAINT `marks_author_paper_id_d4b01a45_fk_marks_paper_id`
    FOREIGN KEY (`paper_id`) REFERENCES `marks_paper` (`id`);
```

InnoDB defaults apply: `ENGINE=InnoDB`, `CHARSET=utf8mb4`, `COLLATE=utf8mb4_unicode_ci`.

### 5.3. Field-by-field reference

#### `marks_paper`

| Column | MySQL type | Null | Default | Key | Choices / Notes |
| ------ | ---------- | ---- | ------- | --- | --------------- |
| `id` | `BIGINT` | NO | AUTO_INCREMENT | **PK** | Surrogate key; comes from Django's `BigAutoField` (set in `settings.DEFAULT_AUTO_FIELD`). |
| `title` | `VARCHAR(255)` | NO | — | part of UK | Paper title. |
| `publication_name` | `VARCHAR(255)` | NO | — | part of UK | Conference / journal name. |
| `category` | `VARCHAR(20)` | NO | — | — | Enforced choices: `Conference`, `Journal`. |
| `pub_date` | `DATE` | NO | — | — | Date of publication or presentation. |
| `status` | `VARCHAR(20)` | NO | — | — | Enforced choices: `Accepted`, `Presented`, `Published`. |
| `scopus_proof` | `VARCHAR(255)` | NO | — | — | URL or local filename of the Scopus proof. |
| `semester` | `VARCHAR(20)` | NO | — | — | e.g. `Spring 2026`, `Fall 2025`. |

#### `marks_author`

| Column | MySQL type | Null | Default | Key | Choices / Notes |
| ------ | ---------- | ---- | ------- | --- | --------------- |
| `id` | `BIGINT` | NO | AUTO_INCREMENT | **PK** | Surrogate key. |
| `paper_id` | `BIGINT` | NO | — | **FK** → `marks_paper(id)` | One-to-many parent. |
| `name` | `VARCHAR(100)` | NO | — | — | Author name. |
| `category` | `VARCHAR(20)` | NO | — | — | Enforced choices: `Student`, `Faculty`, `External`. |
| `branch` | `VARCHAR(50)` | NO | — | — | Academic branch / department (e.g. `CSE`). |
| `student_id` | `VARCHAR(50)` | YES | `NULL` | — | Student ID *or* Faculty ID. The form relabels the field at runtime. All reports filter by `category='Student'`, so faculty IDs never bleed into student counts. |
| `contribution_pct` | `INT` | NO | `0` | — | Integer 0–100. Used in Rule 5: `marks = contribution_pct × 0.10`. |

### 5.4. Keys, constraints and indexes (live, from `SHOW INDEX`)

| Table | Index name | Type | Columns | Cardinality* | Backs | Why it exists |
| ----- | ---------- | ---- | ------- | ----------- | ----- | -------------- |
| `marks_paper` | `PRIMARY` | UNIQUE B-tree | `id` | rows | Primary key | Row identity |
| `marks_paper` | `marks_paper_title_publication_name_de045b16_uniq` | UNIQUE B-tree | `title`, `publication_name` | rows | `unique_together` | **Rule 4b** — no paper can be submitted twice with the same title + publication |
| `marks_author` | `PRIMARY` | UNIQUE B-tree | `id` | rows | Primary key | Row identity |
| `marks_author` | `marks_author_paper_id_d4b01a45_fk_marks_paper_id` | Non-unique B-tree | `paper_id` | rows | Foreign key | MySQL/InnoDB always indexes a referencing FK column for join + cascade-check performance |

\* "Cardinality" here is approximate; MySQL updates it lazily on `ANALYZE TABLE`.

#### Constraint summary

- **Primary keys.** Both tables use `BIGINT AUTO_INCREMENT` surrogate PKs. Set globally by `DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'` in `settings.py`.
- **Foreign keys.** `marks_author.paper_id` references `marks_paper(id)`. The Python model declares `on_delete=models.CASCADE`, so deleting a paper deletes all of its authors. (MySQL DDL doesn't carry the CASCADE clause inline because Django enforces it via the ORM, not via DB-level `ON DELETE CASCADE`.)
- **Unique constraint.** Composite: `UNIQUE(title, publication_name)`. Any `INSERT` that would duplicate this pair raises `IntegrityError`, which `submit_paper` catches and surfaces as a user-friendly toast (`"This paper title and publication name already exist..."`). This is the **last line of defence for Rule 4b**, even if all earlier checks somehow get bypassed.
- **Nullability.**
  - `student_id` is the only nullable column — Faculty/External rows may legitimately leave it blank, and the seed command writes `''` (empty string) rather than `NULL` for empty cases.
  - Every other column is `NOT NULL` to keep the data model strict.
- **Choices.** `category` and `status` columns are enforced **at the application layer** by Django's `choices=...`. (MySQL doesn't have a native `ENUM` constraint here; we rely on Django's form validation + admin enforcement.)
- **Charset / collation.** Inherited from the database — `utf8mb4 / utf8mb4_unicode_ci` — so paper titles support full Unicode (necessary for non-ASCII publication names).

### 5.5. Auxiliary tables created by `python manage.py migrate`

Django ships with a few framework apps that also create tables when you migrate. They're not part of GMMS's domain logic but exist in the same `gracemark` database:

| Table | App | Used for |
| ----- | --- | -------- |
| `auth_user`, `auth_group`, `auth_permission`, `auth_user_groups`, `auth_user_user_permissions`, `auth_group_permissions` | `django.contrib.auth` | User accounts (used only by `/admin/` superuser) |
| `django_admin_log` | `django.contrib.admin` | Action history in the admin UI |
| `django_content_type` | `django.contrib.contenttypes` | Generic FK plumbing for the admin |
| `django_session` | `django.contrib.sessions` | Session storage (admin login cookie) |
| `django_migrations` | core | Tracks which migrations have been applied |

These exist because `INSTALLED_APPS` in `settings.py` includes `django.contrib.admin`, `auth`, `contenttypes`, `sessions`, `messages`, `staticfiles`. None of them are touched by GMMS code paths — they're only there so the Django admin (`/admin/`) and the messages framework keep working.

### 5.6. Why one `student_id` column for both Student and Faculty IDs?

Every report query (`reporting.py`, `views.py`) is already scoped with `.filter(category="Student")`. Reusing the column avoids a schema migration while still satisfying the UI requirement that Faculty rows carry a Faculty ID. The `student_id` column therefore plays a polymorphic role at the application layer, but stays a plain nullable `VARCHAR(50)` at the database layer.

---

## 6. Module-by-Module Walk-through (for the viva)

### `marks/models.py`
- **`Paper`** holds the paper metadata + the `unique_together` for Rule 4b.
- **`Author`** holds one row per contributor. The `grace_marks` `@property` is the **single canonical implementation of Rule 5** — every report and every UI screen reads from it. Formula:
  ```python
  return (self.contribution_pct * GRACE_MARKS_MULTIPLIER) / 100
  ```
  With `GRACE_MARKS_MULTIPLIER = 10`, this gives the spec's "40 % → 4 marks".

### `marks/constants.py`
Centralised policy numbers so they aren't sprinkled as magic numbers across views/templates:
- `GRACE_MARKS_FACTOR = 0.1` (Rule 5)
- `MAX_PAPERS_PER_STUDENT_PER_SEMESTER = 2` (Rule 4a)
- `REQUIRED_STUDENT_CONTRIBUTION_TOTAL = 100` (Rule 3)

### `marks/forms.py`
- `PaperForm` is a `ModelForm` with explicit `labels` and `help_texts` (so the UI is self-explanatory and Django's `aria-describedby` accessibility links work).
- `AuthorForm` adds a `clean()` method that mandates `student_id` + `contribution_pct` whenever `category == 'Student'`, and bounds the percentage between 0 and 100 (Rule 4d).
- `AuthorFormSet = inlineformset_factory(Paper, Author, form=AuthorForm, extra=0, can_delete=True)` — this is what makes the "add/remove authors dynamically" feature work cleanly server-side.

### `marks/views.py`
Five views, all public (no auth wall):

| URL | View | Template |
| --- | ---- | -------- |
| `/` | `landing_page` | `landing.html` |
| `/submit/` | `submit_paper` | `submit_paper.html` |
| `/report/students/` | `student_report` | `student_report.html` |
| `/report/branches/` | `branch_report` | `branch_report.html` |
| `/report/branch-students/` | `branch_student_report` | `branch_student_report.html` |

`submit_paper` is the only view that mutates state. Its rule pipeline is:

```python
# 1. Form & formset are syntactically valid
# 2. Each Student row carries student_id           (Rule 4d)
# 3. Sum of student contributions == 100           (Rule 3)
# 4. No duplicate author names on this paper       (Rule 4c)
# 5. Each student has ≤ 2 papers this semester     (Rule 4a, DB query)
# 6. Save → may raise IntegrityError on (title, publication_name)  (Rule 4b)
# 7. messages.success("Submission Successful") → redirect → toast
```

### `marks/reporting.py`
Single source of truth for **all** dashboard numbers. Every report view calls a function here; templates only render the result. This is what makes the **frontend-backend parity tests** trustworthy — the UI literally cannot disagree with the backend because there's only one path.

| Function | Returns |
| -------- | ------- |
| `student_author_queryset()` | All `category='Student'` rows with non-empty `student_id` |
| `get_landing_counts()` | `{total_papers, total_students}` for `/` |
| `build_student_report_data()` | Rule 6A: per-student rows with paper history & total grace |
| `build_branch_stats()` | Rule 6B: per-branch counts (Journal vs Conference, distinct papers) |
| `build_branch_student_report_data()` | Rule 6C: per-branch performance with branch-level aggregate |

### `marks/templates/`
- `base.html` is the only template that defines `<html>`, `<head>`, navbar, footer, the global toast notification system, and a single `<style>` block of shared CSS. Every other template extends it.
- Each child template wraps **its own** CSS in a `<style>...</style>` block emitted via `{% block extra_css %}` (this avoids putting Django template tags inside a `<style>` element, which is invalid CSS).
- The submission page has additional vanilla JS for:
  - Adding / removing author rows via the `<template id="empty-form">` element (`<template>` content is **inert** so it doesn't get submitted),
  - A live "student contribution total" badge,
  - **Category-aware fields**: when *Student* is selected the row shows Student ID + Contribution %; when *Faculty* is selected it shows just an ID box (relabelled "Faculty ID"); for *External* both vanish.

### `marks/management/commands/seed_demo.py`
`python manage.py seed_demo --clear` populates 8 realistic papers (Spring 2026 + Fall 2025), 16 author rows across CSE / ECE / MECH / EEE, mixed Student / Faculty / External authors. Always Rule-3-compliant (student totals = 100 % per paper). Used both for live demos and by the test suite (`SeedDemoDataTests`) to assert the seed itself is internally consistent.

---

## 7. Frontend Highlights

| Feature | How it works |
| ------- | ------------ |
| Sticky top navbar with active-link highlighting | `active_nav` context variable + CSS `.nav-link.active` rule |
| Live student-contribution counter | `calculateTotal()` runs on every `input` event in the form; class flips between `.bad` (red) and `.good` (green) |
| Dynamic author rows | The empty-form `<template>` element is cloned via `innerHTML.replace(/__prefix__/g, count)` and inserted; `TOTAL_FORMS` updated accordingly |
| Category-aware visibility | `applyCategoryVisibility(row)` toggles wrappers for ID + Contribution %, swaps the ID label between "Student ID" and "Faculty ID", clears values when hidden so the form still validates |
| Global toast notifications | `base.html` renders `{% if messages %}` into a fixed top-right stack; CSS animations (`@keyframes toast-in/out`); JS auto-dismisses after 4.5 s (success) or 7 s (error); each toast has a manual close button |
| Inline help text + accessibility | Every `<label>` is wired with `for="id_field"`; every help text renders inside `<small id="id_field_helptext">`, matching the `aria-describedby` Django auto-emits |

The result: the whole UI is **one HTTP page per route**, no client-side router, no AJAX. Easy to reason about; trivial to debug from `view-source:`.

---

## 8. Setup & Installation

> Tested on Windows 11 + Python 3.11 + MySQL Workbench 8.x. Linux/macOS works the same way; just translate the shell snippets.

### 8.1. Prerequisites

- **Python 3.11** (`python --version`)
- **MySQL Server 8** running locally on port `3306`
- **MySQL Workbench** (optional, for visualising data)

### 8.2. Clone & enter

```powershell
cd "D:\OneDrive_2026-05-10\Team 16- Grace Marks Management System"
```

### 8.3. Python dependencies

```powershell
pip install -r requirements.txt
```

`requirements.txt` pulls in:
- `Django` (5.2.x)
- `PyMySQL`
- `python-dotenv`

### 8.4. Create the MySQL database

In MySQL Workbench (or any SQL client):

```sql
CREATE DATABASE gracemark CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

The credentials Django expects live in `grace_marks_system/settings.py`:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'gracemark',
        'USER': 'root',
        'PASSWORD': 'admin123',     # ← change here if your local root password differs
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```

### 8.5. Apply migrations

```powershell
python manage.py migrate
```

This creates the `marks_paper`, `marks_author`, plus Django's own internal tables (`auth_*`, `django_*`).

### 8.6. (Optional) Seed demo data

```powershell
python manage.py seed_demo --clear
```

→ "Demo data ready: 8 papers, 16 author rows."

### 8.7. Run the dev server

```powershell
python manage.py runserver 127.0.0.1:8000
```

Open `http://127.0.0.1:8000/`.

---

## 9. Running the Test Suite

```powershell
python manage.py test marks --verbosity=2
```

Expected: **15 tests, all passing, ≈1 s.**

Test classes (`marks/tests.py`):

| Class | Coverage |
| ----- | -------- |
| `GraceMarksModelTests` | Rule 5 formula on the model |
| `ReportingAggregationTests` | Rules 6A-C: landing counts, student totals, branch splits, branch performance — math validated against a hand-built fixture |
| `ProblemStatementRuleTests` | Locks the spec: 40 % → 4 marks, 2-papers-per-semester constant, IntegrityError on duplicate (title, publication) |
| `PublicViewSmokeTests` | All 5 routes return HTTP 200 without authentication |
| `FrontendBackendParityTests` | Every page is rendered and scraped to assert that the visible numbers are byte-for-byte identical to what `reporting.*` computes — guarantees the UI cannot lie |
| `SeedDemoDataTests` | The shipped `seed_demo` command must produce data where every paper's student contributions sum to 100 % and no student exceeds 2 papers per semester |

### Why the parity tests matter

In a viva you'll be asked: *"How do you know the dashboard isn't hardcoded?"* The parity tests answer that question deterministically: they call `reporting.get_landing_counts()` and then assert `f">{counts['total_papers']}<"` appears in the rendered HTML. If anyone ever hardcodes a number in the template, that test fails immediately.

---

## 10. Key Design Decisions (good viva talking points)

1. **One canonical formula for grace marks.** Rule 5 lives in *exactly one place* — `Author.grace_marks`. Every view, every template, every test reads from there.
2. **Reporting layer separated from views.** `views.py` is thin (HTTP plumbing); `reporting.py` is the analytics brain. This makes it trivially testable in isolation.
3. **Rule pipeline order matters.** Cheaper checks first (in-memory student-id check, sum check, duplicate-name check), DB queries last, and the `IntegrityError` is the final safety net for Rule 4b.
4. **Template-of-truth for cloning.** The `<template id="empty-form">` element is HTML5's intended mechanism for inert templates — its descendants do **not** get submitted, which fixes the legacy `<div id="empty-form" style="display:none">` bug where ghost `__prefix__` inputs leaked into the POST body.
5. **No auth wall.** The login system was deliberately removed (academic office runs this on a controlled LAN). All five views are public.
6. **Pure CSS, no framework.** Avoids `npm install` mass and keeps the build pipeline at exactly zero steps. Important for a single-evening demo.
7. **Tests written *with* features, not after.** Every rule has a test that would catch a regression. Together they form the contract between the spec and the code.

---

## 11. URL Map (cheat sheet)

| URL | Method | What it does |
| --- | ------ | ------------ |
| `/` | GET | Landing dashboard (paper + student counts) |
| `/submit/` | GET / POST | Render / process new paper submission |
| `/report/students/` | GET | Rule 6A — per student |
| `/report/branches/` | GET | Rule 6B — per branch |
| `/report/branch-students/` | GET | Rule 6C — branch performance |
| `/admin/` | GET | Django admin (superuser only — create with `python manage.py createsuperuser`) |

---

## 12. Compliance Checklist (1-to-1 with the official problem brief)

- [x] **R1** Paper metadata captured in full (`PaperForm` + `Paper` model)
- [x] **R2** Author breakdown captured per paper (`AuthorForm` + `AuthorFormSet`)
- [x] **R3** Student contribution must total 100 % (live JS + server-side check)
- [x] **R4a** ≤ 2 papers per student per semester (DB count query)
- [x] **R4b** No reuse of (title + publication) (`unique_together`)
- [x] **R4c** No duplicate author names per paper (set comparison)
- [x] **R4d** Mandatory student fields (`AuthorForm.clean` + view guard)
- [x] **R5** `grace_marks = (contribution_pct × 10) / 100` (`Author.grace_marks`)
- [x] **R6A** Student registry report
- [x] **R6B** Branch publication analysis (Journal vs Conference)
- [x] **R6C** Branch-wise student performance with aggregate
- [x] All 15 tests passing

---

## 13. Future Enhancements

- Hard-require Faculty ID on the backend (currently optional, asked for in the UI only).
- Add CSV / PDF export buttons on each report.
- Add a per-semester filter on the reports.
- Replace the seed command with a UI bulk-import (CSV upload).
- Re-introduce optional auth via Django's session framework if the deployment ever leaves the LAN.

---

## 14. Team

**Team 16 · Amrita Vishwa Vidyapeetham**
Grace Marks Management System — academic-year project, viva-ready demo build.
