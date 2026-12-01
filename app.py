import os, json, time, threading
from pathlib import Path
from flask import Flask, jsonify, render_template_string

TEAMS = os.environ["TEAMS"].split(",")
TICK = int(os.environ.get("TICK_SECONDS", "10"))
PTS = int(os.environ.get("POINTS_PER_TICK", "10"))
KING, STATE = Path("/king/king.txt"), Path("/state/scores.json")
lock = threading.Lock()
scores = json.loads(STATE.read_text()) if STATE.exists() else {}
for t in TEAMS: scores.setdefault(t, 0)

def current_king():
    return KING.read_text().strip() if KING.exists() else "nobody"

def loop():
    while True:
        time.sleep(TICK)
        k = current_king()
        if k in scores:
            with lock:
                scores[k] += PTS
                STATE.write_text(json.dumps(scores))

threading.Thread(target=loop, daemon=True).start()
app = Flask(__name__)

@app.get("/api")
def api():
    return jsonify(king=current_king(), scores=scores)

@app.get("/")
def index():
    k = current_king()
    rows = sorted(scores.items(), key=lambda x: -x[1])
    return render_template_string("""<meta http-equiv=refresh content=5>
<body style="font-family:monospace;background:#111;color:#0f0;padding:2em">
<h1>ROOT ACCESS: KOTH</h1><h2>Current King: {{k}}</h2>
<table cellpadding=6>{% for t,s in rows %}<tr><td>{{loop.index}}</td><td>{{'👑 ' if t==k}}{{t}}</td><td>{{s}}</td></tr>{% endfor %}</table>
<p>{{pts}} pts every {{tick}}s while you hold the hill.</p></body>""", k=k, rows=rows, pts=PTS, tick=TICK)
