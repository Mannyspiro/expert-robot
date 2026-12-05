"""Opt-in Studio business workspace. Sample data only; no connectors or messaging."""
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
import re
import sqlite3
import time

WORKSPACES = ("business-demo", "nonprofit-demo")
TASK_CAP = 500
ID = re.compile(r"[0-9a-f]{32}\Z")

def utc(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

def timestamp(value):
    if value is None:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"20[2-9][0-9]-\d\d-\d\dT\d\d:\d\d:\d\dZ",value):
        raise ValueError("Use a UTC date and time from 2020 through 2099")
    try:
        return int(datetime.fromisoformat(value[:-1] + "+00:00").timestamp())
    except ValueError:
        raise ValueError("Invalid date and time") from None

class BusinessDemo:
    def __init__(self, root, clock=time.time):
        root = Path(root) / "business_demo"
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path, self.clock = root / "sample_v1.sqlite3", clock
        with self.db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS sample_tasks (
                scope TEXT NOT NULL, id TEXT NOT NULL, title TEXT NOT NULL,
                created INTEGER NOT NULL, due INTEGER, remind INTEGER,
                done INTEGER, acknowledged INTEGER, PRIMARY KEY(scope,id))""")

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path, timeout=8)) as db, db:
            db.row_factory = sqlite3.Row
            yield db

    @staticmethod
    def scope(scope):
        if not isinstance(scope, str) or scope not in WORKSPACES:
            raise ValueError("Choose a sample business or nonprofit workspace")
        return scope

    def snapshot(self, scope, *, aggregate=False):
        scope = self.scope(scope)
        now = int(self.clock())
        with self.db() as db:
            rows = db.execute("""SELECT * FROM sample_tasks WHERE scope=?
               ORDER BY done IS NOT NULL, due IS NULL, due, created DESC, id LIMIT ?""",(scope,TASK_CAP)).fetchall()
        metrics = dict(open=0, overdue=0, due_next_7_days=0, completed=0, reminders_due=0)
        tasks = []
        today = now // 86400
        days = {day: {"date": utc(day*86400)[:10], "added": 0, "completed": 0}
                for day in range(today-6, today+1)}
        for row in rows:
            pending = row["done"] is None
            due, remind = row["due"], row["remind"]
            overdue = pending and due is not None and due < now
            alert = pending and remind is not None and remind <= now and row["acknowledged"] is None
            metrics["open"] += pending
            metrics["overdue"] += overdue
            metrics["due_next_7_days"] += pending and due is not None and now <= due <= now+604800
            metrics["completed"] += not pending
            metrics["reminders_due"] += alert
            if not aggregate:
                created_day = row["created"] // 86400
                if created_day in days:
                    days[created_day]["added"] += 1
                if not pending:
                    completed_day = row["done"] // 86400
                    if completed_day in days:
                        days[completed_day]["completed"] += 1
                tasks.append(dict(id=row["id"], title=row["title"], due_at=utc(due) if due is not None else None,
                    remind_at=utc(remind) if remind is not None else None, completed=not pending,
                    overdue=overdue, reminder_due=alert, reminder_acknowledged=row["acknowledged"] is not None))
        result = dict(data_mode="sample_only", workspace=scope, source="local_sample_tasks",
                      as_of=utc(now), metrics=metrics, external_notifications=False, task_limit=TASK_CAP)
        if not aggregate:
            result["tasks"] = tasks
            result["activity_7_days"] = list(days.values())
        return result

    def change(self, value):
        action = value.get("action")
        if type(action) is not str or action not in {"create","complete","acknowledge"}:
            raise ValueError("Unknown task action")
        required = {"action","workspace","id"}
        if action == "create":
            required |= {"title","due_at","remind_at"}
        if set(value) != required:
            raise ValueError("Unexpected or missing task fields")
        scope = self.scope(value["workspace"])
        task_id = value["id"]
        if not isinstance(task_id, str) or not ID.fullmatch(task_id):
            raise ValueError("Invalid task ID")
        now = int(self.clock())
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM sample_tasks WHERE scope=? AND id=?",(scope,task_id)).fetchone()
            if action == "create":
                raw = value["title"]
                if not isinstance(raw,str) or not 1 <= len(raw.strip()) <= 160 or not raw.strip().isprintable():
                    raise ValueError("Use a sample task title of 1 to 160 printable characters")
                title, due, remind = raw.strip(), timestamp(value["due_at"]), timestamp(value["remind_at"])
                if remind is not None and due is not None and remind > due:
                    raise ValueError("Reminder must be at or before the deadline")
                if row is not None:
                    if (row["title"],row["due"],row["remind"]) != (title,due,remind):
                        raise ValueError("That task ID already belongs to a different request")
                    return
                count = db.execute("SELECT count(*) FROM sample_tasks WHERE scope=?",(scope,)).fetchone()[0]
                if count >= TASK_CAP:
                    raise ValueError("Sample task limit reached")
                db.execute("INSERT INTO sample_tasks VALUES (?,?,?,?,?,?,NULL,NULL)",(scope,task_id,title,now,due,remind))
            elif row is None:
                raise KeyError("Task not found in this workspace")
            elif action == "complete":
                db.execute("UPDATE sample_tasks SET done=coalesce(done,?) WHERE scope=? AND id=?",(now,scope,task_id))
            else:
                if row["done"] is not None or row["remind"] is None or row["remind"] > now:
                    raise ValueError("No active reminder to acknowledge")
                db.execute("UPDATE sample_tasks SET acknowledged=coalesce(acknowledged,?) WHERE scope=? AND id=?",(now,scope,task_id))
