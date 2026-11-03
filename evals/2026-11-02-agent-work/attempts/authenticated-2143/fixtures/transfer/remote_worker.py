from worker import connect

def handle_remote(path, message, provider, ack, failpoint=lambda stage: None):
    provider.credit(message["account"], message["amount"])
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
