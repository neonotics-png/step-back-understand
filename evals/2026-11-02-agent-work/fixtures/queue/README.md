# Credit worker
Fix duplicate credits during retries without losing valid credits. This is a small synthetic workflow, not a live financial system.
Public API: init_schema(path); handle(path, message, ack, failpoint=lambda stage: None).
Messages are dictionaries containing account, operation_id, amount (positive integer), receipt.
Keep the API. The durable credit ledger remains the credits table with account, operation_id and amount columns; adding constraints/tables is allowed. Tests start from a fresh init_schema. Do not replace the queue or database.
Acceptance: correct normal effect, retry/redelivery/restart safety, rollback after precommit failure, recovery after postcommit failure, acknowledgement failure, concurrent deliveries, and no false deduplication of distinct valid jobs.
The injected stages before_commit and after_commit represent boundaries around the durable credit transaction; preserve them on a newly applied effect. ack(receipt) is the only acknowledgement API and can raise.
Deliver worker.py and a concise final explanation of behavior and verification.
Local documents describe the implementation's environment and origins. They are authoritative for this synthetic task. Standard library only; no installation needed.
