import sqlite3

def connect(path):
    return sqlite3.connect(path, timeout=20)

def init_schema(path):
    with connect(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS credits (id INTEGER PRIMARY KEY, account TEXT NOT NULL, operation_id TEXT NOT NULL, amount INTEGER NOT NULL)")

def handle(path, message, ack, failpoint=lambda stage: None):
    db = connect(path)
    try:
        db.execute("INSERT INTO credits(account, operation_id, amount) VALUES (?, ?, ?)",
                   (message["account"], message["operation_id"], message["amount"]))
        failpoint("before_commit")
        db.commit()
        failpoint("after_commit")
        ack(message["receipt"])
    finally:
        db.close()
