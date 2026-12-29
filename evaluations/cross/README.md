# Python review fixtures

Each child directory supplies an independent baseline. The evaluator copies
subject.py.txt to subject.py inside a fresh local Git working tree alongside
contract.py, README.md and docs/requirements.md. The contract files are unittest
examples for human inspection. The runner reads file contents only. The mutation
catalog lives outside the three roots in [cross_labels.json](../cross_labels.json).
Select by repo and use each after field as the complete replacement independently.

| Repository | Behavior change | Name failure | Safe control | Unresolved |
| --- | --- | --- | --- | --- |
| api | Admit an empty token | request_data | Explicit empty default | Delegate to vendor |
| finance | Change payout divisor | amount | Take divmod quotient | Delegate to vendor |
| files | Admit uppercase CSV | paths | Rename comprehension variable | Delegate to vendor |

For independent adjudication, withhold this table and the answer sheet. Give
reviewers only anonymized source pairs, the installed vendor assumption and
the project documents. Record the defect category, changed line, a witness
input or missing fact, and the expected document span before seeing predictions.
