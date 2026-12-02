"""Run durable public-literature jobs using Merlin's existing research client."""
from contextlib import closing
import argparse
from hashlib import sha256
import json
from pathlib import Path
import signal
import sqlite3
from threading import Event
import uuid



def open_queue(root):
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root / "jobs.sqlite3", timeout=10)
    db.row_factory = sqlite3.Row
    with db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, query TEXT NOT NULL, source TEXT NOT NULL,
                result_limit INTEGER NOT NULL, status TEXT NOT NULL, result TEXT
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS research_evidence (
                job_id TEXT NOT NULL, source TEXT NOT NULL, digest TEXT NOT NULL,
                body BLOB NOT NULL, PRIMARY KEY (job_id, source)
            )
        """)
    return db


def submit_job(db, query, source="all", limit=10):
    if not isinstance(query, str):
        raise ValueError("Enter a research query")
    query = " ".join(query.split())
    if not 2 <= len(query) <= 200 or any(ord(char) < 32 for char in query):
        raise ValueError("Enter a query of 2–200 characters")
    if source not in ("all", "arxiv", "crossref"):
        raise ValueError("Choose Crossref, arXiv, or both")
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("Choose a limit from 1 to 20")
    job_id = uuid.uuid4().hex
    with db:
        db.execute("INSERT INTO jobs VALUES (?, ?, ?, ?, 'queued', NULL)",
                   (job_id, query, source, limit))
    return job_id


def get_job(db, job_id):
    row = db.execute("""
        SELECT jobs.*, (SELECT group_concat(source) FROM research_evidence
                        WHERE job_id=jobs.id) AS evidence_sources
        FROM jobs WHERE id=?
    """, (job_id,)).fetchone()
    if row is None:
        raise KeyError(job_id)
    record = dict(row)
    if record["result"] is not None:
        record["result"] = json.loads(record["result"])
    sources = record["evidence_sources"]
    record["evidence_sources"] = sorted(sources.split(",")) if sources else []
    return record


def read_evidence(db, job_id, source):
    row = db.execute(
        "SELECT body, digest FROM research_evidence WHERE job_id=? AND source=?",
        (job_id, source),
    ).fetchone()
    if row is None:
        raise KeyError(source)
    if sha256(row["body"]).hexdigest() != row["digest"]:
        raise ValueError("Stored evidence failed its SHA-256 check")
    return row["body"]


def list_jobs(db):
    return [dict(row) for row in db.execute(
        "SELECT id, query, source, status FROM jobs ORDER BY rowid DESC LIMIT 50")]


def work(root, db, search, stop):
    import fcntl

    with (root / "worker.lock").open("a") as lock:
        # A stopped worker leaves its active job queued. This read-only retrieval
        # can safely repeat if a worker exits before committing the result.
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        while not stop.is_set():
            job = db.execute(
                "SELECT * FROM jobs WHERE status='queued' ORDER BY rowid LIMIT 1"
            ).fetchone()
            if job is None:
                stop.wait(1)
                continue
            artifacts = {}
            try:
                result = search.search(job["query"], source=job["source"], limit=job["result_limit"],
                                       capture=artifacts.__setitem__)
                if {source: sha256(raw).hexdigest() for source, raw in artifacts.items()} != result["source_response_sha256"]:
                    raise ValueError("Captured evidence does not match source response hashes")
                status = "complete" if result["source_response_sha256"] else "failed"
            except Exception as exc:
                result = {"error_class": type(exc).__name__}
                status = "failed"
                artifacts.clear()
            with db:
                db.executemany(
                    "INSERT INTO research_evidence VALUES (?, ?, ?, ?)",
                    [(job["id"], source, result["source_response_sha256"][source], raw)
                     for source, raw in artifacts.items()],
                )
                db.execute("UPDATE jobs SET status=?, result=? WHERE id=?",
                           (status, json.dumps(result), job["id"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=Path("/state/research"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("work")
    submit = commands.add_parser("submit")
    submit.add_argument("query")
    submit.add_argument("--source", choices=("all", "arxiv", "crossref"), default="all")
    submit.add_argument("--limit", type=int, choices=range(1, 21), default=10)
    show = commands.add_parser("show")
    show.add_argument("id")
    commands.add_parser("list")
    args = parser.parse_args()

    with closing(open_queue(args.state_dir)) as db:
        if args.command == "work":
            from merlin.public_literature import PublicLiteratureSearch

            stop = Event()
            signal.signal(signal.SIGTERM, lambda *_: stop.set())
            signal.signal(signal.SIGINT, lambda *_: stop.set())
            work(args.state_dir, db, PublicLiteratureSearch(), stop)
        elif args.command == "submit":
            try:
                print(submit_job(db, args.query, args.source, args.limit))
            except ValueError as exc:
                parser.error(str(exc))
        elif args.command == "show":
            try:
                print(json.dumps(get_job(db, args.id), indent=2))
            except KeyError:
                parser.exit(1, "Job not found\n")
        else:
            print(json.dumps(list_jobs(db), indent=2))


if __name__ == "__main__":
    main()
