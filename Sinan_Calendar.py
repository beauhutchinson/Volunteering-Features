# Sinan
import calendar
import sqlite3
from pathlib import Path
from datetime import date, datetime, timedelta
from flask import Flask, request, redirect, render_template_string, abort
app = Flask(__name__)
WEEKLY_LIMIT = 10  # Demo weekly target in hours; change this if needed.
DATABASE = Path(__file__).with_name('calendar_shifts.db')
def connect():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db
with connect() as db:
    db.execute('CREATE TABLE IF NOT EXISTS shifts (id INTEGER PRIMARY KEY, person TEXT, organisation TEXT, day TEXT, start TEXT, finish TEXT)')
    columns = [row['name'] for row in db.execute('PRAGMA table_info(shifts)')]
    for name, definition in [('role', "TEXT DEFAULT 'Volunteer'"), ('reminder', 'INTEGER DEFAULT 60')]:
        if name not in columns:
            db.execute(f'ALTER TABLE shifts ADD COLUMN {name} {definition}')
db.close()
# 2. Calendar, shift details, add/edit form and reminders are separate screens
@app.route('/')
@app.route('/shift/<int:number>')
@app.route('/edit', methods=['GET', 'POST'])
@app.route('/edit/<int:number>', methods=['GET', 'POST'])
@app.route('/reminders')
def screen(number=None):
    person = request.args.get('person', 'Sinan')
    if person not in ['Sinan', 'Nawaf']:
        abort(400)
    page = request.path.split('/')[1] or 'calendar'
    with connect() as db:
        shifts = db.execute('SELECT * FROM shifts WHERE person=? ORDER BY day,start', (person,)).fetchall()
    db.close()
    shift = next((dict(s) for s in shifts if s['id'] == number), {})
    if number is not None and not shift:
        abort(404)
    error = ''
    # Save only valid dates, times and shifts that do not overlap.
    if request.method == 'POST':
        shift = request.form.to_dict()
        try:
            day = date.fromisoformat(shift.get('day', '')).isoformat()
            start = datetime.strptime(shift.get('start', ''), '%H:%M').strftime('%H:%M')
            finish = datetime.strptime(shift.get('finish', ''), '%H:%M').strftime('%H:%M')
            organisation, role = shift.get('organisation', '').strip(), shift.get('role', '').strip()
            reminder = int(shift.get('reminder', '-1'))
            if not 2001 <= int(day[:4]) <= 2099 or finish <= start or reminder not in [-1, 0, 30, 60, 1440]:
                raise ValueError
            if not 1 <= len(organisation) <= 80 or not 1 <= len(role) <= 80:
                raise ValueError
            with connect() as db:
                db.execute('BEGIN IMMEDIATE')
                clash = db.execute('SELECT id FROM shifts WHERE person=? AND day=? AND start<? AND finish>? AND id!=?', (person, day, finish, start, number or -1)).fetchone()
                if clash:
                    raise ValueError
                values = (organisation, day, start, finish, role, reminder)
                if number is None:
                    number = db.execute('INSERT INTO shifts (organisation,day,start,finish,role,reminder,person) VALUES (?,?,?,?,?,?,?)', values + (person,)).lastrowid
                else:
                    db.execute('UPDATE shifts SET organisation=?,day=?,start=?,finish=?,role=?,reminder=? WHERE id=? AND person=?', values + (number, person))
            db.close()
            return redirect(f'/shift/{number}?person={person}')
        except (ValueError, TypeError):
            db.close()
            error = 'Check all fields, finish after start, and avoid overlapping shifts.'
    try:
        month = date.fromisoformat(request.args.get('month', date.today().isoformat())).replace(day=1)
        if not 2001 <= month.year <= 2099:
            raise ValueError
    except ValueError:
        month = date.today().replace(day=1)
    previous = (month - timedelta(days=1)).replace(day=1)
    following = (month + timedelta(days=32)).replace(day=1)
    monthly = [s for s in shifts if s['day'].startswith(month.strftime('%Y-%m'))]
    booked = [int(s['day'][-2:]) for s in monthly]
    # Add this volunteer's booked hours for the current Monday-to-Sunday week.
    monday = date.today() - timedelta(days=date.today().weekday())
    weekly = [s for s in shifts if monday <= date.fromisoformat(s['day']) < monday + timedelta(days=7)]
    hours = sum((datetime.strptime(s['finish'], '%H:%M') - datetime.strptime(s['start'], '%H:%M')).total_seconds() / 3600 for s in weekly)
    reminders = [(s, datetime.fromisoformat(s['day']+'T'+s['start']) - timedelta(minutes=s['reminder'])) for s in shifts if s['reminder'] >= 0 and datetime.fromisoformat(s['day']+'T'+s['start']) >= datetime.now()]
    return render_template_string(HTML, **locals(), weeks=calendar.monthcalendar(month.year, month.month), now=datetime.now(), WEEKLY_LIMIT=WEEKLY_LIMIT)
