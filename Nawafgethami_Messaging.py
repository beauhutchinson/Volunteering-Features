# Nawaf
import sqlite3
from pathlib import Path
from datetime import datetime
from flask import Flask, request, redirect, render_template_string, url_for, abort
app = Flask(__name__)
DATABASE = Path(__file__).with_name('messages_demo.db')
PEOPLE = ['Emma Richards', 'Sophie Taylor']
GROUPS = ['Volunteer Catch-up', 'Dog’s Trust - Darlington', 'Tees Valley Hospice',
          'Boro Volunteers', '30-40 yo RSPCA', 'Brownie Leaders']
ABOUT = ['Share volunteering stories and support each other.', 'Arrange dog walks and animal care shifts.',
         'Plan coffee mornings and support hospice volunteers.', 'Meet local volunteers and find activities.',
         'Discuss animal welfare and upcoming sessions.', 'Share ideas for activities and supporting young people.']
def query(sql, values=()):
    with sqlite3.connect(DATABASE) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(sql, values).fetchall()
    db.close()
    return rows
query('CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, chat TEXT, sender TEXT, message TEXT, sent TEXT)')
query('CREATE TABLE IF NOT EXISTS membership (person TEXT, chat TEXT, PRIMARY KEY(person,chat))')
query('CREATE TABLE IF NOT EXISTS profiles (person TEXT PRIMARY KEY)')
# Save consent separately for each demo volunteer and group.
query('CREATE TABLE IF NOT EXISTS consent (person TEXT, chat TEXT, accepted_at TEXT, PRIMARY KEY(person,chat))')
query('CREATE TABLE IF NOT EXISTS reports (person TEXT, chat TEXT, reason TEXT)')
for name in PEOPLE:
    if not query('SELECT * FROM profiles WHERE person=?', (name,)):
        query('INSERT INTO profiles VALUES (?)', (name,))
        for group in GROUPS[:3]:
            query('INSERT OR IGNORE INTO membership VALUES (?,?)', (name, group))
if not query('SELECT id FROM messages LIMIT 1'):
    for group in GROUPS[:3]:
        for sender, message in zip(PEOPLE, ['Anyone joining the volunteer session this weekend?', 'Yes! Looking forward to helping out.']):
            query('INSERT INTO messages VALUES (NULL,?,?,?,?)', (group, sender, message, 'Demo conversation'))
# 2. One small function displays three separate screens
@app.route('/')
@app.route('/chat/<int:number>', methods=['GET', 'POST'])
@app.route('/group/<int:number>', methods=['GET', 'POST'])
def screen(number=None):
    person = request.args.get('person', PEOPLE[0])
    if person not in PEOPLE or (number is not None and number not in range(len(GROUPS))):
        abort(404)
    page = 'list' if number is None else ('details' if request.path.startswith('/group') else 'chat')
    group = GROUPS[number] if number is not None else ''
    joined = [row['chat'] for row in query('SELECT chat FROM membership WHERE person=?', (person,))]
    agreed = bool(query('SELECT 1 FROM consent WHERE person=? AND chat=?', (person, group)))
    error = ''
    # Joining, leaving, reporting and sending use POST so a link cannot change saved data.
    if request.method == 'POST':
        action = request.form.get('action', 'send')
        message = request.form.get('message', '').strip()
        if action in ['join', 'consent']:
            # Python checks the checkbox too, so removing HTML 'required' cannot bypass it.
            if request.form.get('consent') != 'yes':
                error = 'Please tick the consent checkbox before taking part.'
            else:
                query('INSERT OR IGNORE INTO consent VALUES (?,?,?)', (person, group, datetime.now().isoformat(timespec='seconds')))
                query('INSERT OR IGNORE INTO membership VALUES (?,?)', (person, group))
        elif action == 'leave':
            query('DELETE FROM consent WHERE person=? AND chat=?', (person, group))
            query('DELETE FROM membership WHERE person=? AND chat=?', (person, group))
            return redirect(url_for('screen', person=person))
        elif action == 'report' and message:
            query('INSERT INTO reports VALUES (?,?,?)', (person, group, message[:1000]))
            error = 'Report saved in this demo only; no moderator is contacted.'
        elif action == 'send' and agreed and group in joined and 1 <= len(message) <= 1000:
            query('INSERT INTO messages VALUES (NULL,?,?,?,?)', (group, person, message, datetime.now().strftime('%d %b %H:%M')))
        else:
            error = 'Confirm consent and join this group first; enter 1–1,000 characters.'
        if not error:
            return redirect(f'/chat/{number}?person={person.replace(" ", "+")}')
    messages = query('SELECT * FROM messages WHERE chat=? ORDER BY id', (group,)) if agreed and group in joined else []
    members = query('SELECT person FROM membership WHERE chat=?', (group,))
    def link(path):
        return path + '?person=' + person.replace(' ', '+')
    return render_template_string(HTML, **locals(), groups=GROUPS, about=ABOUT, people=PEOPLE)
