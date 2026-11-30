import hashlib
import hmac
import os
import secrets
import sqlite3
from datetime import datetime

DB_FILE = os.environ.get("SPRINT_DB", os.path.join(os.path.dirname(__file__), "..", "sprintplanner.db"))


def run(sql, params=()):
    db = sqlite3.connect(DB_FILE)
    cursor = db.execute(sql, params)
    db.commit()
    new_id = cursor.lastrowid
    db.close()
    return new_id


def query(sql, params=()):
    db = sqlite3.connect(DB_FILE)
    db.row_factory = sqlite3.Row
    rows = db.execute(sql, params).fetchall()
    db.close()
    return rows


def add_column_if_missing(table, column, definition):
    names = [row["name"] for row in query("PRAGMA table_info(" + table + ")")]
    if column not in names:
        run("ALTER TABLE " + table + " ADD COLUMN " + column + " " + definition)


def setup_database():
    run("CREATE TABLE IF NOT EXISTS organizations (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, "
        "kind TEXT, invite_code TEXT UNIQUE, created_at TEXT)")
    run("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, "
        "email TEXT UNIQUE, salt TEXT, password_hash TEXT, team_role TEXT, org_id INTEGER, "
        "is_admin INTEGER, created_at TEXT)")
    run("CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY AUTOINCREMENT, org_id INTEGER, "
        "name TEXT, dataset_project TEXT, hours_per_point REAL, hours_per_week REAL, created_at TEXT)")
    run("CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER, "
        "title TEXT, description TEXT, points REAL, assignee_id INTEGER, status TEXT, "
        "started_at TEXT, finished_at TEXT, actual_hours REAL)")
    run("CREATE TABLE IF NOT EXISTS sprints (id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER, "
        "name TEXT, start_date TEXT, end_date TEXT, status TEXT, created_at TEXT)")
    add_column_if_missing("tasks", "priority", "TEXT DEFAULT 'Medium'")
    add_column_if_missing("tasks", "due_date", "TEXT")
    add_column_if_missing("tasks", "sprint_id", "INTEGER")
    add_column_if_missing("tasks", "ai_estimate", "REAL")
    add_column_if_missing("tasks", "ai_low", "REAL")
    add_column_if_missing("tasks", "ai_high", "REAL")
    add_column_if_missing("tasks", "median_estimate", "REAL")
    add_column_if_missing("users", "hours_per_week", "REAL DEFAULT 20")
    add_column_if_missing("users", "job_title", "TEXT DEFAULT ''")
    add_column_if_missing("users", "skills", "TEXT DEFAULT ''")
    add_column_if_missing("users", "phone", "TEXT")
    add_column_if_missing("users", "contact_phone", "TEXT")
    add_column_if_missing("users", "gender", "TEXT")
    add_column_if_missing("users", "date_of_birth", "TEXT")
    add_column_if_missing("users", "years_experience", "REAL")
    add_column_if_missing("users", "location", "TEXT")
    add_column_if_missing("users", "about", "TEXT")
    add_column_if_missing("users", "auth_provider", "TEXT DEFAULT 'password'")


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 200000)
    return salt, digest.hex()


def check_password(password, salt, stored_hash):
    new_salt, digest = hash_password(password, salt)
    return hmac.compare_digest(digest, stored_hash)


def email_taken(email):
    return len(query("SELECT id FROM users WHERE email = ?", (email.strip().lower(),))) > 0


def create_project(org_id, name):
    return run("INSERT INTO projects (org_id, name, dataset_project, hours_per_point, hours_per_week, created_at) "
               "VALUES (?, ?, 'mesos', 4.0, 20.0, ?)", (org_id, name.strip(), datetime.now().isoformat()))


def create_workspace_and_user(name, email, password, team_role, org_name, kind, project_name,
                              job_title="", skills="", provider="password", phone=""):
    invite_code = secrets.token_hex(4).upper()
    org_id = run("INSERT INTO organizations (name, kind, invite_code, created_at) VALUES (?, ?, ?, ?)",
                 (org_name.strip(), kind, invite_code, datetime.now().isoformat()))
    user_id = add_user(name, email, password, team_role, org_id, 1, job_title, skills, provider, phone)
    create_project(org_id, project_name)
    return user_id


def join_workspace_and_user(name, email, password, team_role, invite_code,
                            job_title="", skills="", provider="password", phone=""):
    orgs = query("SELECT id FROM organizations WHERE invite_code = ?", (invite_code.strip().upper(),))
    if len(orgs) == 0:
        return None
    return add_user(name, email, password, team_role, orgs[0]["id"], 0, job_title, skills, provider, phone)


def add_user(name, email, password, team_role, org_id, is_admin, job_title, skills, provider, phone):
    salt = ""
    digest = ""
    if password is not None:
        salt, digest = hash_password(password)
    clean_email = email.strip().lower() if email else ""
    return run("INSERT INTO users (name, email, salt, password_hash, team_role, org_id, is_admin, created_at, "
               "job_title, skills, auth_provider, phone) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
               (name.strip(), clean_email or None, salt, digest, team_role, org_id, is_admin,
                datetime.now().isoformat(), job_title.strip(), skills.strip(), provider, phone or None))


def update_extras(user_id, extras):
    run("UPDATE users SET contact_phone = ?, gender = ?, date_of_birth = ?, years_experience = ?, location = ? WHERE id = ?",
        (extras["mobile"] or None, extras["gender"] or None, extras["dob"], extras["experience"],
         extras["location"].strip() or None, user_id))


def get_user_by_email(email):
    rows = query("SELECT * FROM users WHERE email = ?", (email.strip().lower(),))
    if len(rows) == 0:
        return None
    return rows[0]


def get_user_by_phone(phone):
    rows = query("SELECT * FROM users WHERE phone = ?", (phone,))
    if len(rows) == 0:
        return None
    return rows[0]


def normalize_phone(text):
    cleaned = "".join([c for c in text if c.isdigit() or c == "+"])
    digits = cleaned.replace("+", "")
    if not cleaned.startswith("+") or len(digits) < 8 or len(digits) > 15:
        return ""
    return cleaned


def login(email, password):
    rows = query("SELECT * FROM users WHERE email = ?", (email.strip().lower(),))
    if len(rows) == 0:
        return None
    user = rows[0]
    if user["password_hash"] in (None, ""):
        return None
    if check_password(password, user["salt"], user["password_hash"]):
        return user["id"]
    return None


def get_user(user_id):
    rows = query("SELECT * FROM users WHERE id = ?", (user_id,))
    if len(rows) == 0:
        return None
    return rows[0]


def get_org(org_id):
    return query("SELECT * FROM organizations WHERE id = ?", (org_id,))[0]


def list_projects(org_id):
    return query("SELECT * FROM projects WHERE org_id = ? ORDER BY id", (org_id,))


def list_users(org_id):
    return query("SELECT * FROM users WHERE org_id = ? ORDER BY name", (org_id,))