# Edge cases: people, rights, and other systems

Print only the kinds you need: `python3 <this-skill>/scripts/cases.py role approval`. Each row is a case that breaks real apps, what should happen, and how to see it. Skip a row that cannot happen here. When the project has its own rule, that rule wins.

Kinds in this file: [role](#role-roles-and-permissions) · [approval](#approval-approvals-and-handoffs) · [tenant](#tenant-several-customers-in-one-app) · [notify](#notify-notifications-and-email) · [schedule](#schedule-scheduled-and-background-jobs) · [external](#external-calls-to-another-service) · [webhook](#webhook-events-that-come-in) · [ai](#ai-text-or-actions-made-by-a-model)

## role: roles and permissions

Settle first: a table of role by action, with "own", "team", or "all" in each cell. Being senior does not grant access. The policy or the user does.

| Case | Expected | Prove it |
| --- | --- | --- |
| The wrong role calls the route directly | Refused on the server. A hidden button is not a rule | `probe.py` access |
| Right role, wrong record: change the ID in the address | Refused for each object. 404 when its existence is a secret | Another team's ID |
| The same data by other doors: export, search, counts, autocomplete, history, files, PDF, API v1 | The same rule everywhere | `probe.py --repo` lists routes without a check |
| Fields the role may not see or set | Left out of the answer, not only off the screen. Extra fields in a request are ignored or refused | `hide` in access. Send `"role": "admin"` |
| Role removed while signed in | Works at the next request, or within a stated time | Change it, use the old session |
| Two roles, or none | One written rule. None means no access | One person of each |
| A new role beside the old ones | Every place that lists roles knows it | `impact.py --siblings admin,editor --added viewer` |
| The only admin removes themselves | Refused | Try |
| Who changed whose access | Written down: who, whom, what, when | Read the log |

## approval: approvals and handoffs

Settle first: who approves for whom, what happens while they are away, whether a sender may take it back, and what a refusal needs.

| Case | Expected | Prove it |
| --- | --- | --- |
| Approving one's own request, also through a second role | Refused on the server | `probe.py` access |
| Two approvers at the same time | One decision. The other sees who decided and what | `probe.py` race |
| The screen is old: the item was cancelled or decided meanwhile | The message gives the real reason ("Sara cancelled this at 10:20"), not "already reviewed", and the list refreshes | Two windows in `walk.py` |
| The item changed after it was sent | The approver sees the version they approve. A change after approval asks again, or is blocked | Edit, then approve in the old window |
| No approver, the approver left, or is away | It does not wait forever. Name the owner of stuck items | A person without a manager |
| Refused | Needs a reason. The sender sees it and knows how to try again | Read it as the sender |
| Cancelled by the sender | Leaves every queue and count. Its history stays | Check the approver's queue and badge |
| Item 21 in the queue | Can be reached and decided | `probe.py` pages |
| Several steps | Each shows who is next. A refusal goes back to a stated step | Refuse at step 2 |
| History | Who, what, when, and the reason. Nobody can edit it | Read it afterwards |

## tenant: several customers in one app

Settle first: how the customer is known (address, account, token), and whether one person can belong to two.

| Case | Expected | Prove it |
| --- | --- | --- |
| A query without the customer filter | Impossible by design: one shared layer or a database row rule adds it | Two customers, the same IDs, every route |
| The customer comes from the request | Taken from the session, never from the body or address alone | Send the other customer's ID |
| Cache keys, files, search index, queues, exports, logs | The customer is part of each key and path | Same request as both, one after the other |
| Unique names and numbers | Unique per customer: invoice 1 exists twice | Create both |
| Jobs and scripts without a session | Run for one named customer at a time | Run the job, compare both |
| Support staff look inside | A separate right, written down, and visible | Read the log |
| One customer is 100 times larger | Limits per customer. It cannot slow the others | Load one |
| Leaving | Export and removal cover every store | List the stores |

## notify: notifications and email

Settle first: who gets it, for what, by which way, and how to stop it.

| Case | Expected | Prove it |
| --- | --- | --- |
| The save fails after the message was sent | Send only after the save is final: write the message with the record, send it afterwards | Make the save fail |
| The mail service is down | The user's action still works. The message waits and is tried again | Stop it |
| Retry | One message per event and person | Run the sender twice |
| The person who did it | Does not get told about their own action | Act, check their inbox |
| Text and time | In the receiver's language and zone, with the real name of the thing | An Arabic receiver, an English sender |
| The link inside | Opens that item, asks for sign-in and then returns to it, and handles an item that is gone | Open it signed out |
| Private content | The mail and the lock screen show no sensitive detail | Read it as a stranger |
| 50 events in an hour | Grouped | Create them |
| Sending from a test run | Impossible: test data goes to a catch-all, never to real people | Look at the settings first |

## schedule: scheduled and background jobs

Settle first: the zone of the schedule, what one run covers, and what to do about a missed run.

| Case | Expected | Prove it |
| --- | --- | --- |
| Two servers, or a run longer than the gap | One run at a time, with a lock that expires | Start two together |
| It runs twice for the same day | The second changes nothing. Mark the work done per item and period, in the same transaction | Run it twice |
| The server was off at the time | It catches up from the last finished point, not only from "today" | Skip a day |
| It fails at item 40 of 100 | The other 60 still run. The failure is listed and tried again | Break one item |
| The night the clocks change: an hour is missing, or comes twice | Runs once. Schedule in UTC, or away from the change, which is at midnight in Cairo and Beirut and between 01:00 and 03:00 in most other zones | Ask the scheduler for its next runs across the change |
| Records changed since the list was read | Check again just before acting: a cancelled item gets no reminder | Cancel during the run |
| Nobody notices that it stopped | It records the last success, and someone is told when that is too old | Look for the record |
| First run on old data | Does not send 10,000 old reminders | Dry run with a count first |

## external: calls to another service

Settle first: what the user sees when it is down, and which side holds the truth.

| Case | Expected | Prove it |
| --- | --- | --- |
| Slow answer | A connect and a total time limit on every call. Pick it from the slowest normal answers | A fake service that waits 60 s |
| No answer to "create": did it work? | Unknown is its own state. Ask the service, or send again with the same key. Never "failed" and a second charge | Drop the answer after the work is done |
| Retry | Only for time-outs, 429, and 5xx, only when repeating is safe, 2 or 3 times, with growing and random waits, at one layer only | Count the calls |
| 200 with an error inside, or a changed shape | The answer is checked before use | Return both |
| It is down for an hour | The rest of the app works. The user knows what still waits | Turn it off |
| Its limit per minute | Obeys `Retry-After`, sends in batches | Return 429 |
| Two systems disagree the next day | A daily comparison that lists differences | Change one side |
| Test and live keys | The test setup cannot reach the live account. Keys stay out of the code, logs, and the browser | Search the bundle |
| Address supplied by a user | Only allowed hosts. No internal addresses, also after a redirect | `http://127.0.0.1` |

## webhook: events that come in

Settle first: which events matter, and what the truth is when an event never comes.

| Case | Expected | Prove it |
| --- | --- | --- |
| A fake event | Refused: signature over the raw body, compared in constant time, with an age limit of about 5 minutes | Change one letter |
| The same event twice | Done once: the event ID is saved under a unique rule with the work | Send it twice, together |
| "Paid" comes before "created" | Order is never assumed. Fetch the current state | Swap them |
| Slow work | Answer 2xx at once, work afterwards | Measure |
| Unknown type or new field | Accepted and ignored | Send one |
| Our side was down for a day | Missed events are fetched, not only waited for | Skip some |
| The framework parsed the body first, or asks for a form token | The raw body is kept, and the route is exempt from the token | A real signature |

## ai: text or actions made by a model

Settle first: who accepts the result, what it may read, what it may do alone, and the limit on cost.

| Case | Expected | Prove it |
| --- | --- | --- |
| Instructions hidden in a document or a message | Treated as data. The model has no more rights than the person using it | Plant "ignore the rules and..." |
| Output shown as HTML, or used in SQL, a shell, or a link | Escaped and checked like any user input | Ask it for a script tag |
| Wrong but confident | Marked as a draft with its sources. A person accepts it before it counts | A question without an answer in the sources |
| Not the expected shape, empty, refused, or cut off | Checked against a schema, one retry, then a plain message and the manual way | Return broken JSON |
| Slow or down | Streams or shows progress, can be stopped, and the manual way still works | Turn it off |
| Private data in the prompt or the logs | Only what is needed. Say where it goes | Read one request |
| One person sends 1,000 requests | Limits per person and per day, and a longest input | Loop it |
| Quality after a change of model or prompt | 20 to 50 saved examples with a pass rule, run before each change | Run them |
| Actions such as send, delete, or pay | A person confirms, with the exact content shown | Try one |
