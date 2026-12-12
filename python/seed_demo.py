import random
from datetime import date, datetime, timedelta

import sprint_db as db

DEMO_EMAIL = "asha.demo@example.com"

db.setup_database()
if db.get_user_by_email(DEMO_EMAIL) is not None:
    print("Demo data already exists. Log in with " + DEMO_EMAIL + " and the password demo12345.")
    raise SystemExit

owner = db.create_workspace_and_user("Asha Verma", DEMO_EMAIL, "demo12345", "Product Owner", "Demo University",
                                     "School or college", "Smart Campus App", "Project Lead", "Planning, Python")
org = db.get_org(db.get_user(owner)["org_id"])
project_id = db.list_projects(org["id"])[0]["id"]
developer = db.join_workspace_and_user("Ravi Kumar", "ravi.demo@example.com", "demo12345", "Developer", org["invite_code"],
                                       "Software Developer", "Python, SQL")
tester = db.join_workspace_and_user("Meera Shah", "meera.demo@example.com", "demo12345", "Tester", org["invite_code"],
                                    "QA Engineer", "Testing")
db.run("UPDATE users SET hours_per_week = 15 WHERE id = ?", (tester,))

today = date.today()
old_sprint = db.run("INSERT INTO sprints (project_id, name, start_date, end_date, status, created_at) VALUES (?, ?, ?, ?, 'Completed', ?)",
                    (project_id, "Sprint 1", (today - timedelta(days=28)).isoformat(), (today - timedelta(days=15)).isoformat(),
                     datetime.now().isoformat()))
new_sprint = db.run("INSERT INTO sprints (project_id, name, start_date, end_date, status, created_at) VALUES (?, ?, ?, ?, 'Active', ?)",
                    (project_id, "Sprint 2", (today - timedelta(days=6)).isoformat(), (today + timedelta(days=7)).isoformat(),
                     datetime.now().isoformat()))

random.seed(7)


def add_task(title, points, priority, person, status, sprint, due=None, finished_days_ago=None, hours=None):
    finished = None
    started = None
    if finished_days_ago is not None:
        finished = (datetime.now() - timedelta(days=finished_days_ago)).isoformat()
    if status != "To Do":
        started = (datetime.now() - timedelta(days=(finished_days_ago or 0) + 1)).isoformat()
    ai = None
    if status == "Done":
        ai = round(points * random.uniform(0.7, 1.4), 1)
    db.run("INSERT INTO tasks (project_id, title, description, points, assignee_id, status, started_at, finished_at, actual_hours, "
           "priority, due_date, sprint_id, ai_estimate, ai_low, ai_high, median_estimate) "
           "VALUES (?, ?, '', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
           (project_id, title, points, person, status, started, finished, hours, priority, due, sprint, ai,
            max(0.5, ai - 2.5) if ai else None, ai + 2.5 if ai else None, 3.0 if ai else None))


add_task("Set up the database", 5, "High", developer, "Done", old_sprint, finished_days_ago=20, hours=18)
add_task("Design the login screen", 3, "High", developer, "Done", old_sprint, finished_days_ago=18, hours=9)
add_task("Write the requirements document", 5, "Medium", owner, "Done", old_sprint, finished_days_ago=16, hours=22)
add_task("Build the timetable page", 5, "High", developer, "Done", new_sprint, finished_days_ago=4, hours=16)
add_task("Add notifications", 3, "High", developer, "Done", new_sprint, finished_days_ago=2, hours=10)
add_task("Create the attendance report", 3, "Medium", tester, "In Progress", new_sprint, due=(today + timedelta(days=3)).isoformat())
add_task("Test the timetable page", 2, "Medium", tester, "To Do", new_sprint, due=(today - timedelta(days=1)).isoformat())
add_task("Build the events calendar", 5, "High", developer, "To Do", new_sprint)
add_task("Add dark mode", 3, "Low", developer, "To Do", None)
add_task("Prepare the final presentation", 5, "Medium", owner, "To Do", None)
add_task("Write the user guide", 2, "Low", owner, "To Do", None)

print("Demo data created.")
print("Log in with " + DEMO_EMAIL + " and the password demo12345.")
print("The tasks, hours and AI records are simulated for demonstration. Please say so when you present.")