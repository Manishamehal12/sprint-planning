import math
from datetime import datetime, timedelta

import altair as alt
import pandas as pd
import streamlit as st

import sprint_db as db
import sprint_ui as ui
from estimator import estimate_task, project_names

ROLES = ["Developer", "Tester", "Designer", "Scrum Master", "Product Owner"]
STATUSES = ["To Do", "In Progress", "Done"]
STATUS_KEYS = {"To Do": "todo", "In Progress": "progress", "Done": "done"}
ACCOUNT_TYPES = ["Company", "School or college", "Student project", "Freelancer", "Other"]
ORG_LABELS = {
    "Company": "Company name",
    "School or college": "School or college name",
    "Student project": "University or group name",
    "Freelancer": "Your business or team name",
    "Other": "Organization name",
}

st.set_page_config(page_title="Sprint Planner", page_icon="✅", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)
db.setup_database()


def start_session(user_id):
    st.session_state["user_id"] = user_id
    st.session_state.pop("project_id", None)


def log_out():
    for key in list(st.session_state.keys()):
        del st.session_state[key]


def check_registration(name, email, password, confirm, org_name, project_name, invite, creating):
    if name.strip() == "":
        return "Please enter your full name."
    if "@" not in email or "." not in email.split("@")[-1]:
        return "Please enter a valid email address."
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
    team_role = st.selectbox("Your role in the team", ROLES, key="reg_role")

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
        problem = check_registration(name, email, password, confirm, org_name, project_name, invite, creating)
        if problem != "":
            st.error(problem)
        elif creating:
            start_session(db.create_workspace_and_user(name, email, password, team_role, org_name, kind, project_name))
            st.rerun()
        else:
            user_id = db.join_workspace_and_user(name, email, password, team_role, invite)
            if user_id is None:
                st.error("That invite code was not found. Please check it with your team admin.")
            else:
                start_session(user_id)
                st.rerun()


def login_page():
    st.markdown(ui.HIDE_SIDEBAR, unsafe_allow_html=True)
    left, right = st.columns([5, 6], gap="large")
    with left:
        st.markdown(ui.auth_brand(), unsafe_allow_html=True)
    with right:
        with st.container(key="auth-card"):
            tab_login, tab_register = st.tabs(["Log in", "Create account"])
            with tab_login:
                login_form()
            with tab_register:
                register_form()


def start_task(task_id):
    db.run("UPDATE tasks SET status = 'In Progress', started_at = ? WHERE id = ?",
           (datetime.now().isoformat(), task_id))


def finish_task(task_id):
    hours = st.session_state["hours" + str(task_id)]
    db.run("UPDATE tasks SET status = 'Done', finished_at = ?, actual_hours = ? WHERE id = ?",
           (datetime.now().isoformat(), hours, task_id))


def suggest_estimate(dataset):
    title = st.session_state["new_title"]
    description = st.session_state["new_description"]
    if title.strip() == "" and description.strip() == "":
        st.session_state["suggestion_note"] = "Type a title or a description first."
        return
    points, median, reasons = estimate_task(dataset, title, description)
    st.session_state["new_points"] = max(0.5, round(points * 2) / 2)
    words = ", ".join([word for word, value in reasons[:3]])
    note = "AI suggestion: " + str(round(points, 1)) + " story points (typical task in this project: " + str(median) + ")."
    if words != "":
        note = note + " Main words: " + words + "."
    st.session_state["suggestion_note"] = note + " This is advice, please review it."


def add_task():
    title = st.session_state["new_title"].strip()
    if title == "":
        st.session_state["added_note"] = "Please give the task a title."
        return
    db.run("INSERT INTO tasks (project_id, title, description, points, assignee_id, status) VALUES (?, ?, ?, ?, ?, 'To Do')",
           (st.session_state["project_id"], title, st.session_state["new_description"],
            st.session_state["new_points"], st.session_state["new_assignee"]))
    st.session_state["new_title"] = ""
    st.session_state["new_description"] = ""
    st.session_state["new_points"] = 3.0
    st.session_state["suggestion_note"] = ""
    st.session_state["added_note"] = "Task added to the board."


