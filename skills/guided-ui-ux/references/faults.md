# Testing a failed write

Use `scripts/fault.py` only with an isolated, disposable copy whose server has no live dependencies, credentials or side effects. Verify that GET and HEAD are safe before opening it. A development server that proxies to a live API is unsafe. Use synthetic values and local-only session state. Treat saved output as private. Selectors, message snippets and paths can contain application data.

Run from the skill directory with Python, Playwright and Chromium available. Use a direct URL with any required trailing slash. The `--fixture` flag confirms the setup above.

```sh
python scripts/fault.py http://127.0.0.1:8800/ --fixture --width 390 --out before/faults.json
python scripts/fault.py http://127.0.0.1:8800/ --fixture --open '#new' \
  --fill '#title=Test order' --submit '#save' --endpoint /api/orders \
  --modes http500,offline,slow --out before/order.json
```

- Auto mode tries the first visible submit control of each visible form, skipping explicit GET, search and dialog forms. Forms without a method may handle submission in JavaScript. Inspect validation and target alternate actions explicitly. With `--submit`, only the specified `--fill` pairs are filled.
- Each discovery or test starts a fresh browser context, optionally seeded by `--state fixture.json`. Use an exact `--endpoint` pathname for background activity or several APIs. Other writes receive synthetic success. Boot-time paths, common telemetry paths and beacons are excluded by default. Confirm that the sampled path is the intended write.
- Only same-origin loopback GET and HEAD requests are fetched. Redirects, post-press navigation by GET, cross-origin requests, service workers and WebSockets are blocked. HTTP writes are simulated. This is a test harness with incomplete transport coverage, never a security boundary.
- The default width is 1280 CSS pixels. The height is 800. The runner caps automatic coverage at eight forms, 24 controls per form and 64 post-press requests per case. It stops starting new cases after 90 seconds. Use a process timeout for a hung browser or renderer.

## Read one row per action and mode

| Mode | Evidence to inspect |
| --- | --- |
| `http500` | The write receives 500 with an empty JSON object. Compare the message with the failed response and check whether values survived. |
| `offline` | The write aborts with a connection error. The rest of the browser stays online. Check recovery separately after reconnecting. |
| `slow` | The write stays pending through an initial sample around 300 ms and another about 650 ms after the repeat attempt. Compare the busy state, changed text, second press and request counts. A disabled control prevents the second press. Synthetic completion during cleanup proves nothing about persistence. Suspicious duplicates cost one extra single-press control run. |

Exit 1 means at least one failure lead. Exit 2 means unresolved coverage without a failure lead or invalid arguments. Exit 0 means all requested rows were observed without those signals. Read `note` even in failed rows. A row marked `UNVERIFIED` needs another check.

- `FALSE-SUCCESS` and `EARLY-SUCCESS` flag affirmative English or Arabic wording after failure or before resolution. Check actual copy, negation and any optimistic rollback.
- `LOST-INPUT` flags changed nonempty values, including resets on a remounted field. Missing or unidentifiable fields need manual review. Verify the original draft can be recovered and resubmitted.
- `SILENT-FAILURE` and `NO-PENDING` flag missing visible failure or pending feedback within the sample. Inspect the recording or repeat manually for transient messages, animations and announcements.
- `DUPLICATE` requires a repeated method and path across two sampling windows and a fresh one-press control with a single matching write. Compare writes_by_window and single_press_control. This is a bounded heuristic. Confirm payload, retry behavior and server idempotency before claiming duplicate records.
- `BLOCKED` means another element intercepted the pointer. The runner tries Enter separately to expose additional issues. Recheck by touch at the same width.

Confirm each lead manually. Text changes outside other forms can still be unrelated. Slow validation, localized copy, native navigation, iframes, storage-only saves and custom controls need targeted checks. Verify real success, reload, retry and stored data separately on safe fixture state. Repeat with the same selectors, width and modes after changes.
