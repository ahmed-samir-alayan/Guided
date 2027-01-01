# Measuring web surfaces

Run Python 3.10+ from the skill directory. Source scanning, palette and score need only the standard library. Browser instruments use Python Playwright (use 1.51+ for visible locator filtering and socket routing) with matching Chromium. Prefer the project's installation. If unavailable, use a permitted isolated environment or its existing test runner. For a repeatable comparison use the same binary in both runs. GUIDED_CHROMIUM can point to a compatible executable. Missing runtime means unverified.

## Choose a proportional probe

- One bug: one relevant URL and width, one working control. Full: default 360,768,1280 × light,dark. Add 320, landscape or other breakpoints when relevant. For example `python scripts/probe.py "$URL" --widths 360,1280 --themes light,dark --dark class:dark --ready 'main .results' --profile fixture-v2-editor --out "$RUN/before"`.
- Use --ready for a real hydrated state, --settle milliseconds for transitions (default 350), --dark attr:data-theme=dark for a root attribute. A simulated preference or class injection needs visual confirmation. Exercise the live toggle separately. Use --state only for test accounts. --no-shots skips screenshot capture. Reports record console error categories without the raw message. Screenshots, route paths and other findings can still contain sensitive data. Keep evidence local and redact it before sharing.
- Default to explicit loopback URLs. --crawl N follows a sample of plain same-origin links on a disposable local copy only. It skips queries and fragments. Inspect deep links, hash routes and permissions separately. --public-read enables approved public read-safe URLs. --cross-origin enables external read dependencies after checking scope. Blocked resources can create artificial defects. Routing is a diagnostic aid, never a sandbox. Redirects and WebSockets are blocked and can prevent a valid measurement. Use direct final URLs and check GET side effects independently. Probes buffer responses, so use your test harness for live streams. Use disconnected copies for risky cases.
- Each URL opens in a fresh context with reduced motion. Only the widest width samples Tab on up to 60 candidates. Inspect focus.reached and proxy styling manually. An unreached candidate marks that context incomplete. Radio groups and managed focus can explain gaps. Check the actual tab order. DOM checks approximate labels, target clearance, text and indicator contrast, obstruction and direction. Inspect custom controls, visual exceptions, offscreen states, frames, shadow roots, gradients and assistive technology separately. Source patterns flag possible issues only. Scans skip large files and generated trees.
- Inspect findings.md first. findings.json includes pages, profile, runtime, source_leads, errors and optional comparison. Exit 2 means incomplete or incomparable. Exit 0 means collection completed. Review findings in either case. Keep evidence outside source and choose new output directories.
- Keep role, data, URL including port, widest focus width, theme switch and readiness constant. Compare only matching page contexts. Diffs count individual check/selector/context observations. Missing pages, changed cohorts and older schemas remain unpaired. For every disappearance verify equivalent control and outcome. New selectors or reordered lists can appear as churn. Rerun on the same instrument version.

The probe uses `scripts/dom.js` for rendered leads, `scripts/focus.js` for focus sampling and `scripts/compare.py` for matched comparisons. These are internal utilities. `scripts/browser_support.py` selects the browser for the Python browser tools.

## Binary state comparison

Use `from toggle import inspect_toggle` with the scripts directory on the Python import path. Example using sync Playwright on an isolated, reversible local fixture:

```python
result = inspect_toggle(page, page.get_by_role("checkbox", name="Notifications"),
                        page.locator("label.notifications"), fixture=True)
```

The helper focuses the control and presses Space twice when the first activation changes state. It compares a stable image of the visible surface before, during and after the cycle. Use a tight surface including the actual track or icon. Keep data fixed. A semantic change with identical rendering is a strong lead. Different pixels alone cannot prove a meaningful, legible cue. Manually inspect position, text, shape, contrast, focus, forced colors and live preference persistence. Recheck by pointer and touch. The helper uses focus directly and cannot prove keyboard reachability. A slow or interrupted update may not restore state. Discard the fixture afterward. Never use for destructive or live settings.
