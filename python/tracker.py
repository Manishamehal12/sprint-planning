import math
import os
import secrets
import time
from datetime import date, datetime, timedelta

import altair as alt
import pandas as pd
import requests
import streamlit as st

import sprint_db as db
import sprint_risk as risk
import sprint_scorecard as card
import sprint_ui as ui
from estimator import estimate_task, project_names

ROLES = ["Developer", "Tester", "Designer", "Scrum Master", "Product Owner"]
PAGES = ["Dashboard", "Board", "Sprint planning", "Add task", "Team"]
STATUSES = ["To Do", "In Progress", "Done"]
STATUS_KEYS = {"To Do": "todo", "In Progress": "progress", "Done": "done"}
PRIORITIES = ["High", "Medium", "Low"]
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}
SAFETY_LEVELS = {
    "Fill the capacity (risky)": None,
    "Aim for a 70% chance": 0.7,
    "Aim for an 80% chance": 0.8,
    "Aim for a 90% chance": 0.9,
}
GENDERS = ["Prefer not to say", "Female", "Male", "Other"]
ACCOUNT_TYPES = ["Company", "School or college", "Student project", "Freelancer", "Other"]
ORG_LABELS = {
    "Company": "Company name",
    "School or college": "School or college name",
    "Student project": "University or group name",
    "Freelancer": "Your business or team name",
    "Other": "Organization name",
}

st.set_page_config(page_title="Sprint Planner", page_icon="✅", layout="wide", initial_sidebar_state="expanded")
st.markdown(ui.CSS, unsafe_allow_html=True)
db.setup_database()


def start_session(user_id):
    st.session_state["user_id"] = user_id
    st.session_state.pop("project_id", None)


def log_out():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    try:
        if st.user.is_logged_in:
            st.logout()
    except Exception:
        pass


def check_registration(name, email, password, confirm, org_name, project_name, invite, creating, job_title):
    if name.strip() == "":
        return "Please enter your full name."
    if "@" not in email or "." not in email.split("@")[-1]:
        return "Please enter a valid email address."
    if job_title.strip() == "":
        return "Please enter your job title, for example Software Developer or Student."
    if db.email_taken(email):
        return "An account with this email already exists. Please log in."
    if len(password) < 8:
        return "The password must have at least 8 characters."
    if password != confirm:
        return "The two passwords do not match."
    if creating:
        if org_name.strip() == "":
            return "Please enter the name of your company, school or group."
        if project_name.strip() == "":
            return "Please enter a project name."
    elif invite.strip() == "":
        return "Please enter the invite code you received."
    return ""


def secret_section(name):
    try:
        return dict(st.secrets[name])
    except Exception:
        return None


def google_ready():
    try:
        return "google" in st.secrets["auth"]
    except Exception:
        return False


def google_identity():
    try:
        if st.user.is_logged_in:
            return {"email": getattr(st.user, "email", "") or "", "name": getattr(st.user, "name", "") or ""}
    except Exception:
        pass
    return None


def click_google():
    if google_ready():
        st.login("google")
    else:
        st.session_state["auth_note"] = ("Google sign-in is not set up yet. Create a Google sign-in client and add its details to "
                                         ".streamlit/secrets.toml, as described in the setup steps I gave you.")


def click_apple():
    st.session_state["auth_note"] = "Sign in with Apple needs a paid Apple Developer account and is not available yet."


def show_phone():
    st.session_state["auth_view"] = "phone"
    st.session_state["phone_stage"] = "enter"


def show_main_login():
    st.session_state["auth_view"] = "main"
    st.session_state["auth_note"] = ""


def phone_mode():
    if secret_section("twilio") is not None:
        return "twilio"
    phone_settings = secret_section("phone")
    if (phone_settings is not None and phone_settings.get("demo")) or os.environ.get("SPRINT_PHONE_DEMO") == "1":
        return "demo"
    return None


def twilio_send(phone):
    settings = secret_section("twilio")
    url = "https://verify.twilio.com/v2/Services/" + settings["verify_service_sid"] + "/Verifications"
    response = requests.post(url, data={"To": phone, "Channel": "sms"},
                             auth=(settings["account_sid"], settings["auth_token"]), timeout=15)
    return response.status_code in (200, 201)


def twilio_check(phone, code):
    settings = secret_section("twilio")
    url = "https://verify.twilio.com/v2/Services/" + settings["verify_service_sid"] + "/VerificationCheck"
    response = requests.post(url, data={"To": phone, "Code": code},
                             auth=(settings["account_sid"], settings["auth_token"]), timeout=15)
    return response.status_code == 200 and response.json().get("status") == "approved"


def send_code():
    phone = db.normalize_phone(st.session_state["phone_input"])
    if phone == "":
        st.session_state["phone_note"] = "Please enter your number with the country code, for example +91 98765 43210."
        return
    mode = phone_mode()
    st.session_state["phone_number"] = phone
    st.session_state["phone_attempts"] = 0
    if mode == "twilio":
        try:
            sent = twilio_send(phone)
        except Exception:
            sent = False
        if not sent:
            st.session_state["phone_note"] = "The code could not be sent. Please check the number and try again."
            return
    else:
        st.session_state["phone_demo_code"] = str(secrets.randbelow(900000) + 100000)
        st.session_state["phone_demo_expires"] = time.time() + 300
    st.session_state["phone_note"] = ""
    st.session_state["phone_stage"] = "code"


def verify_code():
    phone = st.session_state["phone_number"]
    entered = st.session_state["phone_code_input"].strip()
    st.session_state["phone_attempts"] = st.session_state.get("phone_attempts", 0) + 1
    if st.session_state["phone_attempts"] > 5:
        st.session_state["phone_note"] = "Too many wrong tries. Please request a new code."
        st.session_state["phone_stage"] = "enter"
        return
    if phone_mode() == "twilio":
        try:
            correct = twilio_check(phone, entered)
        except Exception:
            correct = False
    else:
        correct = entered == st.session_state.get("phone_demo_code") and time.time() < st.session_state.get("phone_demo_expires", 0)
    if not correct:
        st.session_state["phone_note"] = "That code is not correct or has expired."
        return
    existing = db.get_user_by_phone(phone)
    if existing is not None:
        start_session(existing["id"])
    else:
        st.session_state["pending_identity"] = {"provider": "phone", "email": "", "name": "", "phone": phone}
    st.session_state["phone_note"] = ""
    st.session_state["auth_view"] = "main"


def phone_panel():
    st.markdown('<div class="section-title">Continue with your phone number</div><div class="muted">We will send a 6-digit code to check that the number is yours.</div>',
                unsafe_allow_html=True)
    mode = phone_mode()
    if mode is None:
        st.warning("Phone sign-in needs an SMS service. Connect Twilio in .streamlit/secrets.toml to send real codes, "
                   "or switch on demo mode for a presentation by adding the lines [phone] and demo = true.")
    else:
        if mode == "demo":
            st.markdown('<div class="demo-banner"><b>Demo mode:</b> no SMS service is connected, so the code is shown on this screen. '
                        "Do not use demo mode for a real, public app.</div>", unsafe_allow_html=True)
        if st.session_state.get("phone_stage", "enter") == "enter":
            st.text_input("Mobile number with country code", placeholder="+91 98765 43210", key="phone_input")
            st.button("Send code", type="primary", on_click=send_code)
        else:
            st.caption("Code sent to " + st.session_state["phone_number"])
            if mode == "demo":
                st.info("Your demo code is " + st.session_state["phone_demo_code"])
            st.text_input("6-digit code", key="phone_code_input", max_chars=6)
            st.button("Verify and continue", type="primary", on_click=verify_code)
    if st.session_state.get("phone_note"):
        st.error(st.session_state["phone_note"])
    st.button("← Back to other options", on_click=show_main_login, key="phone_back")


