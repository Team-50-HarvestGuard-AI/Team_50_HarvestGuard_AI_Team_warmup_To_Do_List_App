# Team 50: HarvestGuard AI Taskflow — Django To-Do App

A responsive, server-rendered to-do app with accounts, private lists, live progress bars, dark mode and a lot of small interactive touches.

## Features
**Core:** sign up / log in / log out (persistent sessions), private lists, tasks (add, edit, tick / untick, delete), per-list open counts. Every query is scoped to the logged-in user, so other users' data returns 404.

- **Progress bars everywhere:** an overall bar on the dashboard, a live bar on every list card, and a big animated bar on each list that updates the moment you tick a task. Friendly messages change as you go ("Nice start…", "Almost there…").
- **Dark mode:** toggle in the header or press `D`. It remembers your choice and follows your system setting the first time.
- **Priority + due dates:** High / Medium / Low labels, "Today" and "Overdue" highlights, and a **Needs attention** panel on the dashboard.
- **Drag-and-drop reordering** (mouse, touch, or the up/down arrow keys on a task's handle). The order is saved.
- **Instant ticking and deleting** without page reloads (falls back to normal page loads if JavaScript fails).
- **Confetti** when you finish every task in a list.
- **Search, sort (my order / due date / priority / newest) and filters** (All / Open / Completed).
- **Add many tasks at once** (one per line), **Clear completed**, **Export list as CSV**.
- **List icons:** pick an emoji for each list.
- **Add sample tasks** button (and `seed_demo` command) that creates four ready-made lists with plenty of tasks.
- **Keyboard shortcuts:** `N` new task, `/` search, `D` dark mode.

<img width="1920" height="1080" alt="1" src="https://github.com/user-attachments/assets/ae546f38-9da3-4441-8f23-c55ef8d204e4" />
<img width="1920" height="1080" alt="2" src="https://github.com/user-attachments/assets/3a4ca69e-b2f2-4312-8f3d-c8a0ac020e8e" />
<img width="1920" height="1080" alt="3" src="https://github.com/user-attachments/assets/c3debde4-34c3-4d6e-82b3-a56d9767a3c0" />
<img width="1920" height="1080" alt="4" src="https://github.com/user-attachments/assets/653411ef-7bb3-4aae-983d-e3e8940d6f03" />
<img width="1920" height="1080" alt="5" src="https://github.com/user-attachments/assets/53ddbc43-7589-4b9d-917a-8cd97b41e3fc" />

## Stack
Python 3.10+, Django 5.2, SQLite, plain HTML / CSS / JavaScript (no build step).

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # Windows: copy .env.example .env  (optional locally)
python manage.py migrate
python manage.py seed_demo        # optional: demo / Demo-pass-2026 with sample lists
python manage.py runserver
```
Open http://127.0.0.1:8000/ (use `http://`, not `https://`, locally). Run the tests with `python manage.py test`.

## Deploy to PythonAnywhere
1. In a **Bash console**: upload or `git clone` the project to `/home/YOUR_USERNAME/taskflow_django`, then:
   ```bash
   cd ~/taskflow_django
   mkvirtualenv taskflow --python=python3.12     # use the same version as your web app
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py seed_demo                    # optional demo account
   ```
2. **Web tab → Add a new web app → Manual configuration.** Set:
   - Virtualenv: `/home/YOUR_USERNAME/.virtualenvs/taskflow`
   - Static files: URL `/static/` → `/home/YOUR_USERNAME/taskflow_django/staticfiles`
   - Switch **Force HTTPS** on.
3. Set your environment variables. **Option A (recommended): a `.env` file.** In the project folder run `cp .env.example .env`, then edit it with the Files tab or `nano .env`: set `DJANGO_SECRET_KEY` to a long random value, `DJANGO_DEBUG=False`, and your username in the two host lines. Then use this minimal **WSGI file**:
   ```python
   import os, sys
   path = '/home/YOUR_USERNAME/taskflow_django'
   if path not in sys.path:
       sys.path.insert(0, path)
   os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```
   **Option B: set them in the WSGI file instead:**
   ```python
   import os, sys
   path = '/home/YOUR_USERNAME/taskflow_django'
   if path not in sys.path:
       sys.path.insert(0, path)
   os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
   os.environ['DJANGO_SECRET_KEY'] = 'PASTE_A_LONG_RANDOM_KEY'
   os.environ['DJANGO_DEBUG'] = 'False'
   os.environ['DJANGO_ALLOWED_HOSTS'] = 'YOUR_USERNAME.pythonanywhere.com'
   os.environ['CSRF_TRUSTED_ORIGINS'] = 'https://YOUR_USERNAME.pythonanywhere.com'
   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```
   Generate a key with `python -c "import secrets; print(secrets.token_urlsafe(50))"`. Never commit it.
4. Click **Reload**. After updating code later: `git pull`, `migrate`, `collectstatic`, Reload.

## Environment variables
Copy `.env.example` to `.env` (it is git-ignored, so secrets never reach GitHub). Real environment variables override the file.

| Variable | Purpose | Default |
|---|---|---|
| `DJANGO_SECRET_KEY` | signing key; **required** when debug is off | dev key |
| `DJANGO_DEBUG` | `True` locally, `False` in production | `True` |
| `DJANGO_ALLOWED_HOSTS` | comma-separated domains | `127.0.0.1,localhost` |
| `CSRF_TRUSTED_ORIGINS` | your `https://` site URL(s) | empty |
| `DJANGO_SECURE_SSL_REDIRECT` | set `False` only to test production settings without HTTPS | `True` |

## Notes
- `DJANGO_DEBUG` defaults to `True` for easy local use. Always set it to `False` in production (the WSGI snippet above does).
- Free PythonAnywhere apps must be extended from the Web tab every few months.
- SQLite is fine for a demo; back up `db.sqlite3`.
- Not included: email verification, password reset by email, list sharing.
