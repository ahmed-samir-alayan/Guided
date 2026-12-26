# APIs, two people at once, and other services

## Contents

- [Contract](#contract)
- [Two at once](#two-at-once)
- [Repeat without harm](#repeat-without-harm)
- [Calls that can fail](#calls-that-can-fail)
- [Work across two systems](#work-across-two-systems)

## Contract

Follow the project's style first. These defaults are for a new or silent contract.

| Topic | Default |
| --- | --- |
| Who may call | Checked per object on every route. Lists are filtered in the query, not after it |
| Refusals | 400 or 422 bad input, 401 not signed in, 403 not allowed, 404 not there or secret, 409 the state changed, 429 too many |
| Error body | One shape for all: a stable code, a text for people, and the fields at fault. The screen translates by code. No stack trace |
| A refusal over state | Says the current state, and who changed it when allowed: "Cancelled by Sara at 10:20" |
| Lists | A largest page size, a unique last sort key, the total or a next cursor |
| Input | Only known fields are read. Never save the whole body as it came |
| Changing it | Adding an optional field is safe. Removing, renaming, or a new required field breaks callers: old mobile apps stay in use for months |
| New value in an answer | Old clients must survive a status they do not know |
| Outside callers | Find them before a change: other apps, exports, partners, saved links |

## Two at once

A check followed by a write is two steps, and another request fits between them. Make it one.

| Situation | Do |
| --- | --- |
| Status change | `UPDATE ... SET status='approved' WHERE id=? AND status='submitted'`. Zero rows changed means someone was first: read the row again and answer 409 with its state |
| Editing a form that others edit | A version number sent with the form and compared in the `WHERE`. In HTTP: `ETag`, `If-Match`, and 412 |
| "Only one of these" | A unique index. Catch its error and answer 409 |
| Stock, balance, or seats | One conditional decrease: `SET left = left - 1 WHERE id=? AND left >= 1` |
| Read, think, write over several rows | A transaction that locks the rows in one fixed order, or Serializable with a retry on error 40001 |
| Data in memory or one JSON file | One queue or lock around read, check, and write, with no waiting for other work inside |
| The rule itself | Prove it: `probe.py` race, 10 at once, one success, and one effect afterwards |

PostgreSQL's default level, Read Committed, checks the `WHERE` again after waiting for the other writer, which is why the first row works ([manual](https://www.postgresql.org/docs/current/transaction-iso.html)).

## Repeat without harm

Phones, browsers, and queues send again. The user double clicks.

1. The client makes one random key for the action, not for the attempt, and sends it each time.
2. The server saves the key, a hash of the body, and the answer, in the same transaction as the work, under a unique rule.
3. Same key and same body: return the saved answer. Same key, other body: 422. First one still running: 409. These are the codes in the current [IETF draft](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/), which is not yet a standard.
4. Keep keys for at least a day. [Stripe](https://docs.stripe.com/api/idempotent_requests) keeps them for at least 24 hours.

For a small app, a natural unique rule is enough: one claim per receipt number, one decision per claim.

## Calls that can fail

From the [AWS Builders' Library](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/):

| Part | Rule |
| --- | --- |
| Time limit | On connecting and on the whole call. Take a high percentile of normal answers, such as p99.9, plus room |
| Retry | Only what is safe to repeat, only server errors and time-outs, at one layer. Three tries at each of five layers can become 243 calls |
| Wait | Grows each time, up to a limit, with a random part |
| Stop | After 2 or 3 tries. Then a clear state for the user and a way to try again |

Do not hold a database transaction open during the call. Do not call inside a loop over rows without a limit.

## Work across two systems

One of them will fail while the other has finished. Pick by the harm:

| Way | Use when |
| --- | --- |
| Save the record and a "to send" row in one transaction. A worker sends it and marks it done | The default for email, webhooks, and search. The receiver must accept repeats |
| Steps with an undo for each: reserve, pay, confirm. Put the step that cannot be undone last, and make what follows it safe to retry | Several services each own data |
| A daily comparison that lists differences | Always useful for money and stock, beside one of the above |

Name each middle state in the data, such as "payment unknown". A state that has no name becomes a support call.