def social_buttons():
    st.markdown('<div class="section-title">Continue with</div>', unsafe_allow_html=True)
    st.button("Continue with Google", key="social_google", on_click=click_google)
    st.button("🍎  Continue with Apple ID", key="social_apple", on_click=click_apple, disabled=True,
              help="Needs a paid Apple Developer account, so it is switched off for now.")
    st.button("📱  Continue with phone number", key="social_phone", on_click=show_phone)
    if st.session_state.get("auth_note"):
        st.info(st.session_state["auth_note"])
    st.markdown('<div class="or-line">or use your email</div>', unsafe_allow_html=True)


def complete_profile_page():
    identity = st.session_state["pending_identity"]
    st.markdown(ui.HIDE_SIDEBAR, unsafe_allow_html=True)
    left, right = st.columns([5, 6], gap="large")
    with left:
        st.markdown(ui.auth_brand(), unsafe_allow_html=True)
    with right:
        with st.container(key="auth-card"):
            provider_name = {"google": "Google", "phone": "your phone number"}.get(identity["provider"], "your account")
            st.markdown('<div class="section-title">Almost there</div><div class="muted">You signed in with ' + provider_name
                        + ". Tell us a little about you to finish setting up.</div>", unsafe_allow_html=True)
            mode = st.radio("What would you like to do?", ["Create a new workspace", "Join with an invite code"],
                            horizontal=True, key="cp_mode")
            creating = mode == "Create a new workspace"
            name = st.text_input("Your full name", value=identity["name"], key="cp_name")
            email = identity["email"]
            if identity["provider"] == "phone":
                email = st.text_input("Email (optional)", key="cp_email")
            job_title = st.text_input("Your job title (for example Software Developer or Student)", key="cp_title")
            team_role = st.selectbox("Your role in this project", ROLES, key="cp_role")
            skills = st.text_input("Your skills (optional, separated by commas)", key="cp_skills")
            raw_extras = extra_fields("cp")
            org_name = ""
            project_name = ""
            invite = ""
            kind = ACCOUNT_TYPES[0]
            if creating:
                kind = st.selectbox("I am using Sprint Planner as a", ACCOUNT_TYPES, key="cp_kind")
                org_name = st.text_input(ORG_LABELS[kind], key="cp_org")
                project_name = st.text_input("Project name", key="cp_project")
            else:
                invite = st.text_input("Invite code", key="cp_invite")
            columns = st.columns([1, 1, 3])
            finish = columns[0].button("Finish", type="primary", key="cp_finish")
            columns[1].button("Cancel", on_click=cancel_pending, key="cp_cancel")
            if finish:
                problem = check_profile(name, email, org_name, project_name, invite, creating, job_title)
                extras, extras_problem = clean_extras(raw_extras)
                if problem == "":
                    problem = extras_problem
                if problem != "":
                    st.error(problem)
                else:
                    phone = identity["phone"]
                    if creating:
                        user_id = db.create_workspace_and_user(name, email, None, team_role, org_name, kind, project_name,
                                                               job_title, skills, identity["provider"], phone)
                    else:
                        user_id = db.join_workspace_and_user(name, email, None, team_role, invite,
                                                             job_title, skills, identity["provider"], phone)
                    if user_id is None:
                        st.error("That invite code was not found. Please check it with your team admin.")
                    else:
                        db.update_extras(user_id, extras)
                        st.session_state.pop("pending_identity", None)
                        start_session(user_id)
                        st.rerun()


def cancel_pending():
    st.session_state.pop("pending_identity", None)
    try:
        if st.user.is_logged_in:
            st.logout()
    except Exception:
        pass


def check_profile(name, email, org_name, project_name, invite, creating, job_title):
    if name.strip() == "":
        return "Please enter your full name."
    if job_title.strip() == "":
        return "Please enter your job title, for example Software Developer or Student."
    if email.strip() != "" and (("@" not in email) or db.email_taken(email)):
        return "Please enter a valid email address that is not already used."
    if creating:
        if org_name.strip() == "":
            return "Please enter the name of your company, school or group."
        if project_name.strip() == "":
            return "Please enter a project name."
    elif invite.strip() == "":
        return "Please enter the invite code you received."
    return ""


