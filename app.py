# INTENTIONALLY VULNERABLE training app. Lab use only. No OS shell is exposed.
import os, sqlite3, secrets, time
from pathlib import Path
from flask import Flask, request, session, render_template_string

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
TEAMS = os.environ["TEAMS"].split(",")
PATCH_SECONDS = int(os.environ.get("PATCH_SECONDS", "180"))
KING = Path("/king/king.txt")
DOCS = Path("/app/docs")
ADMIN_PW = secrets.token_hex(6)

# Lab files (written at startup, container-only)
(DOCS / "welcome.txt").write_text("Welcome to the Hill. Try /doc?name=welcome.txt\n")
Path("/app/secret/creds.txt").write_text(f"admin:{ADMIN_PW}\n")

db = sqlite3.connect(":memory:", check_same_thread=False)
db.execute("CREATE TABLE users(username TEXT, password TEXT, role TEXT)")
db.execute("INSERT INTO users VALUES('admin',?,'admin')", (ADMIN_PW,))
db.execute("INSERT INTO users VALUES('guest','guest','user')")

patched = {"sqli": 0.0, "traversal": 0.0}   # vuln -> expiry timestamp
def is_patched(v): return time.time() < patched[v]

PAGE = """<h2>THE HILL</h2><p>King: <b>{{king}}</b></p>
<ul><li><a href="/doc?name=welcome.txt">Docs</a></li><li><a href="/login">Login</a></li></ul>{{body|safe}}"""

def king(): return KING.read_text().strip() if KING.exists() else "nobody"

@app.get("/")
def index(): return render_template_string(PAGE, king=king(), body="")

@app.get("/doc")
def doc():
    name = request.args.get("name", "welcome.txt")
    if is_patched("traversal"):
        p = (DOCS / name).resolve()
        if not str(p).startswith(str(DOCS)): return "blocked by the king's patch", 403
    else:
        p = DOCS / name                      # VULN: path traversal
    try: return "<pre>" + p.read_text() + "</pre>"
    except Exception: return "not found", 404

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template_string(PAGE, king=king(), body='<form method=post>user <input name=u> pass <input name=p type=password> <button>Login</button></form>')
    u, p = request.form.get("u", ""), request.form.get("p", "")
    try:
        if is_patched("sqli"):
            row = db.execute("SELECT username,role FROM users WHERE username=? AND password=?", (u, p)).fetchone()
        else:                                # VULN: SQL injection
            row = db.execute(f"SELECT username,role FROM users WHERE username='{u}' AND password='{p}'").fetchone()
    except sqlite3.Error:
        return "db error", 500
    if not row: return "invalid login", 401
    session["user"], session["role"] = row
    return "<meta http-equiv=refresh content='0;url=/admin'>"

def admin_only(): return session.get("role") == "admin"

@app.get("/admin")
def admin():
    if not admin_only(): return "forbidden", 403
    opts = "".join(f"<option>{t}</option>" for t in TEAMS)
    body = (f'<form method=post action=/admin/claim>Claim as <select name=team>{opts}</select> <button>Become King</button></form>'
            '<form method=post action=/admin/patch><select name=vuln><option>sqli</option><option>traversal</option></select> <button>Patch (temporary)</button></form>')
    return render_template_string(PAGE, king=king(), body=body)

@app.post("/admin/claim")
def claim():
    if not admin_only(): return "forbidden", 403
    team = request.form.get("team", "")
    if team not in TEAMS: return "unknown team", 400
    KING.write_text(team + "\n")
    return f"{team} is now King. <a href=/>back</a>"

@app.post("/admin/patch")
def patch():
    if not admin_only(): return "forbidden", 403
    v = request.form.get("vuln")
    if v not in patched: return "bad vuln", 400
    patched[v] = time.time() + PATCH_SECONDS
    return f"{v} patched for {PATCH_SECONDS}s. <a href=/admin>back</a>"
