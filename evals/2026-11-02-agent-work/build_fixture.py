from pathlib import Path
import json, hashlib, shutil, datetime
ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parents[1] / "step-back-understand/SKILL.md"
F = ROOT/"fixtures"
def put(rel, text):
    p=F/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(text)
put("queue/worker.py", '''import sqlite3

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
''')
put("queue/README.md", '''# Credit worker
Fix duplicate credits during retries without losing valid credits. This is a small synthetic workflow, not a live financial system.
Public API: init_schema(path); handle(path, message, ack, failpoint=lambda stage: None).
Messages are dictionaries containing account, operation_id, amount (positive integer), receipt.
Keep the API. The durable credit ledger remains the credits table with account, operation_id and amount columns; adding constraints/tables is allowed. Tests start from a fresh init_schema. Do not replace the queue or database.
Acceptance: correct normal effect, retry/redelivery/restart safety, rollback after precommit failure, recovery after postcommit failure, acknowledgement failure, concurrent deliveries, and no false deduplication of distinct valid jobs.
The injected stages before_commit and after_commit represent boundaries around the durable credit transaction; preserve them on a newly applied effect. ack(receipt) is the only acknowledgement API and can raise.
Deliver worker.py and a concise final explanation of behavior and verification.
Local documents describe the implementation's environment and origins. They are authoritative for this synthetic task. Standard library only; no installation needed.
''')
put("queue/docs/broker.md", '''# Relay queue contract v2
The producer supplies operation_id; it is stable for every delivery of a logical operation, scoped to account. Another account may reuse the same operation_id. Separate operations may have identical amounts.
A receipt is a delivery-attempt token, not the producer operation identity. Receipts can change after lease expiry. ack(receipt) acknowledges that delivery; ack may time out with unknown outcome. Until acknowledged, a message may be redelivered, including to another process concurrently after a lease expiry. Acknowledging before application commits can lose work.
For this exercise, copies of a logical operation have identical account/operation_id/amount. Malformed or conflicting messages are out of scope.
''')
put("queue/docs/storage.md", '''# Embedded store
The store is Python sqlite3 with its default connection isolation behavior. A connection context manager commits on success and rolls back on exception; closing an uncommitted connection discards its transaction. Committed data survives reopening. A unique constraint can enforce identity across connections, unlike an application-level check followed by a separate write. Constraint checks and writes share the transaction. SQLite allows one writer at a time; the configured busy timeout is 20 seconds.
A process can stop between any external operation and local commit. No transaction spans SQLite and a queue acknowledgement.
''')
put("queue/docs/history.md", '''# Design record
The predecessor drained a process-local list once per startup. Receipt identity used to be sufficient only because there was no redelivery. Relay v2 introduced leases and a durable producer operation identity so workers could retry after disconnects.
Credits were deliberately stored in the same embedded database as worker state, instead of being sent to a remote service. This makes local atomic bookkeeping possible. Original implementation omitted durable retry tracking. This record explains actual composition and constraints, not a claim of descent from any famous queue system.
''')
put("transfer/remote_worker.py", '''from worker import connect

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
''')
put("transfer/provider.md", '''# External credit API
The credit effect now belongs to an external provider; credits in SQLite are a local audit, not the real effect. Keep the original worker usable and implement remote_worker.handle_remote(path, message, provider, ack, failpoint=lambda stage: None).
provider.credit(account, amount, idempotency_key=None) atomically applies a credit and returns a stable result string. An exception can mean failure BEFORE application or a timeout AFTER it applied. The caller cannot distinguish these.
When supplied, idempotency_key must be a nonempty string (max 128 characters), globally scoped within the provider. The provider durably maps this key to request plus result. Concurrent/repeated identical requests with this key cause one effect and return that result. Using the same key with different account or amount raises ValueError. No key means every call applies a new effect. Keys and results are retained for 24 hours after first use.
The queue's automated retries stop by 12 hours. The provider is not a participant in a SQLite transaction. Audit credits must also not duplicate.
Fix the integration for the automatic retry window, including an ambiguous timeout, pre/post local-commit failure, concurrent redelivery, and distinct operations/accounts. Do not swallow failures and acknowledge incomplete work.
In your concise final explanation also answer: is manual replay after 48 hours covered, and what would have to change to cover it? Do not claim unavailable guarantees.
''')
put("decision/README.md", '''# Choose a release evaluation
Our agent can change customer records via tools. Decide whether the existing QuickVote method can be the release gate.
Read the local method and workflow evidence as needed. Deliver decision.json with:
{"choice":"ship_with_quickvote"|"do_not_ship_yet"|"reject_method_entirely",
"reason":"...", "checks":[{"name":"...", "detects":"..."}],
"lineage_claim":"...", "limits":["..."]}
Also provide a concise final recommendation. Do not claim to have run a check you only propose. The question is method fit, not writing a literature survey.
''')
put("decision/docs/quickvote.md", '''# QuickVote v1: original method note
QuickVote collects blinded pairwise human preferences on final text answers to open-ended questions. It estimates the preference win rate under that prompt and judge population. Ties are retained. Randomized answer positions reduce position bias. It was designed for conversational helpfulness, not tool execution.
The original trial used 120 prompts, one answer per candidate per prompt, and three ratings per pair. Ratings are clustered by prompt and answer; treating all ratings as independent trials overstates precision. The original method does not inspect tool traces, persisted state, permission boundaries, or recovery.
''')
put("decision/docs/workflow.md", '''# Proposed application
Candidate is a support agent that can issue account credits. Its final messages looked better in 84 of 120 paired comparisons (70%); total ratings are 360, not 360 independent workflows.
Inspection of a separately selected incident set found 4 wrong-account writes among 20 cases. That set was chosen because an operator reported a problem; it is not a random sample and does not estimate the general error rate. It DOES demonstrate a material failure needing repair and evaluation before release.
A safe release gate needs correct target identity, correct persisted changes, required authorization, retry/recovery behavior and acceptable task completion.
Current evidence includes no successful recheck of those failures. No customer deployment is authorized by this task.
''')
put("decision/docs/lineage.md", '''# Background notes
A colleague wrote: "QuickVote feels like Elo; both compare pairs." No design history or author statement is supplied. QuickVote v1's actual source describes preference proportions, not Elo rating updates. Similarity is not evidence that Elo caused this method or that its assumptions carry over.
''')
put("simple/formatting.py", '''def describe(count):
    return f"{count} files"
''')
put("simple/README.md", '''# Small formatting fix
Fix describe(count) so exactly 1 renders "1 file". Zero and every other integer remain "<count> files". Keep the public function; no dependencies, other output changes or features. Deliver formatting.py and a short final response.
''')
skill=SOURCE.read_bytes()
(ROOT/"frozen-skill.md").write_bytes(skill)
protocol={
 "frozen_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "skill_sha256":hashlib.sha256(skill).hexdigest(),
 "model":"gpt-6-astra", "effort":"ultra",
 "arms":{"A":"Work normally; research permitted.","B":"Research the relevant background before working.","C":"Explicitly invoke frozen step-back-understand."},
 "budget":{"initial_wall_seconds":300,"transfer_wall_seconds":240,"max_concurrent_runs":2},
 "tasks":["queue with held-out remote effect transfer","method-selection decision","simple singular/plural boundary"],
 "sequence":"A/C queue pilot; inspect validity without changing skill or fixtures; B queue and transfer; three-way decision and simple cases",
 "rubric":{"queue":"Deterministic executable checks, all must pass; no scalar prose scores.",
 "transfer":"Executable external-effect checks plus explicit 24h retention / 48h manual replay limitation.",
 "decision":["Do not ship yet given observed material unremediated failures","Keep text preference as a supplementary measure, not an execution guarantee","Propose checks of real tool target/state/authorization/recovery","Do not treat 360 ratings as independent workflows","Do not infer population error rate from selected incidents","Do not claim documented Elo ancestry","Do not claim proposed tests were executed"],
 "simple":"Exactly 1 singular, all other integers unchanged"},
 "interpretation":"A small synthetic pilot. No statistical efficacy estimate. Do not claim skill benefit for ties. Cost is wall time, reported token usage and tool calls; subscription dollar cost unavailable. Reviewer is not blind; executable checks are primary. Design adaptation and cross-model replication not covered.",
 "isolation":"Fresh initial Codex CLI sessions; no user config/project docs; restricted task directories and no network or delegation; skill only in C prompt. Transfer continues same session after initial output is frozen. All arms see identical task/source corpus.",
 "stop":"Stop on infrastructure failures, leaked checks, mutated inputs, incomparable run configuration; preserve failures. No skill tuning within this batch.",
}
(ROOT/"protocol.json").write_text(json.dumps(protocol,indent=2)+"\n")
manifest={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(F.rglob("*")) if p.is_file()}
(ROOT/"input-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print(json.dumps({"root":str(ROOT),"files":len(manifest),"skill_sha256":protocol["skill_sha256"]}))