def login_form():
    st.markdown('<div class="section-title">Welcome back</div><div class="muted">Log in to continue to your workspace.</div>',
                unsafe_allow_html=True)
    with st.form("login_form"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", type="primary")
    if submitted:
        user_id = db.login(email, password)
        if user_id is None:
            st.error("Wrong email or password.")
        else:
            start_session(user_id)
            st.rerun()


def extra_fields(prefix):
    with st.expander("More about you (optional)"):
        st.caption("Only you can see your mobile number, gender and date of birth. Nobody else in the workspace sees them.")
        mobile = st.text_input("Mobile number with country code", placeholder="+91 98765 43210", key=prefix + "_mobile")
        columns = st.columns(2)
        gender = columns[0].selectbox("Gender", GENDERS, key=prefix + "_gender")
        experience = columns[1].number_input("Years of experience", min_value=0.0, max_value=60.0, step=0.5, key=prefix + "_exp")
        dob = st.date_input("Date of birth", value=None, min_value=date(1940, 1, 1), max_value=date.today(), key=prefix + "_dob")
        location = st.text_input("City and country", key=prefix + "_location")
    return {"mobile": mobile, "gender": gender, "experience": experience, "dob": dob, "location": location}


def clean_extras(raw):
    mobile = ""
    if raw["mobile"].strip() != "":
        mobile = db.normalize_phone(raw["mobile"])
        if mobile == "":
            return None, "Please write the mobile number with the country code, for example +91 98765 43210."
    gender = "" if raw["gender"] == GENDERS[0] else raw["gender"]
    dob = raw["dob"].isoformat() if raw["dob"] is not None else None
    return {"mobile": mobile, "gender": gender, "dob": dob, "experience": raw["experience"],
            "location": raw["location"]}, ""


def register_form():
    st.markdown('<div class="section-title">Create your account</div><div class="muted">Start a new workspace, or join your team with an invite code.</div>',
                unsafe_allow_html=True)
    mode = st.radio("What would you like to do?", ["Create a new workspace", "Join with an invite code"],
                    horizontal=True, key="reg_mode")
    creating = mode == "Create a new workspace"

    name = st.text_input("Your full name", key="reg_name")
    email = st.text_input("Email", key="reg_email")
    columns = st.columns(2)
    password = columns[0].text_input("Password (8+ characters)", type="password", key="reg_password")
    confirm = columns[1].text_input("Confirm password", type="password", key="reg_confirm")
    job_title = st.text_input("Your job title (for example Software Developer or Student)", key="reg_title")
    team_role = st.selectbox("Your role in this project", ROLES, key="reg_role")
    skills = st.text_input("Your skills (optional, separated by commas)", key="reg_skills")
    raw_extras = extra_fields("reg")

    org_name = ""
    project_name = ""
    invite = ""
    kind = ACCOUNT_TYPES[0]
    if creating:
        kind = st.selectbox("I am using Sprint Planner as a", ACCOUNT_TYPES, key="reg_kind")
        org_name = st.text_input(ORG_LABELS[kind], key="reg_org")
        project_name = st.text_input("Project name", key="reg_project")
    else:
        invite = st.text_input("Invite code", key="reg_invite")

    if st.button("Create account", type="primary", key="reg_button"):
        problem = check_registration(name, email, password, confirm, org_name, project_name, invite, creating, job_title)
        extras, extras_problem = clean_extras(raw_extras)
        if problem == "":
            problem = extras_problem
        if problem != "":
            st.error(problem)
        elif creating:
            user_id = db.create_workspace_and_user(name, email, password, team_role, org_name, kind, project_name, job_title, skills)
            db.update_extras(user_id, extras)
            start_session(user_id)
            st.rerun()
        else:
            user_id = db.join_workspace_and_user(name, email, password, team_role, invite, job_title, skills)
            if user_id is None:
                st.error("That invite code was not found. Please check it with your team admin.")
            else:
                db.update_extras(user_id, extras)
                start_session(user_id)
                st.rerun()


def login_page():
    st.markdown(ui.HIDE_SIDEBAR, unsafe_allow_html=True)
    st.markdown(ui.SOCIAL_CSS, unsafe_allow_html=True)
    left, right = st.columns([5, 6], gap="large")
    with left:
        st.markdown(ui.auth_brand(), unsafe_allow_html=True)
    with right:
        with st.container(key="auth-card"):
            if st.session_state.get("auth_view", "main") == "phone":
                phone_panel()
            else:
                social_buttons()
                tab_login, tab_register = st.tabs(["Log in", "Create account"])
                with tab_login:
                    login_form()
                with tab_register:
                    register_form()


def working_days(start, end):
    days = 0
    day = start
    while day <= end:
        if day.weekday() < 5:
            days += 1
        day = day + timedelta(days=1)
    return days


def current_sprint(project_id):
    rows = db.query("SELECT * FROM sprints WHERE project_id = ? AND status = 'Active'", (project_id,))
    if len(rows) > 0:
        return rows[0]
    rows = db.query("SELECT * FROM sprints WHERE project_id = ? AND status = 'Planned' ORDER BY id DESC", (project_id,))
    if len(rows) > 0:
        return rows[0]
    return None


def sprint_capacity(sprint, members):
    start = date.fromisoformat(sprint["start_date"])
    end = date.fromisoformat(sprint["end_date"])
    weekly_hours = sum([m["hours_per_week"] for m in members])
    return working_days(start, end) * weekly_hours / 5


def start_task(task_id):
    db.run("UPDATE tasks SET status = 'In Progress', started_at = ? WHERE id = ?",
           (datetime.now().isoformat(), task_id))


def finish_task(task_id):
    hours = st.session_state["hours" + str(task_id)]
    db.run("UPDATE tasks SET status = 'Done', finished_at = ?, actual_hours = ? WHERE id = ?",
           (datetime.now().isoformat(), hours, task_id))


def finished_with_ai(project_id):
    return db.query("SELECT * FROM tasks WHERE project_id = ? AND status = 'Done'", (project_id,))


def suggest_estimate(dataset, hours_per_point):
    title = st.session_state["new_title"]
    description = st.session_state["new_description"]
    if title.strip() == "" and description.strip() == "":
        st.session_state["suggestion_note"] = "Type a title or a description first."
        return
    result = estimate_task(dataset, title, description)
    source, reason = card.recommended_source(finished_with_ai(st.session_state["project_id"]), hours_per_point)
    chosen = result["ai"] if source == "ai" else result["median"]
    result["recommended"] = source
    result["reason"] = reason
    st.session_state["suggestion"] = result
    st.session_state["new_points"] = max(0.5, round(chosen * 2) / 2)
    st.session_state["suggestion_note"] = ""


def add_task():
    title = st.session_state["new_title"].strip()
    if title == "":
        st.session_state["added_note"] = "Please give the task a title."
        return
    due = None
    if st.session_state["new_has_due"]:
        due = st.session_state["new_due"].isoformat()
    suggestion = st.session_state.get("suggestion")
    ai_values = (None, None, None, None)
    if suggestion is not None:
        ai_values = (suggestion["ai"], suggestion["ai_low"], suggestion["ai_high"], suggestion["median"])
    db.run("INSERT INTO tasks (project_id, title, description, points, assignee_id, status, priority, due_date, "
           "ai_estimate, ai_low, ai_high, median_estimate) VALUES (?, ?, ?, ?, ?, 'To Do', ?, ?, ?, ?, ?, ?)",
           (st.session_state["project_id"], title, st.session_state["new_description"],
            st.session_state["new_points"], st.session_state["new_assignee"],
            st.session_state["new_priority"], due) + ai_values)
    st.session_state["suggestion"] = None
    st.session_state["new_title"] = ""
    st.session_state["new_description"] = ""
    st.session_state["new_points"] = 3.0
    st.session_state["suggestion_note"] = ""
    st.session_state["added_note"] = "Task added to the backlog. Plan it into a sprint on the Sprint planning tab."


def add_project(org_id):
    name = st.session_state["new_project_name"].strip()
    if name == "":
        return
    st.session_state["project_id"] = db.create_project(org_id, name)
    st.session_state["new_project_name"] = ""


def create_sprint(project_id):
    start = st.session_state["sprint_start"]
    end = st.session_state["sprint_end"]
    if st.session_state["sprint_name"].strip() == "":
        st.session_state["sprint_note"] = "Please give the sprint a name."
        return
    if end < start:
        st.session_state["sprint_note"] = "The end date must be after the start date."
        return
    db.run("INSERT INTO sprints (project_id, name, start_date, end_date, status, created_at) VALUES (?, ?, ?, ?, 'Planned', ?)",
           (project_id, st.session_state["sprint_name"].strip(), start.isoformat(), end.isoformat(),
            datetime.now().isoformat()))
    count = len(db.query("SELECT id FROM sprints WHERE project_id = ?", (project_id,)))
    st.session_state["sprint_name"] = "Sprint " + str(count + 1)
    st.session_state["sprint_note"] = ""


def start_sprint(sprint_id, project_id):
    active = db.query("SELECT id FROM sprints WHERE project_id = ? AND status = 'Active'", (project_id,))
    if len(active) > 0:
        st.session_state["sprint_note"] = "Another sprint is already active."
        return
    db.run("UPDATE sprints SET status = 'Active' WHERE id = ?", (sprint_id,))
    st.session_state["sprint_note"] = ""


def complete_sprint(sprint_id):
    db.run("UPDATE tasks SET sprint_id = NULL WHERE sprint_id = ? AND status != 'Done'", (sprint_id,))
    db.run("UPDATE sprints SET status = 'Completed' WHERE id = ?", (sprint_id,))
    st.session_state["sprint_note"] = "Sprint completed. Unfinished tasks went back to the backlog."


def add_to_sprint(task_id, sprint_id):
    db.run("UPDATE tasks SET sprint_id = ? WHERE id = ?", (sprint_id, task_id))


def remove_from_sprint(task_id):
    db.run("UPDATE tasks SET sprint_id = NULL WHERE id = ?", (task_id,))


def history_ratios(project_id, hours_per_point):
    finished = db.query("SELECT points, actual_hours FROM tasks WHERE project_id = ? AND status = 'Done'", (project_id,))
    return risk.ratios_from_history(finished, hours_per_point)


def suggest_sprint(sprint_id, project_id, capacity, hours_per_point):
    target = SAFETY_LEVELS[st.session_state["safety_level"]]
    ratios = history_ratios(project_id, hours_per_point)
    in_sprint = db.query("SELECT * FROM tasks WHERE sprint_id = ?", (sprint_id,))
    done_hours = sum([t["actual_hours"] for t in in_sprint if t["status"] == "Done"])
    hours_list = [t["points"] * hours_per_point for t in in_sprint if t["status"] != "Done"]
    backlog = db.query("SELECT * FROM tasks WHERE project_id = ? AND sprint_id IS NULL AND status != 'Done'", (project_id,))
    ordered = sorted(backlog, key=lambda t: (PRIORITY_ORDER.get(t["priority"], 1), t["id"]))
    added = 0
    for task in ordered:
        hours = task["points"] * hours_per_point
        if target is None:
            fits = done_hours + sum(hours_list) + hours <= capacity
        else:
            fits = risk.chance_of_fitting(hours_list + [hours], done_hours, capacity, ratios) >= target
        if fits:
            db.run("UPDATE tasks SET sprint_id = ? WHERE id = ?", (sprint_id, task["id"]))
            hours_list.append(hours)
            added = added + 1
    chance = risk.chance_of_fitting(hours_list, done_hours, capacity, ratios)
    st.session_state["sprint_note"] = ("Added " + str(added) + " tasks in priority order. Estimated chance of finishing within capacity: "
                                       + str(int(round(chance * 100))) + "%.")


def save_profile(user_id):
    mobile = ""
    if st.session_state["edit_mobile"].strip() != "":
        mobile = db.normalize_phone(st.session_state["edit_mobile"])
        if mobile == "":
            st.session_state["profile_note"] = "Please write the mobile number with the country code, for example +91 98765 43210."
            return
    gender = st.session_state["edit_gender"]
    gender = None if gender == GENDERS[0] else gender
    birth = st.session_state["edit_dob"]
    db.run("UPDATE users SET name = ?, job_title = ?, team_role = ?, skills = ?, contact_phone = ?, gender = ?, "
           "date_of_birth = ?, years_experience = ?, location = ?, about = ? WHERE id = ?",
           (st.session_state["edit_name"].strip(), st.session_state["edit_title"].strip(),
            st.session_state["edit_role"], st.session_state["edit_skills"].strip(), mobile or None, gender,
            birth.isoformat() if birth is not None else None, st.session_state["edit_exp"],
            st.session_state["edit_location"].strip() or None, st.session_state["edit_about"].strip() or None, user_id))
    st.session_state["profile_note"] = "Profile saved."


def set_capacity(user_id):
    hours = st.session_state["capacity" + str(user_id)]
    db.run("UPDATE users SET hours_per_week = ? WHERE id = ?", (hours, user_id))


def task_pills(task, hours_per_point):
    estimated_hours = round(task["points"] * hours_per_point, 1)
    pills = ui.priority_badge(task["priority"]) + " " + ui.pill("⚡ " + str(task["points"]) + " points") + ui.pill("⏱ about " + str(estimated_hours) + " h")
    if task["status"] == "Done":
        pills = (ui.priority_badge(task["priority"]) + " " + ui.pill("✅ took " + str(task["actual_hours"]) + " h", good=True)
                 + ui.pill("estimated " + str(estimated_hours) + " h"))
    if task["due_date"]:
        due = date.fromisoformat(task["due_date"])
        late = due < date.today() and task["status"] != "Done"
        pills = pills + ui.pill("📅 " + due.strftime("%d %b"), bad=late)
    return pills


def show_card(task, hours_per_point):
    with st.container(key="card-" + STATUS_KEYS[task["status"]] + "-" + str(task["id"])):
        st.markdown(ui.task_top(task["title"], task["member_name"], task["member_role"], task_pills(task, hours_per_point)),
                    unsafe_allow_html=True)
        if task["status"] == "To Do":
            st.button("▶ Start", key="start" + str(task["id"]), on_click=start_task, args=(task["id"],))
        elif task["status"] == "In Progress":
            started = datetime.fromisoformat(task["started_at"])
            elapsed = (datetime.now() - started).total_seconds() / 3600
            st.caption("Started " + started.strftime("%d %b, %H:%M"))
            st.number_input("Hours spent", min_value=0.0, value=max(0.5, round(elapsed * 2) / 2),
                            step=0.5, key="hours" + str(task["id"]))
            st.button("✔ Mark as done", key="done" + str(task["id"]), type="primary",
                      on_click=finish_task, args=(task["id"],))


def show_sprint_row(task, hours_per_point, sprint_id, in_sprint):
    with st.container(key="card-" + STATUS_KEYS[task["status"]] + "-plan" + str(task["id"])):
        st.markdown(ui.task_top(task["title"], task["member_name"], task["member_role"], task_pills(task, hours_per_point)),
                    unsafe_allow_html=True)
        if in_sprint and task["status"] == "To Do":
            st.button("← Remove from sprint", key="remove" + str(task["id"]), on_click=remove_from_sprint, args=(task["id"],))
        elif not in_sprint:
            st.button("→ Add to sprint", key="add" + str(task["id"]), on_click=add_to_sprint, args=(task["id"], sprint_id))


def get_tasks(project_id):
    return db.query("SELECT tasks.*, users.name AS member_name, users.team_role AS member_role "
                    "FROM tasks LEFT JOIN users ON users.id = tasks.assignee_id "
                    "WHERE tasks.project_id = ? ORDER BY tasks.id", (project_id,))


def stats_row(tasks, hours_per_point):
    done = [t for t in tasks if t["status"] == "Done"]
    spent = round(sum([t["actual_hours"] for t in done]), 1)
    estimated = round(sum([t["points"] for t in tasks]) * hours_per_point, 1)
    columns = st.columns(4)
    columns[0].markdown(ui.stat_card("📋", len(tasks), "Tasks", "#dbeafe"), unsafe_allow_html=True)
    columns[1].markdown(ui.stat_card("✅", len(done), "Done", "#d1fae5"), unsafe_allow_html=True)
    columns[2].markdown(ui.stat_card("🎯", estimated, "Estimated hours", "#fef3c7"), unsafe_allow_html=True)
    columns[3].markdown(ui.stat_card("⏱", spent, "Hours spent", "#ede9fe"), unsafe_allow_html=True)
    st.write("")


def burndown_chart(sprint, tasks, hours_per_point):
    start = date.fromisoformat(sprint["start_date"])
    end = date.fromisoformat(sprint["end_date"])
    mine = [t for t in tasks if t["sprint_id"] == sprint["id"]]
    total = sum([t["points"] for t in mine]) * hours_per_point
    days = (end - start).days + 1
    rows = []
    for i in range(days):
        day = start + timedelta(days=i)
        ideal = total * (1 - i / (days - 1)) if days > 1 else 0
        rows.append({"day": day.isoformat(), "kind": "Ideal", "hours": round(ideal, 1)})
        if day <= date.today():
            finished = sum([t["points"] for t in mine
                            if t["status"] == "Done" and date.fromisoformat(t["finished_at"][:10]) <= day])
            rows.append({"day": day.isoformat(), "kind": "Actual", "hours": round(total - finished * hours_per_point, 1)})
    chart = alt.Chart(pd.DataFrame(rows)).mark_line(point=True).encode(
        x=alt.X("day:T", title=None, axis=alt.Axis(format="%d %b")),
        y=alt.Y("hours:Q", title="Estimated hours left"),
        color=alt.Color("kind:N", legend=alt.Legend(title=None),
                        scale=alt.Scale(domain=["Ideal", "Actual"], range=["#94a3b8", "#2563eb"])),
        strokeDash=alt.StrokeDash("kind:N", legend=None,
                                  scale=alt.Scale(domain=["Ideal", "Actual"], range=[[6, 4], [1, 0]])),
    ).properties(height=260)
    return chart.configure(background="#ffffff")


def velocity_chart(project_id):
    rows = []
    sprints = db.query("SELECT * FROM sprints WHERE project_id = ? AND status = 'Completed' ORDER BY id", (project_id,))
    for sprint in sprints:
        done = db.query("SELECT points FROM tasks WHERE sprint_id = ? AND status = 'Done'", (sprint["id"],))
        rows.append({"sprint": sprint["name"], "points": sum([t["points"] for t in done])})
    if len(rows) == 0:
        return None
    chart = alt.Chart(pd.DataFrame(rows)).mark_bar(cornerRadiusEnd=4, color="#2563eb").encode(
        x=alt.X("sprint:N", title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("points:Q", title="Story points finished"),
    ).properties(height=260)
    return chart.configure(background="#ffffff")


def dashboard_tab(project, tasks, members, hours_per_point, sprint):
    done = [t for t in tasks if t["status"] == "Done"]
    left = [t for t in tasks if t["status"] != "Done"]
    hours_left = round(sum([t["points"] for t in left]) * hours_per_point, 1)
    weekly_hours = sum([m["hours_per_week"] for m in members])

    first, second = st.columns([3, 2])
    with first:
        with st.container(key="panel-progress"):
            st.markdown('<div class="section-title">Project progress</div>', unsafe_allow_html=True)
            fraction = len(done) / len(tasks) if len(tasks) > 0 else 0
            st.markdown('<div class="big">' + str(int(round(fraction * 100))) + "% complete</div>", unsafe_allow_html=True)
            st.markdown(ui.progress_bar(fraction), unsafe_allow_html=True)
            st.markdown('<div class="muted" style="margin-top:10px">' + str(len(done)) + " of " + str(len(tasks))
                        + " tasks finished, about " + str(hours_left) + " estimated hours remaining.</div>",
                        unsafe_allow_html=True)
    with second:
        with st.container(key="panel-forecast"):
            st.markdown('<div class="section-title">Forecast</div>', unsafe_allow_html=True)
            if len(tasks) == 0:
                st.markdown('<div class="muted">Add tasks to see how long the project will take.</div>',
                            unsafe_allow_html=True)
            elif hours_left == 0:
                st.markdown('<div class="big">All done 🎉</div>', unsafe_allow_html=True)
            else:
                weeks = hours_left / weekly_hours
                finish = datetime.now() + timedelta(days=math.ceil(weeks * 7))
                st.markdown('<div class="big">' + finish.strftime("%d %b %Y") + "</div>", unsafe_allow_html=True)
                st.markdown('<div class="muted">about ' + str(round(weeks, 1)) + " weeks for " + str(len(members))
                            + " people working " + str(int(weekly_hours)) + " hours a week together.</div>",
                            unsafe_allow_html=True)

    sprint_col, velocity_col = st.columns(2)
    with sprint_col:
        with st.container(key="panel-burndown"):
            if sprint is not None and sprint["status"] == "Active":
                st.markdown('<div class="section-title">Burndown: ' + sprint["name"] + "</div>", unsafe_allow_html=True)
                st.altair_chart(burndown_chart(sprint, tasks, hours_per_point))
            else:
                st.markdown('<div class="section-title">Burndown</div><div class="muted">Start a sprint on the Sprint planning tab to see its burndown chart.</div>',
                            unsafe_allow_html=True)
    with velocity_col:
        with st.container(key="panel-velocity"):
            st.markdown('<div class="section-title">Velocity</div>', unsafe_allow_html=True)
            chart = velocity_chart(project["id"])
            if chart is None:
                st.markdown('<div class="muted">Complete a sprint to see how many story points your team finishes per sprint.</div>',
                            unsafe_allow_html=True)
            else:
                st.altair_chart(chart)

    with st.container(key="panel-scorecard"):
        st.markdown('<div class="section-title">How good are the estimates?</div>', unsafe_allow_html=True)
        result = card.scorecard([t for t in tasks if t["status"] == "Done"], hours_per_point)
        if result is None:
            st.markdown('<div class="muted">Finish tasks that were estimated with the AI suggestion, and this panel will compare the AI, '
                        "the plain project median and your team's own numbers against the real hours.</div>", unsafe_allow_html=True)
        else:
            numbers, chart = st.columns([3, 2])
            with numbers:
                st.markdown('<div class="muted">Average difference between the estimate and the real hours, over '
                            + str(result["count"]) + " finished tasks (lower is better).</div>", unsafe_allow_html=True)
                top = st.columns(2)
                bottom = st.columns(2)
                top[0].markdown(ui.stat_card("🤖", str(round(result["ai_error"], 1)) + " h", "AI estimate", "#dbeafe"), unsafe_allow_html=True)
                top[1].markdown(ui.stat_card("📏", str(round(result["median_error"], 1)) + " h", "Typical task", "#fef3c7"), unsafe_allow_html=True)
                bottom[0].markdown(ui.stat_card("👥", str(round(result["team_error"], 1)) + " h", "Team's own number", "#d1fae5"), unsafe_allow_html=True)
                bottom[1].markdown(ui.stat_card("🎯", str(int(round(result["inside_range"] * 100))) + "%", "Real hours inside the AI range", "#ede9fe"), unsafe_allow_html=True)
                source, reason = card.recommended_source([t for t in tasks if t["status"] == "Done"], hours_per_point)
                st.markdown('<div class="muted" style="margin-top:10px">' + reason + "</div>", unsafe_allow_html=True)
            with chart:
                frame = pd.DataFrame({"who": ["AI", "Typical task", "Team"],
                                      "hours": [result["ai_error"], result["median_error"], result["team_error"]]})
                bars = alt.Chart(frame).mark_bar(cornerRadiusEnd=4).encode(
                    x=alt.X("who:N", title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("hours:Q", title="Hours off"),
                    color=alt.Color("who:N", legend=None, scale=alt.Scale(domain=["AI", "Typical task", "Team"],
                                                                           range=["#2563eb", "#f59e0b", "#10b981"])),
                ).properties(height=200)
                st.altair_chart(bars.configure(background="#ffffff"))

    if len(tasks) == 0:
        return

    colors = alt.Scale(domain=STATUSES, range=["#94a3b8", "#f59e0b", "#10b981"])
    left_chart, right_chart = st.columns(2)
    with left_chart:
        with st.container(key="panel-status"):
            st.markdown('<div class="section-title">Tasks by status</div>', unsafe_allow_html=True)
            counts = pd.DataFrame({"status": STATUSES,
                                   "count": [len([t for t in tasks if t["status"] == s]) for s in STATUSES]})
            donut = alt.Chart(counts).mark_arc(innerRadius=60).encode(
                theta="count:Q", color=alt.Color("status:N", legend=alt.Legend(title=None), scale=colors),
            ).properties(height=260)
            st.altair_chart(donut.configure(background="#ffffff"))
    with right_chart:
        with st.container(key="panel-workload"):
            st.markdown('<div class="section-title">Estimated hours per person</div>', unsafe_allow_html=True)
            rows = []
            for t in tasks:
                who = t["member_name"] if t["member_name"] else "Unassigned"
                rows.append({"person": who, "status": t["status"], "hours": t["points"] * hours_per_point})
            workload = alt.Chart(pd.DataFrame(rows)).mark_bar(cornerRadiusEnd=4).encode(
                x=alt.X("person:N", title=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y("sum(hours):Q", title="Hours"),
                color=alt.Color("status:N", legend=alt.Legend(title=None), scale=colors),
            ).properties(height=260)
            st.altair_chart(workload.configure(background="#ffffff"))

    done_tasks = [t for t in tasks if t["status"] == "Done"]
    if len(done_tasks) > 0:
        with st.container(key="panel-accuracy"):
            st.markdown('<div class="section-title">Estimated versus actual hours (finished tasks)</div>',
                        unsafe_allow_html=True)
            rows = []
            for t in done_tasks:
                rows.append({"task": t["title"][:28], "kind": "Estimated", "hours": t["points"] * hours_per_point})
                rows.append({"task": t["title"][:28], "kind": "Actual", "hours": t["actual_hours"]})
            accuracy = alt.Chart(pd.DataFrame(rows)).mark_bar(cornerRadiusEnd=4).encode(
                x=alt.X("task:N", title=None, axis=alt.Axis(labelAngle=0)),
                xOffset="kind:N",
                y=alt.Y("hours:Q", title="Hours"),
                color=alt.Color("kind:N", legend=alt.Legend(title=None),
                                scale=alt.Scale(domain=["Estimated", "Actual"], range=["#93c5fd", "#2563eb"])),
            ).properties(height=260)
            st.altair_chart(accuracy.configure(background="#ffffff"))


def risk_chart(totals, capacity):
    low = min(totals)
    high = max(totals)
    count = 24
    width = (high - low) / count if high > low else 1
    counts = [0] * count
    for total in totals:
        index = min(int((total - low) / width), count - 1)
        counts[index] = counts[index] + 1
    rows = []
    for i in range(count):
        start = low + i * width
        side = "Fits in capacity" if start + width / 2 <= capacity else "Over capacity"
        rows.append({"start": start, "end": start + width, "runs": counts[i], "side": side})
    bars = alt.Chart(pd.DataFrame(rows)).mark_bar().encode(
        x=alt.X("start:Q", title="Total hours the sprint might really take",
                scale=alt.Scale(domain=[max(0, min(low, capacity) * 0.9), max(high, capacity) * 1.05])),
        x2="end:Q",
        y=alt.Y("runs:Q", title="Out of " + str(len(totals)) + " simulated sprints"),
        y2=alt.datum(0),
        color=alt.Color("side:N", legend=alt.Legend(title=None),
                        scale=alt.Scale(domain=["Fits in capacity", "Over capacity"], range=["#10b981", "#ef4444"])),
    )
    line = alt.Chart(pd.DataFrame({"capacity": [capacity]})).mark_rule(strokeDash=[6, 4], color="#0f172a", size=2).encode(x="capacity:Q")
    return (bars + line).properties(height=230).configure(background="#ffffff")


def risk_panel(project, in_sprint, capacity, hours_per_point):
    ratios = history_ratios(project["id"], hours_per_point)
    pending = [t for t in in_sprint if t["status"] != "Done"]
    done_hours = sum([t["actual_hours"] for t in in_sprint if t["status"] == "Done"])
    pending_hours = [t["points"] * hours_per_point for t in pending]

    with st.container(key="panel-risk"):
        st.markdown('<div class="section-title">Sprint risk</div>', unsafe_allow_html=True)
        if len(in_sprint) == 0:
            st.markdown('<div class="muted">Add tasks to the sprint to see the chance that it finishes within its capacity.</div>',
                        unsafe_allow_html=True)
            return
        summary = risk.risk_summary(pending_hours, done_hours, capacity, ratios)
        left, right = st.columns([2, 3])
        with left:
            st.markdown('<div class="big">' + str(int(round(summary["chance"] * 100))) + "% chance</div>"
                        + ui.risk_badge(summary["level"]), unsafe_allow_html=True)
            st.markdown('<div class="muted" style="margin-top:10px">of finishing within the ' + str(round(capacity, 1))
                        + " hour capacity. A typical outcome is " + str(round(summary["median_hours"], 1))
                        + " hours, and 8 times out of 10 the sprint needs " + str(round(summary["p80_hours"], 1))
                        + " hours or less.</div>", unsafe_allow_html=True)
            if summary["enough_history"]:
                st.caption("Based on " + str(summary["history_count"]) + " finished tasks. A typical finished task took "
                           + str(round(summary["median_ratio"], 2)) + " times its estimate.")
            else:
                st.caption("Only " + str(summary["history_count"]) + " finished tasks so far, which is too few to learn from. "
                           "For now the app assumes estimates are typically off by about 50 percent. Finish more tasks to make this accurate.")
        with right:
            st.altair_chart(risk_chart(summary["totals"], capacity))

        if summary["chance"] < 0.8:
            movable = [t for t in pending if t["status"] == "To Do"]
            fixed = [t["points"] * hours_per_point for t in pending if t["status"] != "To Do"]
            ordered = sorted(movable, key=lambda t: (-PRIORITY_ORDER.get(t["priority"], 1), -t["points"]))
            candidates = [(t["id"], t["points"] * hours_per_point) for t in ordered]
            removed = risk.tasks_to_defer(candidates, fixed, done_hours, capacity, ratios, 0.8)
            if len(removed) > 0 and len(removed) < len(candidates) + 1:
                titles = {t["id"]: t["title"] for t in movable}
                names = ", ".join([titles[i] + " (" + str(round(h, 1)) + " h)" for i, h in removed])
                st.info("To reach an 80% chance, consider moving these to the next sprint: " + names + ".")
        st.caption("How this works: the sprint is replayed 2,000 times. In each replay every unfinished task takes its estimate "
                   "multiplied by a ratio drawn from your finished tasks (actual hours divided by estimated hours). "
                   "The chance is the share of replays that stay within the capacity.")


def sprint_tab(project, tasks, members, hours_per_point, sprint):
    backlog = [t for t in tasks if t["sprint_id"] is None and t["status"] != "Done"]
    backlog = sorted(backlog, key=lambda t: (PRIORITY_ORDER.get(t["priority"], 1), t["id"]))

    if sprint is None:
        with st.container(key="panel-newsprint"):
            st.markdown('<div class="section-title">Create your first sprint</div><div class="muted">A sprint is a short work period, usually one to four weeks.</div>',
                        unsafe_allow_html=True)
            st.text_input("Sprint name", key="sprint_name")
            columns = st.columns(2)
            columns[0].date_input("Start date", key="sprint_start")
            columns[1].date_input("End date", key="sprint_end")
            st.button("Create sprint", type="primary", on_click=create_sprint, args=(project["id"],))
            if st.session_state.get("sprint_note"):
                st.info(st.session_state["sprint_note"])
        return

    capacity = sprint_capacity(sprint, members)
    in_sprint = [t for t in tasks if t["sprint_id"] == sprint["id"]]
    planned = sum([t["points"] for t in in_sprint]) * hours_per_point
    start = date.fromisoformat(sprint["start_date"])
    end = date.fromisoformat(sprint["end_date"])

    with st.container(key="panel-sprint"):
        status_color = "#d1fae5;color:#047857" if sprint["status"] == "Active" else "#fef3c7;color:#b45309"
        st.markdown('<div class="sprint-title">' + sprint["name"] + ' <span class="badge" style="background:' + status_color + '">'
                    + sprint["status"] + "</span></div>"
                    + '<div class="muted">' + start.strftime("%d %b") + " to " + end.strftime("%d %b %Y") + ", "
                    + str(working_days(start, end)) + " working days</div>", unsafe_allow_html=True)
        st.markdown(ui.capacity_bar(planned, capacity), unsafe_allow_html=True)
        buttons = st.columns([1, 1, 2])
        if sprint["status"] == "Planned":
            buttons[0].button("▶ Start sprint", type="primary", on_click=start_sprint, args=(sprint["id"], project["id"]))
        else:
            buttons[0].button("✔ Complete sprint", type="primary", on_click=complete_sprint, args=(sprint["id"],))
        buttons[1].button("✨ Suggest tasks", on_click=suggest_sprint,
                          args=(sprint["id"], project["id"], capacity, hours_per_point))
        buttons[2].selectbox("How full should Suggest tasks make the sprint?", list(SAFETY_LEVELS.keys()),
                             key="safety_level", label_visibility="collapsed")
        if st.session_state.get("sprint_note"):
            st.info(st.session_state["sprint_note"])

    risk_panel(project, in_sprint, capacity, hours_per_point)

    left, right = st.columns(2)
    with left:
        st.markdown(ui.column_header("To Do", len(backlog)).replace("To Do", "Backlog"), unsafe_allow_html=True)
        if len(backlog) == 0:
            st.caption("The backlog is empty. Add tasks on the Add task tab.")
        for task in backlog:
            show_sprint_row(task, hours_per_point, sprint["id"], False)
    with right:
        st.markdown(ui.column_header("In Progress", len(in_sprint)).replace("In Progress", "In this sprint"), unsafe_allow_html=True)
        if len(in_sprint) == 0:
            st.caption("No tasks in this sprint yet. Add some from the backlog, or press Suggest tasks.")
        for task in in_sprint:
            show_sprint_row(task, hours_per_point, sprint["id"], True)

    if sprint["status"] == "Completed":
        return
    with st.expander("Create another sprint"):
        st.text_input("Sprint name", key="sprint_name")
        columns = st.columns(2)
        columns[0].date_input("Start date", key="sprint_start")
        columns[1].date_input("End date", key="sprint_end")
        st.button("Create sprint", on_click=create_sprint, args=(project["id"],), key="create_second")


def board_tab(tasks, hours_per_point, sprint):
    shown = tasks
    if sprint is not None and sprint["status"] == "Active":
        scope = st.radio("Show", ["Active sprint", "All tasks"], horizontal=True, key="board_scope")
        if scope == "Active sprint":
            shown = [t for t in tasks if t["sprint_id"] == sprint["id"]]
    elif len(tasks) > 0:
        st.caption("No active sprint, so all tasks are shown. Start a sprint on the Sprint planning tab.")
    if len(shown) == 0:
        st.info("No tasks to show yet. Add tasks, then plan them into a sprint.")
    board = st.columns(3)
    for column, status in zip(board, STATUSES):
        with column:
            mine = [t for t in shown if t["status"] == status]
            st.markdown(ui.column_header(status, len(mine)), unsafe_allow_html=True)
            for task in mine:
                show_card(task, hours_per_point)


def add_task_tab(dataset, members, hours_per_point):
    names = {m["id"]: m["name"] + " (" + m["team_role"] + ")" for m in members}
    with st.container(key="panel-add"):
        st.markdown('<div class="section-title">Add a task</div>', unsafe_allow_html=True)
        st.text_input("Task title", key="new_title")
        st.text_area("Task description", key="new_description")
        st.button("✨ Suggest estimate with AI", on_click=suggest_estimate, args=(dataset, hours_per_point))
        if st.session_state.get("suggestion_note"):
            st.info(st.session_state["suggestion_note"])
        if st.session_state.get("suggestion") is not None:
            st.markdown(ui.estimate_compare(st.session_state["suggestion"]), unsafe_allow_html=True)
        columns = st.columns(3)
        columns[0].number_input("Story points (change it if you disagree)", min_value=0.5, step=0.5, key="new_points")
        columns[1].selectbox("Priority", PRIORITIES, key="new_priority")
        columns[2].selectbox("Assign to", options=[None] + list(names.keys()),
                             format_func=lambda i: "Unassigned" if i is None else names[i], key="new_assignee")
        due_columns = st.columns([1, 2])
        due_columns[0].checkbox("Set a due date", key="new_has_due")
        if st.session_state["new_has_due"]:
            due_columns[1].date_input("Due date", key="new_due")
        st.button("Add task", type="primary", on_click=add_task)
        if st.session_state.get("added_note"):
            st.success(st.session_state["added_note"])


def team_tab(user, members, tasks, hours_per_point):
    st.info("Teammates join by creating an account with your workspace invite code. Admins can find the code under Details in the account menu.")
    grid = st.columns(3)
    for index, m in enumerate(members):
        mine = [t for t in tasks if t["assignee_id"] == m["id"]]
        finished = [t for t in mine if t["status"] == "Done"]
        spent = round(sum([t["actual_hours"] for t in finished]), 1)
        left = round(sum([t["points"] for t in mine if t["status"] != "Done"]) * hours_per_point, 1)
        experience = ""
        if m["years_experience"] is not None:
            experience = str(round(m["years_experience"], 1)).rstrip("0").rstrip(".") + " yrs experience"
        grid[index % 3].markdown(ui.member_card(m["name"], m["team_role"], len(mine), len(finished), spent, left,
                                                m["hours_per_week"], m["job_title"] or "", experience), unsafe_allow_html=True)

    with st.container(key="panel-capacity"):
        st.markdown('<div class="section-title">Weekly capacity</div><div class="muted">How many hours a week a person can work on this project. Sprint capacity is worked out from these hours.</div>',
                    unsafe_allow_html=True)
        if user["is_admin"] == 1:
            choices = {m["id"]: m["name"] for m in members}
            person = st.selectbox("Person", list(choices.keys()), format_func=lambda i: choices[i], key="capacity_person")
        else:
            person = user["id"]
        current = [m for m in members if m["id"] == person][0]["hours_per_week"]
        st.number_input("Hours per week", min_value=1.0, max_value=80.0, value=float(current), step=1.0,
                        key="capacity" + str(person))
        st.button("Save capacity", on_click=set_capacity, args=(person,))


def go_to_page(page):
    st.session_state["page"] = page


def toggle_menu():
    st.session_state["menu_open"] = not st.session_state.get("menu_open", False)


def close_menu():
    st.session_state["menu_open"] = False


def pick_project():
    st.session_state["project_id"] = st.session_state["project_picker"]


def get_alerts(tasks, members, sprint, hours_per_point):
    alerts = []
    for task in tasks:
        if task["due_date"] and task["status"] != "Done" and date.fromisoformat(task["due_date"]) < date.today():
            alerts.append("⚠️ Overdue: " + task["title"])
        if task["status"] == "In Progress" and task["started_at"]:
            days = (datetime.now() - datetime.fromisoformat(task["started_at"])).days
            if days >= 3:
                alerts.append("⏳ In progress for " + str(days) + " days: " + task["title"])
    if sprint is not None:
        in_sprint = [t for t in tasks if t["sprint_id"] == sprint["id"]]
        planned = sum([t["points"] for t in in_sprint]) * hours_per_point
        capacity = sprint_capacity(sprint, members)
        if planned > capacity:
            alerts.append("📈 " + sprint["name"] + " plans " + str(round(planned, 1)) + " h but has " + str(round(capacity, 1)) + " h of capacity")
        unassigned = [t for t in in_sprint if t["assignee_id"] is None and t["status"] != "Done"]
        if len(unassigned) > 0:
            alerts.append("👤 " + str(len(unassigned)) + " tasks in the sprint have nobody assigned")
    return alerts


def alerts_menu(alerts):
    label = "🔔 " + str(len(alerts)) if len(alerts) > 0 else "🔔"
    with st.popover(label):
        st.markdown('<div class="section-title">Notifications</div>', unsafe_allow_html=True)
        if len(alerts) == 0:
            st.markdown('<div class="muted">Nothing needs your attention. 🎉</div>', unsafe_allow_html=True)
        for alert in alerts:
            st.markdown("- " + alert)


def tasks_to_csv(tasks, hours_per_point):
    rows = []
    for t in tasks:
        rows.append({
            "title": t["title"], "description": t["description"], "points": t["points"], "priority": t["priority"],
            "status": t["status"], "assignee": t["member_name"] or "", "due_date": t["due_date"] or "",
            "estimated_hours": round(t["points"] * hours_per_point, 1), "actual_hours": t["actual_hours"] or "",
        })
    return pd.DataFrame(rows).to_csv(index=False)


def import_tasks(uploaded_file, project_id):
    data = pd.read_csv(uploaded_file)
    data.columns = [str(c).strip().lower() for c in data.columns]
    if "title" not in data.columns:
        return 0, "The file needs a column called title."
    count = 0
    for index, row in data.iterrows():
        title = str(row["title"]).strip()
        if title == "" or title.lower() == "nan":
            continue
        points = 3.0
        if "points" in data.columns and pd.notna(row["points"]):
            points = float(row["points"])
        priority = "Medium"
        if "priority" in data.columns and str(row["priority"]).strip().title() in PRIORITIES:
            priority = str(row["priority"]).strip().title()
        description = ""
        if "description" in data.columns and pd.notna(row["description"]):
            description = str(row["description"])
        db.run("INSERT INTO tasks (project_id, title, description, points, status, priority) VALUES (?, ?, ?, ?, 'To Do', ?)",
               (project_id, title, description, points, priority))
        count = count + 1
    return count, ""


def drawer(user, org, projects, project, tasks, members, hours_per_point):
    dataset = project["dataset_project"]
    with st.sidebar:
        top = st.columns([3, 1])
        top[0].markdown('<div class="drawer-title">My account</div>', unsafe_allow_html=True)
        top[1].button("✕", key="close_menu", on_click=close_menu)
        st.markdown(ui.profile_card(user, org, project["name"]), unsafe_allow_html=True)
        st.write("")

        with st.expander("✏️  Edit profile"):
            st.text_input("Name", value=user["name"], key="edit_name")
            st.text_input("Job title", value=user["job_title"] or "", key="edit_title")
            st.selectbox("Role in this project", ROLES, index=ROLES.index(user["team_role"]), key="edit_role")
            st.text_input("Skills (separated by commas)", value=user["skills"] or "", key="edit_skills")
            st.number_input("Years of experience", min_value=0.0, max_value=60.0, step=0.5,
                            value=float(user["years_experience"] or 0.0), key="edit_exp")
            st.text_input("Mobile number with country code", value=user["contact_phone"] or "", key="edit_mobile",
                          placeholder="+91 98765 43210")
            gender_value = user["gender"] if user["gender"] in GENDERS else GENDERS[0]
            st.selectbox("Gender", GENDERS, index=GENDERS.index(gender_value), key="edit_gender")
            birth_value = date.fromisoformat(user["date_of_birth"]) if user["date_of_birth"] else None
            st.date_input("Date of birth", value=birth_value, min_value=date(1940, 1, 1), max_value=date.today(), key="edit_dob")
            st.text_input("City and country", value=user["location"] or "", key="edit_location")
            st.text_area("About me", value=user["about"] or "", key="edit_about", max_chars=300)
            st.caption("Only you can see your mobile number, gender and date of birth.")
            st.button("Save profile", type="primary", on_click=save_profile, args=(user["id"],))
            if st.session_state.get("profile_note"):
                st.info(st.session_state["profile_note"])

        with st.expander("⚙️  Settings"):
            names = {p["id"]: p["name"] for p in projects}
            ids = [p["id"] for p in projects]
            st.selectbox("Project", ids, index=ids.index(project["id"]), format_func=lambda i: names[i],
                         key="project_picker", on_change=pick_project)
            st.text_input("Create a new project", key="new_project_name", placeholder="Project name")
            st.button("Create project", on_click=add_project, args=(org["id"],))
            pid = str(project["id"])
            dataset_names = project_names()
            dataset = st.selectbox("Data the AI learns from", dataset_names,
                                   index=dataset_names.index(project["dataset_project"]), key="dataset" + pid)
            hours_per_point = st.number_input("Hours per story point", min_value=0.5, max_value=40.0,
                                              value=float(project["hours_per_point"]), step=0.5, key="hpp" + pid)

        with st.expander("🧰  Tools"):
            st.download_button("Download tasks (CSV)", data=tasks_to_csv(tasks, hours_per_point),
                               file_name="tasks.csv", mime="text/csv")
            st.markdown('<div class="help-box">Import tasks from a CSV file with the columns title, description, points and priority.</div>',
                        unsafe_allow_html=True)
            uploaded = st.file_uploader("CSV file", type="csv", key="import_file", label_visibility="collapsed")
            if uploaded is not None and st.button("Import tasks"):
                count, problem = import_tasks(uploaded, project["id"])
                if problem != "":
                    st.error(problem)
                else:
                    st.session_state["page"] = "Sprint planning"
                    st.success("Imported " + str(count) + " tasks into the backlog.")

        with st.expander("❓  Help and support"):
            st.markdown(
                '<div class="help-box"><b>Getting started</b><br>'
                "1. Ask teammates to create accounts with your invite code.<br>"
                "2. Add tasks on the Add task page and review the AI estimate.<br>"
                "3. Create a sprint on the Sprint planning page and fill it from the backlog.<br>"
                "4. Start the sprint, then start tasks on the Board and record the hours when you finish them.<br><br>"
                "<b>What does the sprint risk mean?</b><br>It is the chance that the sprint's tasks fit within the team's capacity, "
                "based on how far past estimates were off.<br><br>"
                "<b>How good is the AI estimate?</b><br>In our tests it was not more accurate than the project's typical value, "
                "so treat it as advice and change it when you know better.</div>", unsafe_allow_html=True)
            admins = [m for m in members if m["is_admin"] == 1]
            for admin in admins:
                st.markdown('<div class="help-box"><b>Workspace admin:</b> ' + admin["name"] + " (" + (admin["email"] or admin["phone"] or "no contact") + ")</div>",
                            unsafe_allow_html=True)
            st.markdown("[Report a problem](https://github.com/Manishamehal12/sprint-planning/issues)")

        with st.expander("ℹ️  Details"):
            st.markdown(
                '<div class="help-box"><b>Workspace:</b> ' + org["name"] + " (" + org["kind"] + ")<br>"
                "<b>People:</b> " + str(len(members)) + " &nbsp; <b>Projects:</b> " + str(len(projects)) + "<br>"
                "<b>AI model:</b> XGBoost per project with text features<br>"
                "<b>Training data:</b> public story point data from 16 open-source projects<br>"
                "<b>Version:</b> prototype 0.9</div>", unsafe_allow_html=True)
            if user["is_admin"] == 1:
                st.markdown('<div class="note">Invite teammates: share this code when they create their account.<br><b style="font-size:1.1rem;letter-spacing:2px">'
                            + org["invite_code"] + "</b></div>", unsafe_allow_html=True)

        st.write("")
        st.button("Log out", type="primary", on_click=log_out, key="logout_button")
    return dataset, hours_per_point


def header(user, alerts):
    with st.container(key="appheader"):
        columns = st.columns([2.4, 1.25, 0.95, 1.65, 1.15, 0.95, 0.5, 0.85, 2.15])
        columns[0].markdown(ui.brand_block(), unsafe_allow_html=True)
        for index, page in enumerate(PAGES):
            active = st.session_state["page"] == page
            columns[1 + index].button(page, key="nav_" + str(index), type="primary" if active else "secondary",
                                      on_click=go_to_page, args=(page,))
        with columns[7]:
            alerts_menu(alerts)
        with columns[8].container(key="menubutton"):
            opened = st.session_state.get("menu_open", False)
            st.button(("✕  " if opened else "☰  ") + user["name"], key="menu_button", on_click=toggle_menu)


def main_app(user):
    st.markdown(ui.HEADER_CSS, unsafe_allow_html=True)
    if st.session_state.get("menu_open", False):
        st.markdown(ui.MENU_OPEN_CSS, unsafe_allow_html=True)
    org = db.get_org(user["org_id"])
    projects = db.list_projects(org["id"])
    project_ids = [p["id"] for p in projects]
    if st.session_state.get("project_id") not in project_ids:
        st.session_state["project_id"] = project_ids[0]
    project = [p for p in projects if p["id"] == st.session_state["project_id"]][0]

    defaults = {
        "page": PAGES[0],
        "new_points": 3.0,
        "new_priority": "Medium",
        "new_has_due": False,
        "new_due": date.today() + timedelta(days=7),
        "sprint_name": "Sprint 1",
        "sprint_start": date.today(),
        "sprint_end": date.today() + timedelta(days=13),
        "safety_level": "Aim for an 80% chance",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    members = db.list_users(org["id"])
    tasks = get_tasks(project["id"])
    sprint = current_sprint(project["id"])
    hours_per_point = float(project["hours_per_point"])
    dataset = project["dataset_project"]
    alerts = get_alerts(tasks, members, sprint, hours_per_point)

    header(user, alerts)
    if st.session_state.get("menu_open", False):
        dataset, hours_per_point = drawer(user, org, projects, project, tasks, members, hours_per_point)
        if (dataset, hours_per_point) != (project["dataset_project"], project["hours_per_point"]):
            db.run("UPDATE projects SET dataset_project = ?, hours_per_point = ? WHERE id = ?",
                   (dataset, hours_per_point, project["id"]))

    sprint_text = "No active sprint"
    if sprint is not None:
        sprint_text = sprint["name"] + " (" + sprint["status"].lower() + ")"

    def head(title, subtitle):
        st.markdown(ui.page_head(title, subtitle, org["name"], project["name"], sprint_text), unsafe_allow_html=True)

    page = st.session_state["page"]
    if page == PAGES[0]:
        head("Dashboard", "How " + project["name"] + " is going.")
        stats_row(tasks, hours_per_point)
        dashboard_tab(project, tasks, members, hours_per_point, sprint)
    elif page == PAGES[1]:
        head("Board", "Move work from To Do to Done and record the hours it took.")
        board_tab(tasks, hours_per_point, sprint)
    elif page == PAGES[2]:
        head("Sprint planning", "Plan the next sprint from the backlog and check its risk.")
        sprint_tab(project, tasks, members, hours_per_point, sprint)
    elif page == PAGES[3]:
        head("Add task", "Describe a task and let the AI suggest an estimate you can review.")
        add_task_tab(dataset, members, hours_per_point)
    else:
        head("Team", "Everyone in " + org["name"] + " and how much they can work on this project.")
        team_tab(user, members, tasks, hours_per_point)


current_user = None
if "user_id" in st.session_state:
    current_user = db.get_user(st.session_state["user_id"])

if current_user is None:
    identity = google_identity()
    if identity is not None and "pending_identity" not in st.session_state:
        existing = db.get_user_by_email(identity["email"]) if identity["email"] else None
        if existing is not None:
            start_session(existing["id"])
            st.rerun()
        else:
            st.session_state["pending_identity"] = {"provider": "google", "email": identity["email"],
                                                    "name": identity["name"], "phone": ""}
    if "pending_identity" in st.session_state:
        complete_profile_page()
    else:
        login_page()
else:
    main_app(current_user)