def add_project(org_id):
    name = st.session_state["new_project_name"].strip()
    if name == "":
        return
    st.session_state["project_id"] = db.create_project(org_id, name)
    st.session_state["new_project_name"] = ""


def show_card(task, hours_per_point):
    estimated_hours = round(task["points"] * hours_per_point, 1)
    pills = ui.pill("⚡ " + str(task["points"]) + " points") + ui.pill("⏱ about " + str(estimated_hours) + " h")
    if task["status"] == "Done":
        pills = ui.pill("✅ took " + str(task["actual_hours"]) + " h", good=True) + ui.pill("estimated " + str(estimated_hours) + " h")

    with st.container(key="card-" + STATUS_KEYS[task["status"]] + "-" + str(task["id"])):
        st.markdown(ui.task_top(task["title"], task["member_name"], task["member_role"], pills),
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


def dashboard_tab(tasks, members, hours_per_point, hours_per_week):
    done = [t for t in tasks if t["status"] == "Done"]
    left = [t for t in tasks if t["status"] != "Done"]
    hours_left = round(sum([t["points"] for t in left]) * hours_per_point, 1)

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
                weeks = hours_left / (len(members) * hours_per_week)
                finish = datetime.now() + timedelta(days=math.ceil(weeks * 7))
                st.markdown('<div class="big">' + finish.strftime("%d %b %Y") + "</div>", unsafe_allow_html=True)
                st.markdown('<div class="muted">about ' + str(round(weeks, 1)) + " weeks for " + str(len(members))
                            + " people working " + str(int(hours_per_week)) + " hours a week each.</div>",
                            unsafe_allow_html=True)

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

    if len(done) > 0:
        with st.container(key="panel-accuracy"):
            st.markdown('<div class="section-title">Estimated versus actual hours (finished tasks)</div>',
                        unsafe_allow_html=True)
            rows = []
            for t in done:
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


def board_tab(tasks, hours_per_point):
    if len(tasks) == 0:
        st.info("No tasks yet. Open the Add task tab to create the first one.")
    board = st.columns(3)
    for column, status in zip(board, STATUSES):
        with column:
            mine = [t for t in tasks if t["status"] == status]
            st.markdown(ui.column_header(status, len(mine)), unsafe_allow_html=True)
            for task in mine:
                show_card(task, hours_per_point)


def add_task_tab(dataset, members):
    names = {m["id"]: m["name"] + " (" + m["team_role"] + ")" for m in members}
    with st.container(key="panel-add"):
        st.markdown('<div class="section-title">Add a task</div>', unsafe_allow_html=True)
        st.text_input("Task title", key="new_title")
        st.text_area("Task description", key="new_description")
        st.button("✨ Suggest estimate with AI", on_click=suggest_estimate, args=(dataset,))
        if st.session_state.get("suggestion_note"):
            st.info(st.session_state["suggestion_note"])
        columns = st.columns(2)
        columns[0].number_input("Story points (change it if you disagree)", min_value=0.5, step=0.5, key="new_points")
        columns[1].selectbox("Assign to", options=[None] + list(names.keys()),
                             format_func=lambda i: "Unassigned" if i is None else names[i], key="new_assignee")
        st.button("Add task", type="primary", on_click=add_task)
        if st.session_state.get("added_note"):
            st.success(st.session_state["added_note"])


def team_tab(members, tasks, hours_per_point):
    st.info("Teammates join by creating an account with your workspace invite code. Admins can find the code in the sidebar.")
    grid = st.columns(3)
    for index, m in enumerate(members):
        mine = [t for t in tasks if t["assignee_id"] == m["id"]]
        finished = [t for t in mine if t["status"] == "Done"]
        spent = round(sum([t["actual_hours"] for t in finished]), 1)
        left = round(sum([t["points"] for t in mine if t["status"] != "Done"]) * hours_per_point, 1)
        grid[index % 3].markdown(ui.member_card(m["name"], m["team_role"], len(mine), len(finished), spent, left),
                                 unsafe_allow_html=True)


def main_app(user):
    org = db.get_org(user["org_id"])
    projects = db.list_projects(org["id"])
    project_ids = [p["id"] for p in projects]
    if st.session_state.get("project_id") not in project_ids:
        st.session_state["project_id"] = project_ids[0]
    names = {p["id"]: p["name"] for p in projects}

    st.sidebar.markdown(ui.sidebar_logo(), unsafe_allow_html=True)
    st.sidebar.markdown(ui.user_chip(user["name"], user["email"], user["team_role"], user["is_admin"] == 1),
                        unsafe_allow_html=True)
    st.sidebar.markdown(ui.workspace_box(org["name"], org["kind"]), unsafe_allow_html=True)
    st.sidebar.selectbox("Project", project_ids, format_func=lambda i: names[i], key="project_id")
    with st.sidebar.expander("➕ New project"):
        st.text_input("Project name", key="new_project_name")
        st.button("Create project", on_click=add_project, args=(org["id"],))

    project = [p for p in db.list_projects(org["id"]) if p["id"] == st.session_state["project_id"]][0]
    pid = str(project["id"])
    dataset_names = project_names()
    dataset = st.sidebar.selectbox("Data the AI learns from", dataset_names,
                                   index=dataset_names.index(project["dataset_project"]), key="dataset" + pid)
    hours_per_point = st.sidebar.number_input("Hours per story point", min_value=0.5, max_value=40.0,
                                              value=float(project["hours_per_point"]), step=0.5, key="hpp" + pid)
    hours_per_week = st.sidebar.number_input("Working hours per person per week", min_value=1.0, max_value=80.0,
                                             value=float(project["hours_per_week"]), step=1.0, key="hpw" + pid)
    if (dataset, hours_per_point, hours_per_week) != (project["dataset_project"], project["hours_per_point"], project["hours_per_week"]):
        db.run("UPDATE projects SET dataset_project = ?, hours_per_point = ?, hours_per_week = ? WHERE id = ?",
               (dataset, hours_per_point, hours_per_week, project["id"]))

    if user["is_admin"] == 1:
        st.sidebar.markdown('<div class="note">Invite teammates: share this code when they create their account.<br><b style="font-size:1.1rem;letter-spacing:2px">'
                            + org["invite_code"] + "</b></div>", unsafe_allow_html=True)
    st.sidebar.markdown('<div class="note">AI estimates are advice for the team to review. In our tests they were not '
                        "more accurate than a simple project median, so please adjust them when you know better.</div>",
                        unsafe_allow_html=True)
    st.sidebar.write("")
    st.sidebar.button("Log out", on_click=log_out)

    if "new_points" not in st.session_state:
        st.session_state["new_points"] = 3.0

    members = db.list_users(org["id"])
    tasks = get_tasks(project["id"])

    st.markdown(ui.hero("AI-assisted effort estimation and sprint planning for Agile teams.",
                        [org["name"], project["name"]]), unsafe_allow_html=True)
    stats_row(tasks, hours_per_point)

    tab_dashboard, tab_board, tab_add, tab_team = st.tabs(["📊 Dashboard", "🗂 Board", "➕ Add task", "👥 Team"])
    with tab_dashboard:
        dashboard_tab(tasks, members, hours_per_point, hours_per_week)
    with tab_board:
        board_tab(tasks, hours_per_point)
    with tab_add:
        add_task_tab(dataset, members)
    with tab_team:
        team_tab(members, tasks, hours_per_point)


current_user = None
if "user_id" in st.session_state:
    current_user = db.get_user(st.session_state["user_id"])

if current_user is None:
    login_page()
else:
    main_app(current_user)
