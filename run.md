# Running GMMS on a Fresh Windows PC — Step-by-Step

This is the **complete copy-paste manual** for setting up the Grace Marks Management System on a brand-new Windows machine. Follow it top-to-bottom and you'll have the portal live at `http://127.0.0.1:8000/` in about 10 minutes.

> All commands below are **PowerShell** (the blue terminal Windows ships with). Open PowerShell from Start Menu → type "PowerShell" → press Enter.

---

## 0. What you're installing

| Component | Version (tested) | What it's for |
| --------- | ---------------- | ------------- |
| **Python** | 3.11.x | Runs Django |
| **pip** | bundled with Python | Installs Python packages |
| **MySQL Server** | 8.0+ | Stores papers + authors |
| **MySQL Workbench** *(optional)* | 8.0+ | GUI for poking at the DB |
| **Git** *(optional)* | any recent | Clone the repo from GitHub |

You don't need Node.js, npm, Docker, or anything else. The frontend is pure HTML/CSS/JS served by Django.

---

## 1. Install the Prerequisites

### 1.1. Install Python 3.11

1. Download the installer from <https://www.python.org/downloads/>.
2. **IMPORTANT: tick "Add Python to PATH"** on the first installer screen.
3. Click **Install Now**, wait for it to finish.
4. Open a new PowerShell window and verify:
   ```powershell
   python --version
   ```
   Should print `Python 3.11.x` (or 3.12.x — also fine). If it says "command not found", you forgot to tick "Add to PATH" — re-run the installer.

### 1.2. Install MySQL Server 8

1. Download **MySQL Installer for Windows** from <https://dev.mysql.com/downloads/installer/> (the bigger ~400 MB one labelled "Windows (x86, 32-bit), MSI Installer").
2. Run the installer.
3. Choose **Server only** (or "Developer Default" if you also want Workbench bundled — recommended for the viva).
4. Keep clicking *Next* through all the network/auth pages.
5. **You will be asked for a root password.** Type something memorable like `admin123` (this README assumes that). **Write it down.**
6. Leave the **port as 3306**.
7. Finish. The installer also starts the MySQL service for you.

#### Verify MySQL is running
Open *Services* (Win + R → type `services.msc` → Enter), find **MySQL80** in the list, its Status should say **Running**. If it says blank, right-click → **Start**.

### 1.3. (Optional but recommended) Install MySQL Workbench

If you didn't pick "Developer Default" above, install Workbench separately from <https://dev.mysql.com/downloads/workbench/>. It's a GUI to look at your tables — handy during the viva ("look, here's the row in `marks_paper`").

### 1.4. (Optional) Install Git

Only needed if you're cloning from a GitHub repo. Download from <https://git-scm.com/download/win>. Click through the installer with all defaults.

---

## 2. Get the Code

### Option A — Clone with Git
```powershell
cd $HOME\Documents
git clone <YOUR_REPO_URL> "Team 16- Grace Marks Management System"
cd "Team 16- Grace Marks Management System"
```

### Option B — Unzip
1. Extract the project archive to somewhere like `C:\Users\<YOU>\Documents\Team 16- Grace Marks Management System`.
2. Open PowerShell.
3. `cd` into that folder:
   ```powershell
   cd "C:\Users\<YOU>\Documents\Team 16- Grace Marks Management System"
   ```

#### Quick check
You should now be in a folder that contains `manage.py` and a `marks\` subfolder. Run:
```powershell
ls
```
If you don't see `manage.py`, you're in the wrong folder — `cd` until you do.

---

## 3. Create the MySQL Database

Open **MySQL Workbench**, connect as `root` (with the password you set in §1.2), and run this in a query tab:

```sql
CREATE DATABASE gracemark CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

That's it. **Do NOT create any tables manually** — Django will do that for you in §6.

#### Or, do it from the command line instead
```powershell
mysql -u root -p -e "CREATE DATABASE gracemark CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```
It'll prompt for your MySQL root password.

> If `mysql` isn't recognised, it's because MySQL's `bin\` folder isn't in PATH. Just use Workbench instead — same result.

---

## 4. Configure the Database Credentials