# 3. Pink phone layout, with a different view for each page
HTML = '''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Helping Hand – Messages</title>
<style>
body{margin:0;background:#fafafa;font:14px Arial;color:#222}*{box-sizing:border-box}
.phone{max-width:390px;margin:20px auto;background:#f0f0f0;border:1px solid #aaa}
header{background:#dc979b;text-align:center;padding:22px;color:#75213d}header h1{margin:0;font-size:25px;font-weight:normal}
small{font-size:11px;color:#666}main{padding:18px;min-height:470px}h2{font-size:21px}a{color:#75213d;text-decoration:none}
input,select,button{font:inherit;padding:9px;border:1px solid #aaa;border-radius:18px;max-width:100%}
input[type=checkbox]{width:auto;margin-right:8px}input:not([type=checkbox]){width:100%;background:white}button{background:#e7b2b7;cursor:pointer}label{display:block;margin:12px 0}
.row{display:flex;gap:8px;align-items:center;justify-content:space-between;margin:14px 0}.row input{min-width:0}
.card{padding:14px;background:white;border-radius:15px;margin:12px 0}.avatar{background:#e6b0b4;border-radius:50%;padding:9px}
.history{height:330px;overflow:auto;display:flex;flex-direction:column;gap:12px;padding:10px 0}
.bubble{padding:12px;background:white;border-radius:18px;max-width:85%;align-self:flex-start;overflow-wrap:anywhere}
.bubble p{white-space:pre-wrap;margin:6px 0}.own{background:#e7b2b7;align-self:flex-end}nav{background:#ddd;padding:12px;text-align:center}
nav{display:flex;align-items:center;justify-content:space-around;background:#d4d4d4;border-radius:30px;margin:12px 18px;padding:4px;position:sticky;bottom:12px;box-shadow:0 0 0 8px #f0f0f0}
nav a,nav span{display:grid;place-items:center;width:25%;height:44px;border-radius:25px;color:#333}nav .active{background:#aeb0aa}nav svg{width:26px;height:26px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}nav a:focus-visible{outline:2px solid #75213d}
@media(max-width:420px){.phone{margin:0;border:0;min-height:100vh}}
</style><div class="phone"><header><h1>Helping Hand</h1><small>Care for others, care for yourself</small></header><main>
{% if error %}<p role="alert">{{error}}</p>{% endif %}
{% if page != 'list' and not agreed %}<form class="card" method="post"><h3>Chat consent</h3><label><input type="checkbox" name="consent" value="yes" required>I confirm to take part in this chat, and give consent to my messages being saved.</label><button name="action" value="consent">Agree and open chat</button></form>{% endif %}
{% if page == 'list' %}<h2>Messages</h2>
<form><label>Demo volunteer <select name="person">{% for name in people %}<option {{'selected' if name==person}}>{{name}}</option>{% endfor %}</select></label><button>Switch</button></form>
<form class="row"><input type="hidden" name="person" value="{{person}}"><input name="q" placeholder="Search chats" aria-label="Search chats" value="{{request.args.get('q','')}}"><button>Search</button></form>
{% for name in groups if name in joined and request.args.get('q','').lower() in name.lower() %}
<a class="row card" href="{{link('/chat/' ~ groups.index(name))}}"><span class="avatar">{{name[0]}}</span><strong>{{name}}</strong><span>›</span></a>
{% else %}<p>No matching chats.</p>{% endfor %}<h3>Suggested Chats</h3>
{% for name in groups if name not in joined %}<div class="row"><span>{{name}}</span>
<a aria-label="Group details" href="{{link('/group/' ~ groups.index(name))}}">ⓘ</a>
<a href="{{link('/group/' ~ groups.index(name))}}" aria-label="Join group">+</a></div>{% else %}<p>All groups joined.</p>{% endfor %}
{% elif page == 'chat' %}<div class="row"><a href="{{link('/')}}">← Chats</a><strong>{{group}}</strong><a aria-label="Group details" href="{{link('/group/' ~ number)}}">ⓘ</a></div>
{% if group in joined and agreed %}<a href="{{link('/chat/' ~ number)}}">Refresh messages</a><div class="history" id="history">
{% for item in messages %}<div class="bubble {{'own' if item.sender==person}}"><small>{{item.sender}}</small><p>{{item.message}}</p><small>{{item.sent}}</small></div>{% else %}<p>Say hello to the group!</p>{% endfor %}</div>
<form class="row" method="post"><input name="message" aria-label="Message" placeholder="Write message" maxlength="1000" required><button>Send</button></form>
<script>document.getElementById('history').scrollTop=100000;</script>{% else %}<p>Confirm consent from <a href="{{link('/group/' ~ number)}}">group details</a> to see messages.</p>{% endif %}
{% else %}<a href="{{link('/chat/' ~ number) if group in joined else link('/')}}">← Back</a><h2>{{group}}</h2><p class="card">{{about[number]}}</p>
<h3>Members ({{members|length}})</h3>{% for member in members %}<p>● {{member.person}}</p>{% else %}<p>Be the first to join.</p>{% endfor %}
{% if group in joined %}<form method="post"><button name="action" value="leave">Leave group</button></form><small>Leaving withdraws consent for future participation. Existing messages remain saved.</small>{% endif %}
<details class="card"><summary>Report group</summary><form method="post"><label>Reason<input name="message" maxlength="1000" required></label><button name="action" value="report">Save demo report</button></form></details>
{% endif %}</main><nav aria-label="Main navigation">
<span aria-label="Home unavailable" aria-disabled="true" title="Home"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 10 12 2l9 8v12h-7v-8h-4v8H3Z"/></svg></span>
<a class="active" aria-current="page" href="{{link('/')}}" aria-label="Messages" title="Messages"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 11a9 9 0 0 1-12 8l-6 3 1-6A9 9 0 1 1 21 11Z"/><path d="M8 11h.1m4 0h.1m4 0h.1"/></svg></a>
<a href="http://127.0.0.1:5000/" aria-label="Calendar" title="Calendar"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="17" rx="2"/><path d="M7 2v6m10-6v6M3 11h18"/></svg></a>
<span aria-label="Help unavailable" aria-disabled="true" title="Help"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M9 8a3 3 0 0 1 6 0c0 2-3 2-3 5m0 4h.01"/></svg></span>
</nav></div></html>'''
# 4. Start our local prototype
if __name__ == '__main__':
    app.run(port=5001)