@app.post('/delete/<int:number>')
def delete(number):
    with connect() as db:
        db.execute('DELETE FROM shifts WHERE id=? AND person=?', (number, request.args.get('person', 'Sinan')))
    db.close()
    return redirect('/?person=' + request.args.get('person', 'Sinan'))
# 3. Our phone-sized layout follows the pink and grey Figma design
HTML = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Helping Hand – Schedule</title><style>
body{margin:0;background:#fafafa;font:14px Arial;color:#222}*{box-sizing:border-box}.phone{max-width:390px;margin:20px auto;border:1px solid #aaa;background:#f0f0f0}
header{background:#dc979b;color:#75213d;text-align:center;padding:22px}h1{margin:0;font-size:25px;font-weight:normal}small{font-size:11px;color:#666}main{padding:18px;min-height:470px}
a{color:#75213d;text-decoration:none}h2{font-size:21px}.row{display:flex;justify-content:space-between;gap:10px;align-items:center;margin:18px 0}
.card{display:block;background:white;border-radius:14px;padding:14px;margin:12px 0}.card p{margin:8px 0}label{display:block;margin:12px 0}
input,select,button{font:inherit;padding:9px;border:1px solid #aaa;border-radius:15px}input,select{width:100%;margin-top:5px}button,.button{background:#e7b2b7;padding:10px;border-radius:18px;cursor:pointer}
table{width:100%;text-align:center;border-spacing:5px}td{height:33px;border-radius:50%}.booked{background:#dc979b}nav{padding:14px;background:#ddd;display:flex;justify-content:space-around}
nav{display:flex;align-items:center;justify-content:space-around;background:#d4d4d4;border-radius:30px;margin:12px 18px;padding:4px;position:sticky;bottom:12px;box-shadow:0 0 0 8px #f0f0f0}
nav a,nav span{display:grid;place-items:center;width:25%;height:44px;border-radius:25px;color:#333}nav .active{background:#aeb0aa}nav svg{width:26px;height:26px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}nav a:focus-visible{outline:2px solid #75213d}
@media(max-width:420px){.phone{margin:0;border:0;min-height:100vh}}</style>
{% macro link(path) %}{{path}}?person={{person}}{% endmacro %}
<div class="phone"><header><h1>Helping Hand</h1><small>Care for others, care for yourself</small></header><main>
{% if error %}<p role="alert">{{error}}</p>{% endif %}
{% if page in ['calendar','reminders'] %}<div class="row"><a class="button" href="{{link('/')}}">Calendar</a><a class="button" href="{{link('/reminders')}}">Reminders</a></div>{% endif %}
{% if page == 'calendar' %}<h2>My Schedule</h2><form class="row"><label>Demo volunteer<select name="person">{% for name in ['Sinan','Nawaf'] %}<option {{'selected' if person==name}}>{{name}}</option>{% endfor %}</select></label><button>Switch</button></form>
<div class="row"><a aria-label="Previous month" href="{{link('/')}}&month={{previous}}">◀</a><strong>{{month.strftime('%B %Y')}}</strong><a aria-label="Next month" href="{{link('/')}}&month={{following}}">▶</a></div>
<table aria-label="Monthly calendar"><tr>{% for day in ['M','T','W','T','F','S','S'] %}<th>{{day}}</th>{% endfor %}</tr>
{% for week in weeks %}<tr>{% for day in week %}<td class="{{'booked' if day in booked}}">{{day or ''}}</td>{% endfor %}</tr>{% endfor %}</table><small>Pink dates have saved shifts.</small>
<div class="row"><a class="button" href="{{link('/edit')}}">+ Add shift</a></div>
<section class="card"><h3>Weekly Workload Capacity</h3><progress style="width:100%;accent-color:#75213d" max="{{WEEKLY_LIMIT}}" value="{{hours}}" aria-label="Weekly booked hours"></progress><p>{{'%g'|format(hours)}} / {{WEEKLY_LIMIT}} hours booked{% if hours > WEEKLY_LIMIT %} — over target{% endif %}</p><small>Week of {{monday.strftime('%d %b')}} · Demo target</small></section>
{% for item in monthly %}<a class="card" href="{{link('/shift/' ~ item.id)}}"><strong>{{item.organisation}}</strong><p>{{item.role}} · {{item.day}}</p>{{item.start}} – {{item.finish}} →</a>{% else %}<p>No shifts this month.</p>{% endfor %}
{% elif page == 'edit' %}<a href="{{link('/')}}">← Calendar</a><h2>{{'Edit shift' if number else 'Add shift'}}</h2><form method="post">
{% for key, title, kind in [('organisation','Organisation','text'),('role','Role','text'),('day','Date','date'),('start','Start time','time'),('finish','Finish time','time')] %}
<label>{{title}}<input name="{{key}}" type="{{kind}}" value="{{shift.get(key,'')}}" maxlength="80" {% if kind=='date' %}min="2001-01-01" max="2099-12-31"{% endif %} required></label>{% endfor %}
<label>Reminder<select name="reminder">{% for value,title in [(-1,'Off'),(0,'At start time'),(30,'30 minutes before'),(60,'1 hour before'),(1440,'1 day before')] %}<option value="{{value}}" {{'selected' if shift.get('reminder',60)|int==value}}>{{title}}</option>{% endfor %}</select></label>
<p><small>Shifts start and finish on the same day. Reminders are shown inside the app.</small></p><button>Save shift</button></form>
{% elif page == 'shift' %}<a href="{{link('/')}}&month={{shift.day}}">← Calendar</a><h2>Shift details</h2><div class="card"><h3>{{shift.organisation}}</h3><p>Role: {{shift.role}}</p><p>{{shift.day}} · {{shift.start}} – {{shift.finish}}</p>
<p>Reminder: {{'Off' if shift.reminder==-1 else (shift.reminder|string ~ ' minutes before')}}</p></div><div class="row"><a class="button" href="{{link('/edit/' ~ number)}}">Edit shift</a>
<form action="{{link('/delete/' ~ number)}}" method="post" onsubmit="return confirm('Delete this shift?')"><button>Delete shift</button></form></div>
{% else %}<a href="{{link('/')}}">← Calendar</a><h2>Reminders</h2><p>Upcoming shift reminders. Refresh this page to update their status.</p>
{% for item, due in reminders %}<a class="card" href="{{link('/shift/' ~ item.id)}}"><strong>{{'Due now' if due <= now else 'Scheduled'}} — {{item.organisation}}</strong><p>{{item.role}}</p><p>Reminder: {{due.strftime('%d %b %Y, %H:%M')}}</p><small>Shift: {{item.day}} at {{item.start}}</small></a>{% else %}<p>No upcoming reminders. Choose one when adding a shift.</p>{% endfor %}
{% endif %}</main><nav aria-label="Main navigation">
<span aria-label="Home unavailable" aria-disabled="true" title="Home"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 10 12 2l9 8v12h-7v-8h-4v8H3Z"/></svg></span>
<a  href="http://127.0.0.1:5001/" aria-label="Messages" title="Messages"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 11a9 9 0 0 1-12 8l-6 3 1-6A9 9 0 1 1 21 11Z"/><path d="M8 11h.1m4 0h.1m4 0h.1"/></svg></a>
<a class="active" aria-current="page" href="{{link('/')}}" aria-label="Calendar" title="Calendar"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="17" rx="2"/><path d="M7 2v6m10-6v6M3 11h18"/></svg></a>
<span aria-label="Help unavailable" aria-disabled="true" title="Help"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M9 8a3 3 0 0 1 6 0c0 2-3 2-3 5m0 4h.01"/></svg></span>
</nav></div></html>'''
# 4. Start our local prototype
if __name__ == '__main__':
    app.run(port=5000)