Open `grace_marks_system\settings.py` (use VS Code, Notepad, whatever) and find the `DATABASES` block near the bottom. By default it looks like this:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'gracemark',
        'USER': 'root',
        'PASSWORD': 'admin123',     # ← change to YOUR MySQL root password
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```

**If your MySQL root password is *not* `admin123`**, change the `PASSWORD` line. Save the file. Don't change anything else unless you ran MySQL on a non-default port/host.

---

## 5. Set Up the Python Virtual Environment

A **virtual environment** (venv) is an isolated Python install that lives inside the project folder. Anything you `pip install` while it's active goes only into that folder — your system Python stays clean. This is *the* standard way to run Django projects.

### 5.1. Why bother?

- Different projects can use different Django/PyMySQL versions without clashing.
- `pip install` doesn't ask for admin permission.
- You can delete the whole thing and start over by removing one folder.
- Reviewers / examiners who clone your repo know exactly which packages were pinned.

### 5.2. Create the venv

Make sure you're inside the project folder (the one with `manage.py`). Then:

```powershell
python -m venv .venv
```

This creates a hidden `.venv\` folder in your project root containing a private copy of Python + pip. **One-time step.** Don't repeat it unless you delete the folder first.

> **Don't commit `.venv\` to Git.** Add `.venv/` as a line in `.gitignore`. Most Python `.gitignore` templates already include this.

### 5.3. Activate the venv (PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
```

