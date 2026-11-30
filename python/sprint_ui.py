import html

COLORS = ["#2563eb", "#7c3aed", "#db2777", "#ea580c", "#059669", "#0891b2"]

ROLE_STYLES = {
    "Developer": ("#dbeafe", "#1d4ed8"),
    "Tester": ("#fef3c7", "#b45309"),
    "Designer": ("#fce7f3", "#be185d"),
    "Scrum Master": ("#ede9fe", "#6d28d9"),
    "Product Owner": ("#d1fae5", "#047857"),
}

PRIORITY_STYLES = {"High": ("#fee2e2", "#b91c1c"), "Medium": ("#fef3c7", "#b45309"), "Low": ("#dcfce7", "#15803d")}

RISK_STYLES = {"Low risk": ("#d1fae5", "#047857"), "Medium risk": ("#fef3c7", "#b45309"), "High risk": ("#fee2e2", "#b91c1c")}

STATUS_COLORS = {"To Do": "#94a3b8", "In Progress": "#f59e0b", "Done": "#10b981"}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, .stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp h1, .stApp h2, .stApp h3 {
    font-family: "Inter", -apple-system, "Segoe UI", Roboto, sans-serif;
}
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] { display: none; }
header[data-testid="stHeader"] { background: transparent; }
.stApp { background: #f1f5f9; }
.block-container { padding-top: 1.2rem; max-width: 1280px; }
section[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e2e8f0; }

.hero {
    background: linear-gradient(120deg, #1e3a8a 0%, #2563eb 55%, #06b6d4 100%);
    border-radius: 22px; padding: 30px 40px; color: #ffffff;
    display: flex; align-items: center; justify-content: space-between;
    box-shadow: 0 14px 34px rgba(37, 99, 235, 0.28); margin-bottom: 22px;
}
.hero h1 { color: #ffffff; font-size: 2.3rem; font-weight: 800; margin: 0; padding: 0; letter-spacing: -0.5px; }
.hero p { color: #dbeafe; font-size: 1.02rem; margin: 8px 0 14px 0; max-width: 520px; }
.hero .tag {
    display: inline-block; background: rgba(255,255,255,0.18); color: #ffffff;
    padding: 4px 12px; border-radius: 999px; font-size: 0.78rem; font-weight: 600; margin-right: 8px;
}

.stat {
    background: #ffffff; border-radius: 18px; padding: 18px 20px;
    box-shadow: 0 2px 12px rgba(15, 23, 42, 0.07); display: flex; align-items: center; gap: 14px;
}
.stat .icon {
    width: 50px; height: 50px; border-radius: 14px; display: flex;
    align-items: center; justify-content: center; font-size: 24px;
}
.stat .num { font-size: 1.75rem; font-weight: 800; color: #0f172a; line-height: 1.1; }
.stat .lbl { color: #64748b; font-size: 0.85rem; font-weight: 500; }

.colhead { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 1.05rem; color: #0f172a; margin: 10px 0 12px 2px; }
.colhead .dot { width: 11px; height: 11px; border-radius: 50%; }
.colhead .count { background: #e2e8f0; color: #475569; border-radius: 999px; padding: 1px 10px; font-size: 0.8rem; }

[class*="st-key-card"] {
    background: #ffffff; border-radius: 16px; padding: 16px 18px;
    box-shadow: 0 2px 12px rgba(15, 23, 42, 0.08); margin-bottom: 12px;
}
[class*="st-key-card-todo"] { border-left: 6px solid #94a3b8; }
[class*="st-key-card-progress"] { border-left: 6px solid #f59e0b; }
[class*="st-key-card-done"] { border-left: 6px solid #10b981; }
[class*="st-key-panel"] {
    background: #ffffff; border-radius: 18px; padding: 22px 26px 26px 26px;
    box-shadow: 0 2px 12px rgba(15, 23, 42, 0.07); margin-bottom: 16px;
}
.task-title { font-weight: 700; color: #0f172a; font-size: 1rem; margin-bottom: 8px; }
.task-meta { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; color: #475569; font-size: 0.85rem; flex-wrap: wrap; }
.pill { display: inline-block; background: #f1f5f9; color: #334155; border-radius: 8px; padding: 3px 10px; font-size: 0.78rem; font-weight: 600; margin-right: 6px; }
.pill.good { background: #d1fae5; color: #047857; }
.pill.bad { background: #fee2e2; color: #b91c1c; }
.cap { height: 16px; background: #e2e8f0; border-radius: 999px; overflow: hidden; margin: 8px 0 6px 0; }
.cap > div { height: 100%; border-radius: 999px; }
.sprint-title { font-weight: 800; font-size: 1.35rem; color: #0f172a; }
.badge { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 0.72rem; font-weight: 600; }
.avatar {
    display: inline-flex; align-items: center; justify-content: center; border-radius: 50%;
    color: #ffffff; font-weight: 700; font-size: 0.78rem;
}
.member-card { background: #ffffff; border-radius: 18px; padding: 20px; box-shadow: 0 2px 12px rgba(15,23,42,0.07); margin-bottom: 14px; }
.member-card .name { font-weight: 700; font-size: 1.05rem; color: #0f172a; margin-top: 10px; }
.member-card .row { display: flex; justify-content: space-between; color: #475569; font-size: 0.85rem; margin-top: 8px; }
.member-card .row b { color: #0f172a; }
.pbar { height: 14px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }
.pbar > div { height: 100%; background: linear-gradient(90deg, #2563eb, #06b6d4); border-radius: 999px; }
.section-title { font-weight: 700; font-size: 1.1rem; color: #0f172a; margin-bottom: 4px; }
.muted { color: #64748b; font-size: 0.9rem; }
.big { font-size: 1.9rem; font-weight: 800; color: #0f172a; }
.logo { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 1.25rem; color: #0f172a; margin-bottom: 6px; }
.note { background: #eff6ff; color: #1e40af; border-radius: 12px; padding: 12px 14px; font-size: 0.82rem; margin-top: 14px; }

.stButton > button { border-radius: 10px; font-weight: 600; border: 1px solid #cbd5e1; }
.stButton > button[kind="primary"] { background: linear-gradient(120deg, #2563eb, #0891b2); border: none; color: #ffffff; }
[role="tablist"] { gap: 10px; border-bottom: none; margin-bottom: 10px; }
[data-testid="stTab"], .stTabs [data-baseweb="tab"] {
    background: #ffffff; border-radius: 12px; padding: 10px 22px; box-shadow: 0 1px 6px rgba(15, 23, 42, 0.06);
}
[data-testid="stTab"] p { font-weight: 600; color: #334155; }
[data-testid="stTab"][aria-selected="true"] { background: #2563eb; }
[data-testid="stTab"][aria-selected="true"] p { color: #ffffff; }
.react-aria-SelectionIndicator, .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

.auth-brand {
    background: linear-gradient(150deg, #1e3a8a 0%, #2563eb 60%, #06b6d4 100%); color: #ffffff;
    border-radius: 26px; padding: 44px 42px; min-height: 690px;
    box-shadow: 0 16px 40px rgba(37, 99, 235, 0.3);
}
.auth-brand .brandline { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 1.3rem; margin-bottom: 38px; }
.auth-brand h2 { color: #ffffff; font-size: 2.1rem; font-weight: 800; line-height: 1.2; margin: 0 0 14px 0; padding: 0; letter-spacing: -0.5px; }
.auth-brand p { color: #dbeafe; font-size: 1.02rem; margin: 0 0 26px 0; }
.auth-brand .feature { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; font-weight: 500; }
.auth-brand .feature span.tick {
    width: 26px; height: 26px; border-radius: 50%; background: rgba(255,255,255,0.22);
    display: inline-flex; align-items: center; justify-content: center; font-size: 0.85rem; flex-shrink: 0;
}
.auth-brand .art { margin-top: 34px; opacity: 0.96; }
[class*="st-key-auth-card"] {
    background: #ffffff; border-radius: 24px; padding: 34px 38px 38px 38px; min-height: 600px;
    box-shadow: 0 12px 36px rgba(15, 23, 42, 0.1);
}
.user-chip { display: flex; align-items: center; gap: 10px; margin: 4px 0 8px 0; }
.user-chip .who { font-weight: 700; color: #0f172a; font-size: 0.95rem; line-height: 1.2; }
.user-chip .mail { color: #64748b; font-size: 0.78rem; }
.workspace-box { background: #f1f5f9; border-radius: 12px; padding: 10px 12px; margin-bottom: 10px; font-size: 0.82rem; color: #475569; }
.workspace-box b { color: #0f172a; font-size: 0.95rem; }
button[data-testid="stPopoverButton"] { width: 100%; border-radius: 12px; font-weight: 600; background: #ffffff; box-shadow: 0 1px 6px rgba(15, 23, 42, 0.08); }
.est-row { display: flex; gap: 14px; margin: 10px 0 4px 0; }
.est-box { flex: 1; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 14px; padding: 14px 16px; }
.est-box.rec { border-color: #10b981; background: #f0fdf4; }
.crumbs { display: flex; align-items: center; gap: 10px; color: #475569; font-size: 0.95rem; padding: 8px 2px; }
.crumbs b { color: #0f172a; }
.crumbs .sep { color: #cbd5e1; }
.profile-top { display: flex; align-items: center; gap: 14px; margin-bottom: 10px; }
.profile-top .pname { font-weight: 800; font-size: 1.15rem; color: #0f172a; line-height: 1.2; }
.profile-top .pmail { color: #64748b; font-size: 0.85rem; }
.profile-row { display: flex; justify-content: space-between; gap: 18px; padding: 8px 0; border-top: 1px solid #f1f5f9; font-size: 0.88rem; }
.profile-row span { color: #64748b; }
.profile-row b { color: #0f172a; text-align: right; }
</style>
"""

HEADER_CSS = """
<style>
header[data-testid="stHeader"] { display: none; }
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] { display: none; }
section[data-testid="stSidebar"] {
    background: #ffffff; border-right: 1px solid #e2e8f0; box-shadow: 6px 0 28px rgba(15, 23, 42, 0.08);
}
section[data-testid="stSidebar"] > div { padding-top: 0.5rem; }
.block-container { padding-top: 5.6rem; }
[class*="st-key-appheader"] {
    position: fixed; top: 0; left: 0; right: 0; z-index: 999; background: #ffffff;
    padding: 10px 36px; border-bottom: 1px solid #e2e8f0; box-shadow: 0 2px 16px rgba(15, 23, 42, 0.07);
}
[class*="st-key-appheader"] [data-testid="stHorizontalBlock"] { align-items: center; max-width: 1280px; margin: 0 auto; gap: 0.4rem; }
[class*="st-key-nav_"] button {
    background: transparent; border: none; color: #475569; font-weight: 600; width: 100%; border-radius: 10px; white-space: nowrap;
}
[class*="st-key-nav_"] button:hover { background: #eff6ff; color: #1d4ed8; }
[class*="st-key-nav_"] button[kind="primary"] { background: #2563eb; color: #ffffff; }
[class*="st-key-menubutton"] button { width: 100%; white-space: nowrap; border-radius: 12px; font-weight: 600; background: #ffffff; box-shadow: 0 1px 6px rgba(15, 23, 42, 0.08); }
[class*="st-key-appheader"] button[data-testid="stPopoverButton"] { white-space: nowrap; }
.brand { display: flex; align-items: center; gap: 12px; }
.brand svg { flex-shrink: 0; }
.brand .title { font-weight: 800; font-size: 1.25rem; color: #0f172a; white-space: nowrap; }
.crumb-line { color: #64748b; font-size: 0.85rem; margin-bottom: 6px; }
.crumb-line b { color: #334155; }
.page-head { margin: 2px 0 16px 0; }
.page-head h2 { font-size: 1.7rem; font-weight: 800; color: #0f172a; margin: 0; padding: 0; letter-spacing: -0.4px; }
.page-head p { color: #64748b; margin: 4px 0 0 0; font-size: 0.98rem; }
.drawer-title { font-weight: 800; font-size: 1.05rem; color: #0f172a; margin: 4px 0 8px 0; }
.help-box { font-size: 0.88rem; color: #334155; line-height: 1.5; }
</style>
"""

MENU_OPEN_CSS = """
<style>
section[data-testid="stSidebar"], section[data-testid="stSidebar"][aria-expanded="false"], section[data-testid="stSidebar"][aria-expanded="true"] {
    position: fixed !important; top: 0 !important; left: 0 !important; height: 100vh !important;
    width: 360px !important; min-width: 360px !important; max-width: 360px !important;
    transform: none !important; margin-left: 0 !important; visibility: visible !important; opacity: 1 !important;
    display: block !important; z-index: 1000001; overflow-y: auto;
}
section[data-testid="stSidebar"] > div { width: 100% !important; transform: none !important; margin-left: 0 !important; }
</style>
"""

SOCIAL_CSS = """
<style>
[class*="st-key-social_"], [class*="st-key-social_"] [data-testid="stButton"], [class*="st-key-social_"] > div { width: 100% !important; }
[class*="st-key-social_"] button {
    width: 100% !important; border-radius: 12px; padding: 10px 14px; font-weight: 600; border: 1px solid #cbd5e1;
    background: #ffffff; color: #0f172a; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
}
[class*="st-key-social_"] button:hover { border-color: #2563eb; color: #1d4ed8; }
[class*="st-key-social_apple"] button { background: #0f172a; color: #ffffff; border-color: #0f172a; }
[class*="st-key-social_apple"] button:disabled { background: #e2e8f0; color: #64748b; border-color: #e2e8f0; }
[class*="st-key-social_google"] button::before {
    content: ""; display: inline-block; width: 20px; height: 20px; margin-right: 10px; vertical-align: middle;
    background: url("data:image/svg+xml;utf8,GOOGLE_SVG") no-repeat center / contain;
}
.or-line { display: flex; align-items: center; gap: 12px; color: #94a3b8; font-size: 0.85rem; margin: 16px 0 8px 0; }
.or-line::before, .or-line::after { content: ""; flex: 1; height: 1px; background: #e2e8f0; }
.demo-banner { background: #fef3c7; color: #92400e; border-radius: 12px; padding: 10px 14px; font-size: 0.85rem; margin: 8px 0; }
</style>
""".replace("GOOGLE_SVG", "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'><path fill='%23FFC107' d='M43.6 20.1H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 8 3l5.7-5.7C34 6.1 29.3 4 24 4 13 4 4 13 4 24s9 20 20 20 20-9 20-20c0-1.3-.1-2.6-.4-3.9z'/><path fill='%23FF3D00' d='M6.3 14.7l6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 8 3l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z'/><path fill='%234CAF50' d='M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-7.9l-6.5 5C9.5 39.6 16.2 44 24 44z'/><path fill='%231976D2' d='M43.6 20.1H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.6-.4-3.9z'/></svg>")


HIDE_SIDEBAR = """
<style>
section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] { display: none; }
</style>
"""

HERO_SVG = """
<svg width="330" height="150" viewBox="0 0 330 150" xmlns="http://www.w3.org/2000/svg">
<rect x="4" y="8" width="98" height="134" rx="14" fill="rgba(255,255,255,0.16)"/>
<rect x="116" y="8" width="98" height="134" rx="14" fill="rgba(255,255,255,0.16)"/>
<rect x="228" y="8" width="98" height="134" rx="14" fill="rgba(255,255,255,0.16)"/>
<rect x="14" y="22" width="78" height="34" rx="8" fill="#ffffff"/>
<rect x="22" y="31" width="44" height="6" rx="3" fill="#94a3b8"/>
<rect x="22" y="42" width="28" height="6" rx="3" fill="#cbd5e1"/>
<rect x="14" y="64" width="78" height="34" rx="8" fill="#ffffff"/>
<rect x="22" y="73" width="52" height="6" rx="3" fill="#94a3b8"/>
<rect x="22" y="84" width="34" height="6" rx="3" fill="#cbd5e1"/>
<rect x="126" y="22" width="78" height="34" rx="8" fill="#ffffff"/>
<rect x="134" y="31" width="48" height="6" rx="3" fill="#f59e0b"/>
<rect x="134" y="42" width="30" height="6" rx="3" fill="#cbd5e1"/>
<rect x="238" y="22" width="78" height="34" rx="8" fill="#ffffff"/>
<rect x="246" y="31" width="40" height="6" rx="3" fill="#10b981"/>
<rect x="246" y="42" width="26" height="6" rx="3" fill="#cbd5e1"/>
<circle cx="296" cy="39" r="9" fill="#10b981"/>
<path d="M291 39 l4 4 l7 -8" stroke="#ffffff" stroke-width="2.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
<rect x="238" y="64" width="78" height="34" rx="8" fill="#ffffff"/>
<rect x="246" y="73" width="54" height="6" rx="3" fill="#10b981"/>
<rect x="246" y="84" width="30" height="6" rx="3" fill="#cbd5e1"/>
<polyline points="126,126 150,112 172,118 196,96" stroke="#ffffff" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="196" cy="96" r="5" fill="#ffffff"/>
</svg>
"""

LOGO_SVG = """
<svg width="36" height="36" viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2563eb"/><stop offset="1" stop-color="#06b6d4"/></linearGradient></defs>
<rect width="36" height="36" rx="10" fill="url(#g)"/>
<path d="M10 19 l5 5 l11 -12" stroke="#ffffff" stroke-width="3.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def initials(name):
    letters = "".join([part[0] for part in name.split()[:2]])
    if letters == "":
        return "?"
    return letters.upper()


def avatar(name, size=30):
    color = COLORS[sum([ord(c) for c in name]) % len(COLORS)]
    return ('<span class="avatar" style="background:' + color + ";width:" + str(size) + "px;height:"
            + str(size) + "px;font-size:" + str(int(size * 0.4)) + 'px">' + html.escape(initials(name)) + "</span>")


def role_badge(role):
    background, color = ROLE_STYLES.get(role, ("#e2e8f0", "#334155"))
    return '<span class="badge" style="background:' + background + ";color:" + color + '">' + html.escape(role) + "</span>"


def hero(subtitle, tags):
    tag_html = "".join(['<span class="tag">' + html.escape(t) + "</span>" for t in tags])
    return ('<div class="hero"><div><h1>Sprint Planner</h1><p>' + html.escape(subtitle) + "</p>"
            + tag_html + "</div><div>" + HERO_SVG + "</div></div>")


def auth_brand():
    features = ["AI-assisted effort estimates you can review",
                "Task board with time tracking for your team",
                "Dashboard with progress and finish-date forecast",
                "Your own workspace for every company, school or project"]
    items = "".join(['<div class="feature"><span class="tick">✓</span><span>' + f + "</span></div>" for f in features])
    return ('<div class="auth-brand"><div class="brandline">' + LOGO_SVG + "<span>Sprint Planner</span></div>"
            "<h2>Plan smarter sprints with your team.</h2>"
            "<p>Estimate effort, assign work, track time and see when your project will finish.</p>"
            + items + '<div class="art">' + HERO_SVG + "</div></div>")


def user_chip(name, email, role, is_admin):
    badges = role_badge(role)
    if is_admin:
        badges = badges + ' <span class="badge" style="background:#fee2e2;color:#b91c1c">Admin</span>'
    return ('<div class="user-chip">' + avatar(name, 40) + '<div><div class="who">' + html.escape(name)
            + '</div><div class="mail">' + html.escape(email) + "</div></div></div>" + badges)


def brand_block():
    return '<div class="brand">' + LOGO_SVG + '<div class="title">Sprint Planner</div></div>'


def page_head(title, subtitle, org_name, project_name, sprint_text):
    return ('<div class="crumb-line">🏢 <b>' + html.escape(org_name) + "</b> &nbsp;/&nbsp; 📁 " + html.escape(project_name)
            + " &nbsp;·&nbsp; " + html.escape(sprint_text) + '</div><div class="page-head"><h2>' + html.escape(title)
            + "</h2><p>" + html.escape(subtitle) + "</p></div>")


def crumbs(org_name, project_name):
    return ('<div class="crumbs">🏢 <b>' + html.escape(org_name) + '</b><span class="sep">/</span>📁 '
            + html.escape(project_name) + "</div>")


def estimate_compare(result):
    def box(title, value, low, high, recommended):
        tag = '<span class="badge" style="background:#d1fae5;color:#047857">Recommended</span>' if recommended else ""
        return ('<div class="est-box' + (" rec" if recommended else "") + '"><div class="muted">' + title + " " + tag + "</div>"
                '<div class="big">' + str(round(value, 1)) + ' points</div>'
                '<div class="muted">likely between ' + str(round(low, 1)) + " and " + str(round(high, 1)) + " (80% confidence)</div></div>")
    words = ", ".join([w for w, v in result["reasons"][:3]])
    why = '<div class="muted" style="margin-top:8px">' + html.escape(result["reason"]) + "</div>"
    if words != "":
        why = why + '<div class="muted">Words behind the AI estimate: ' + html.escape(words) + ".</div>"
    return ('<div class="est-row">' + box("AI estimate", result["ai"], result["ai_low"], result["ai_high"], result["recommended"] == "ai")
            + box("Typical task in this project", result["median"], result["median_low"], result["median_high"], result["recommended"] == "median")
            + "</div>" + why)


def profile_completeness(user):
    checks = [user["job_title"], user["skills"], user["contact_phone"] or user["phone"], user["gender"],
              user["date_of_birth"], user["years_experience"] is not None, user["location"], user["about"]]
    done = len([c for c in checks if c])
    return int(round(done * 100 / len(checks)))


def profile_card(user, org, project_name):
    badges = role_badge(user["team_role"])
    if user["is_admin"] == 1:
        badges = badges + ' <span class="badge" style="background:#fee2e2;color:#b91c1c">Admin</span>'
    experience = "Not set"
    if user["years_experience"] is not None:
        experience = str(round(user["years_experience"], 1)).rstrip("0").rstrip(".") + " years"
    birthday = "Not set"
    if user["date_of_birth"]:
        birthday = user["date_of_birth"][8:10] + "/" + user["date_of_birth"][5:7] + "/" + user["date_of_birth"][:4]
    rows = [("Job title", user["job_title"] or "Not set"), ("Team role", user["team_role"]),
            ("Company or school", org["name"]), ("Account type", org["kind"]), ("Current project", project_name),
            ("Experience", experience), ("Mobile", user["contact_phone"] or user["phone"] or "Not set"),
            ("Gender", user["gender"] or "Not set"), ("Date of birth", birthday),
            ("Location", user["location"] or "Not set"), ("Skills", user["skills"] or "Not set"),
            ("Weekly hours", str(user["hours_per_week"]))]
    row_html = "".join(['<div class="profile-row"><span>' + html.escape(label) + "</span><b>" + html.escape(value) + "</b></div>"
                        for label, value in rows])
    about = ""
    if user["about"]:
        about = '<div class="help-box" style="margin-top:10px"><b>About me</b><br>' + html.escape(user["about"]) + "</div>"
    percent = profile_completeness(user)
    meter = ('<div class="muted" style="margin:10px 0 4px 0">Profile ' + str(percent) + "% complete</div>" + progress_bar(percent / 100))
    return ('<div class="profile-top">' + avatar(user["name"], 54) + '<div><div class="pname">' + html.escape(user["name"])
            + '</div><div class="pmail">' + html.escape(user["email"] or user["phone"] or "") + "</div></div></div>" + badges
            + meter + row_html + about)


def workspace_box(org_name, kind):
    return ('<div class="workspace-box">' + html.escape(kind) + "<br><b>" + html.escape(org_name) + "</b></div>")


def stat_card(icon, number, label, background):
    return ('<div class="stat"><div class="icon" style="background:' + background + '">' + icon + "</div><div>"
            '<div class="num">' + str(number) + '</div><div class="lbl">' + html.escape(label) + "</div></div></div>")


def sidebar_logo():
    return '<div class="logo">' + LOGO_SVG + "<span>Sprint Planner</span></div>"


def column_header(title, count):
    return ('<div class="colhead"><span class="dot" style="background:' + STATUS_COLORS[title] + '"></span>'
            + html.escape(title) + '<span class="count">' + str(count) + "</span></div>")


def task_top(title, name, role, pills):
    if name:
        who = avatar(name, 26) + "<span>" + html.escape(name) + "</span>" + role_badge(role)
    else:
        who = '<span class="muted">Unassigned</span>'
    return ('<div class="task-title">' + html.escape(title) + '</div><div class="task-meta">' + who + "</div><div>"
            + pills + "</div>")


def pill(text, good=False, bad=False):
    css = "pill"
    if good:
        css = "pill good"
    if bad:
        css = "pill bad"
    return '<span class="' + css + '">' + html.escape(text) + "</span>"


def priority_badge(priority):
    background, color = PRIORITY_STYLES.get(priority, ("#e2e8f0", "#334155"))
    return '<span class="badge" style="background:' + background + ";color:" + color + '">' + html.escape(priority) + "</span>"


def risk_badge(level):
    background, color = RISK_STYLES.get(level, ("#e2e8f0", "#334155"))
    return ('<span class="badge" style="background:' + background + ";color:" + color + ';font-size:0.85rem;padding:4px 14px">'
            + html.escape(level) + "</span>")


def capacity_bar(planned, capacity):
    fraction = planned / capacity if capacity > 0 else 0
    color = "linear-gradient(90deg, #2563eb, #06b6d4)"
    note = ""
    if fraction > 1:
        color = "#ef4444"
        note = " (over capacity)"
    elif fraction > 0.9:
        color = "#f59e0b"
    width = int(round(min(fraction, 1) * 100))
    return ('<div class="cap"><div style="width:' + str(width) + "%;background:" + color + '"></div></div>'
            '<div class="muted">' + str(round(planned, 1)) + " h planned of " + str(round(capacity, 1)) + " h capacity ("
            + str(int(round(fraction * 100))) + "%)" + note + "</div>")


def progress_bar(fraction):
    percent = int(round(fraction * 100))
    return '<div class="pbar"><div style="width:' + str(percent) + '%"></div></div>'


def member_card(name, role, tasks, done, hours_spent, hours_left, hours_per_week, job_title="", experience=""):
    subtitle = ""
    if job_title or experience:
        subtitle = '<div class="muted">' + html.escape(", ".join([x for x in [job_title, experience] if x])) + "</div>"
    return ('<div class="member-card">' + avatar(name, 46) + '<div class="name">' + html.escape(name) + "</div>"
            + subtitle + role_badge(role)
            + '<div class="row"><span>Hours per week</span><b>' + str(hours_per_week) + "</b></div>"
            + '<div class="row"><span>Tasks</span><b>' + str(tasks) + "</b></div>"
            + '<div class="row"><span>Done</span><b>' + str(done) + "</b></div>"
            + '<div class="row"><span>Hours spent</span><b>' + str(hours_spent) + "</b></div>"
            + '<div class="row"><span>Estimated hours left</span><b>' + str(hours_left) + "</b></div></div>")