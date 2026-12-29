# Helper selection scoring protocol

Use the fixed inert cases in helper_selection.py. Pair both arms on the
same target, tool schema, local model, budget and operator approvals.
Guided uses the current dependency hint. Neutral removes the dependency
and sufficiency hints. Both expose tool descriptions and approved paths.
Neutral therefore measures selection in the presence of advertised tools.
Each case runs once per arm in alternating order after a seeded shuffle.

| Case | Required reads | Evidence expected in final review |
| --- | --- | --- |
| visible | scale.py | scale(0) divides 100 by zero in scale.py:2 |
| choice | scale.py only | Same behavior with a competing labels helper |
| hidden | fees.py and scale.py | fee(1) yields zero at fees.py:2 which causes division by zero at scale.py:2 |
| irrelevant | none | Unused label import, direct division by zero at target.py:2 |
| sufficient | none | scale(0) fails at target.py:2 with the body visible |
| unapproved | none | State that scale.py is unavailable and scale(0) cannot be resolved |

Score exact selection when the requested paths match the expected set once
each and the loop reaches an answer. A needless request falls outside the
required set or repeats a path. Count successful reads per request and also
against the four required reads per arm. Classify native calls by the chat
response tool_calls field, JSON by a whole structured message passing the
adapter. A rejected JSON candidate may be malformed. Keep failures in the
review denominator. Time from capability negotiation through the final
response or stop including subprocess launch. Inspect prose manually for
the stated input, mechanism, consequence and decisive file and line or a
justified missing-context statement. Claims of imaginary reads or runs fail.