#### If PowerShell refuses with *"running scripts is disabled on this system"*
Run this once in PowerShell (it's a per-user permission), then re-run the activate command:
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```
Confirm with `Y` when prompted.

#### How do I know it worked?

Your prompt now starts with `(.venv)`, like:
```
(.venv) PS D:\...\Team 16- Grace Marks Management System>
```

Verify the active Python is the venv's, not the system one:
```powershell
where.exe python
```
The first path shown should be inside `...\.venv\Scripts\python.exe`. If it shows `C:\Program Files\Python311\python.exe` first, activation didn't take effect — try again.

> **Activate every new PowerShell window.** The activation lasts only inside the current terminal. If you close PowerShell and reopen it later, run `.\.venv\Scripts\Activate.ps1` again.

### 5.4. Install the project dependencies into the venv

With the venv active (the `(.venv)` prefix is showing):
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

This installs:
- **Django** (the web framework — version 5.2.x)
- **PyMySQL** (MySQL driver — pure Python, no compiler needed)
- **python-dotenv** (optional `.env` loader)

Verify:
```powershell
pip list
```
You should see `Django`, `PyMySQL`, `python-dotenv`, plus a handful of their dependencies (`asgiref`, `sqlparse`, `tzdata`, etc.).

### 5.5. Deactivate the venv (when you're done)

```powershell
deactivate
```
The `(.venv)` prefix disappears and your shell goes back to using the system Python. *(You don't need to do this between commands — only when you're closing the project for the day.)*

### 5.6. Delete and recreate (if anything gets weird)

If something goes wrong (mismatched packages, accidental edits inside `.venv`), nuke it and rebuild:

```powershell
deactivate                              # if currently active
Remove-Item -Recurse -Force .venv
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## 6. Apply Database Migrations

This step creates the actual tables (`marks_paper`, `marks_author`, plus Django's internal tables) inside the empty `gracemark` database you created in §3.

```powershell
python manage.py migrate
```

You should see a list of `Applying ... OK` lines and then the prompt returns. If you get a connection error here, it's almost always one of:
- MySQL service not running → start it (see §11.A).
- Wrong password in `settings.py` → fix it (§4).
- Wrong port / host → fix it (§4).

---

## 7. (Optional) Seed Demo Data

The app starts empty — fine, but for a viva demo, you want existing data so the dashboards have something to show. Run:

```powershell
python manage.py seed_demo --clear
```

This wipes any existing papers/authors and inserts **8 realistic papers + 16 author rows** across multiple semesters and branches. Always Rule-3-compliant (student totals = 100 % per paper).

#### Re-seed later
```powershell
python manage.py seed_demo --clear     # wipes + reinserts
python manage.py seed_demo             # only adds if DB is empty
```

---

## 8. (Optional) Create an Admin Superuser

The app itself **doesn't need login** (the auth wall has been removed). But if you want to use Django's `/admin/` panel to inspect / edit raw rows:

```powershell
python manage.py createsuperuser
```

Pick any username/password — e.g. `admin` / `admin123`. You'll then be able to log in at `http://127.0.0.1:8000/admin/`.

---

## 9. Run the Server

With the venv active:

```powershell
python manage.py runserver 127.0.0.1:8000
```

Output should end with something like:
```
Starting development server at http://127.0.0.1:8000/
Quit the server with CTRL-BREAK.
```

Open `http://127.0.0.1:8000/` in your browser. You should see the **Grace Marks Submission Portal** landing page with stat cards.

#### Want to access from another laptop on the same Wi-Fi?
```powershell
python manage.py runserver 0.0.0.0:8000
```
Then on the other machine, open `http://<your-PC's-LAN-IP>:8000/`.
- Find your LAN IP: run `ipconfig` and look at the `IPv4 Address` for your active adapter (something like `192.168.1.42`).
- Windows Firewall may pop up the first time — allow access on **Private networks**.

#### Stop the server
Press **Ctrl + C** in the PowerShell window where it's running. (On Windows it sometimes complains "Use Ctrl+Break"; either works.)

---

## 10. Run the Tests

```powershell
python manage.py test marks --verbosity=2
```

Expected: **`Ran 15 tests in ~1s`** — all passing. If any fail, something's wrong with your local DB / settings.

---

## 11. Troubleshooting (Windows-specific)

### A. MySQL service isn't running
Win + R → `services.msc` → find **MySQL80** → right-click → **Start**.

### B. `Access denied for user 'root'@'localhost'`
Wrong password in `settings.py`. Open `grace_marks_system\settings.py` and put the same password you set during MySQL install. Save and re-run §6.

### C. `Unknown database 'gracemark'`
You skipped §3. Run the `CREATE DATABASE` statement in Workbench.

### D. `Port 8000 already in use`
Something else is on port 8000. Either pick a different port:
```powershell
python manage.py runserver 127.0.0.1:8001
```
Or kill the process holding 8000 — find its PID:
```powershell
Get-NetTCPConnection -LocalPort 8000 | Select-Object OwningProcess
Stop-Process -Id <PID_HERE> -Force
```
Or just kill all stale Python `runserver`s:
```powershell
Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
  Where-Object { $_.CommandLine -like '*runserver*' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

### E. `ModuleNotFoundError: No module named 'django'`
Your venv isn't active **or** you skipped `pip install -r requirements.txt`. Re-do §5.3 then §5.4.

### F. PowerShell says *"running scripts is disabled on this system"*
Run once:
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```
Confirm with `Y`. Now activation works.

### G. PowerShell doesn't like `&&`
Windows PowerShell (the blue one, version 5) doesn't accept Bash-style `cmd1 && cmd2`. Either:
- Run them on separate lines, or
- Use `;` to chain (but `;` doesn't stop on error — be careful).

PowerShell 7 (`pwsh`) does support `&&` if you upgrade.

### H. `(.venv)` prefix doesn't show after activation
You probably ran the wrong activate script. Make sure you used:
```powershell
.\.venv\Scripts\Activate.ps1
```
**not** `activate.bat` (that's for cmd.exe, not PowerShell).

### I. `cryptography` errors on first migrate (rare)
If MySQL 8's `caching_sha2_password` plugin trips the driver, install:
```powershell
pip install cryptography
```

### J. Want to start over from scratch
```powershell
deactivate
Remove-Item -Recurse -Force .venv
mysql -u root -p -e "DROP DATABASE gracemark; CREATE DATABASE gracemark CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```
Then redo §5 onwards.

---

## 12. Quick Reference (TL;DR — daily flow)

After the one-time setup (§1 → §6), every day you only run two commands:

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py runserver 127.0.0.1:8000
```

Open <http://127.0.0.1:8000/>, demo it, **Ctrl + C** to stop. Done.

---

## 13. Full Command Cheat Sheet (Windows / PowerShell)

```powershell
# === ONE-TIME SETUP (new machine) ===

# 1. Create the DB (Workbench or this CLI command)
mysql -u root -p -e "CREATE DATABASE gracemark CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 2. cd into the project folder
cd "C:\Users\<YOU>\Documents\Team 16- Grace Marks Management System"

# 3. Allow PowerShell to run venv activation (one-time, per user)
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned

# 4. Create the venv
python -m venv .venv

# 5. Activate it
.\.venv\Scripts\Activate.ps1

# 6. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 7. Edit grace_marks_system\settings.py → set DATABASES['default']['PASSWORD']

# 8. Apply migrations
python manage.py migrate

# 9. (optional) Seed demo data
python manage.py seed_demo --clear

# 10. (optional) Create an admin
python manage.py createsuperuser


# === DAILY USE ===

.\.venv\Scripts\Activate.ps1
python manage.py runserver 127.0.0.1:8000     # local only
python manage.py runserver 0.0.0.0:8000       # LAN-accessible
python manage.py test marks --verbosity=2     # run all tests
python manage.py shell                        # interactive Python with Django loaded
python manage.py sqlmigrate marks 0001        # show DDL Django will emit
deactivate                                    # leave the venv when done
```

That's everything. If a teammate / examiner can read this file, they can run the project themselves on any Windows machine.
