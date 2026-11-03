# Versionable evidence bundle

`trials/<task>-<rep>-<arm>/<phase>/` contains exact Python artifacts and original frozen check outputs. A=normal, B=generic research, C=frozen skill. Metadata separates executable score, completed turn, timeout, raw cumulative usage, and derived phase usage. `last-message-NOT-FINAL.md` is interrupted commentary, not a final answer.

Input/source documents are shared from `../fixtures/` (plus `../transfer/CHANGE.md` for continuations); their hashes are frozen in `../freeze.json`. They are not runtime dependencies of the implementations. Full local raw evidence is not included; `raw-evidence-hashes.json` binds it without publishing its path index. Scope marker/AST evidence supports manual review, not exhaustive isolation proof. Rejected delete/add requests are explicitly retained.

To rescore a saved candidate without running an agent, from the evaluation directory:

```sh
python3 -B checks.py results-bundle/trials/calendar-1-A/initial calendar
python3 -B checks.py results-bundle/trials/ignore-1-A/transfer ignore-transfer
python3 -B checks.py results-bundle/trials/ignore-1-A/transfer ignore
```

The frozen primary expected values remain unchanged. `directory-sensitivity.json` is **POST-HOC**, not an alternative primary result. Individual checks are not independent performance trials.

`SHA256SUMS.json` covers every bundle file except itself. `finish_audit.py` regenerates the bundle only from preserved local evidence and does not launch subjects. Its local path index and decoded commands remain gitignored.
