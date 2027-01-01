# Measure performance as part of the user journey

Use when performance, mobile responsiveness, large lists or animation is in scope. In narrow visual work use a short baseline and a matched check for any change that can affect rendering. Load the relevant branch only.

## 1. Freeze the outcome and metric

- Define the real starting state and finish event: populated usable list, selected result, opened document, correct response or committed record. Record viewport/device, runtime build, data size, network and CPU conditions, cache state and input mode. Separate first paint, usable content, action acknowledgment and actual task completion. An early placeholder can be useful but cannot prove the task is faster.
- For a long list verify complete keys, order, count and actions before timing. On deferred/paged data, request a sort or filter before the remainder is rendered, then after. Test a known record outside the initially loaded window that should appear first. Global sort must choose its membership before slicing a rendered subset. If the product intentionally sorts only the loaded portion, make that scope and recovery clear. Include ties and direct entry. Use record-scope.md for exact membership.
- Freeze the accepted behavioral controls. Do not obtain speed by reducing records, changing outcomes, stripping essential accessibility names or hiding operations. Capture at least one compact and one desktop control.

## 2. Diagnose the cost

Use browser or native profiling tools. For web use standard navigation/resource timing, browser performance tracing, or CDP metrics when supported. Record document and total encoded body bytes separately, cache/encoding status, scripting, layout, main-thread task time, layout shifts and action timing where applicable. Browser CPU throttling and shaped local network are reproducible lab conditions, not real field metrics. Do not claim INP or LCP from a custom click or first-paint measurement. If a metric is unavailable, leave it unverified.

Select the likely bottleneck and test the smallest feasible change. For hydration, inspect which markup really reaches the browser, which rows are replaced and how often initialization runs. Do not trade a visible usable fallback for an invisible wait. When server rendering already shows useful content, inspect a startup filmstrip or equivalent and measure its first visible correct rows and actionable state separately from fully hydrated list readiness; test input during the transition and investigate increased layout shifts even with a faster final render. Test the actual failure path, not only the intended timer or catch block: disable JavaScript where an existing no-JS path works, interrupt an asset/fetch, and ensure a reachable recovery or truthful error remains.

| Observed cost | Candidates | Risk to check |
| --- | --- | --- |
| Repeated template whitespace or duplicated markup | Remove safe repeated whitespace; reuse markup; avoid sending derived duplicates | Text, accessibility, copy/export, inline spacing, compressed vs uncompressed transfer |
| Large DOM, expensive offscreen layout | Use native containment/content-visibility where supported; use the existing list windowing; reserve realistic sizes | Height change on scroll, hit testing, focus, find, print, sticky controls, scroll restoration and all records |
| Duplicate server-rendered rows replaced during hydration, duplicate initialization or node writes | Skip genuinely redundant work, keep usable initial content and preserve equivalent nodes | Slow, blocked or disabled script, interrupted fetch, stale selection, keyboard focus and initialization recovery |
| Synchronous per-row measurement or event setup | Batch DOM reads/writes; use suitable delegated events and cache derived values with invalidation | Dynamic insertion, nested targets, keyboard, sorting and cleanup |
| Expensive sorting or filtering | Compute on complete applicable records before rendering; reuse stable keys and precomputed sort values | Ties, full result membership, stale async reply, selection and navigation |
| Large assets or expensive motion | Match asset sizes, defer genuinely secondary work, use transform/opacity where appropriate and reduced motion | First meaningful content, input responsiveness, missing assets, visual shift, final state |

Prefer a local profile-guided improvement; do not broadly change dependencies or implementation just to pursue a timing target. If an optimization changes list geometry, test a real next-page tap after a long scroll and inspect the resulting URL and record IDs before calling it verified.

## 3. Compare paired runs

Keep the original and candidate stable. Run a discarded warm-up, then preferably at least five matched blocks in fresh comparable contexts. Alternate or rotate variant order, use the same data and browser, isolate other work when possible, and retain every failed sample. Separate cold from warm/cache profiles. Test a representative slower CPU or network profile as well as the usual environment when performance matters. Record median and spread; use enough field observations for tail percentiles. Avoid averaging dissimilar routes or devices.

A function microbenchmark or document-size reduction is a diagnostic, not an end-to-end release gate. Measure the normal open and the primary subsequent action, with the same successful output, after optimization. If baseline sorting returned the wrong membership, timing that wrong sort is not a comparable speedup for the corrected sort; report timings separately. Require correctness, user-visible readiness and action outcomes to pass before claiming overall gains.

If the budget permits only a small sample, report bytes or measured work separately and treat timing as directional. A repeatable decrease in encoded bytes does not guarantee latency improvement. When a candidate gets faster on one axis but slower on another, name the trade-off. Revert or fix a newly introduced important regression within scope before shipping. Never silently discard a failed or incomplete sample.

Optional offline helper from the skill folder:

```sh
python scripts/performance.py comparison.json
```

Example schema (five blocks shown). Values must use the same cost unit. Set ok only when the corresponding task outcome is correct and complete and the observation was made under the matched profile.

```json
{"metric":"list-ready milliseconds","profile":"cold 390px CPU4x same fixture",
 "threshold_pct":10,"samples":[
 {"block":"1","before":{"value":500,"ok":true},"after":{"value":400,"ok":true}},
 {"block":"2","before":{"value":510,"ok":true},"after":{"value":410,"ok":true}},
 {"block":"3","before":{"value":490,"ok":true},"after":{"value":390,"ok":true}},
 {"block":"4","before":{"value":505,"ok":true},"after":{"value":395,"ok":true}},
 {"block":"5","before":{"value":495,"ok":true},"after":{"value":405,"ok":true}}]}
```

The helper reports independent medians, paired median changes, ranges, paired directions and adverse blocks. If any matched sample worsens by the chosen threshold (or increases from zero), inspect those blocks, the cause and user consequence; a favorable overall median does not waive severe intermittent stalls. A candidate-only failed outcome is a possible introduced regression, not a timing improvement; reproduce it separately. A zero baseline leaves relative change undefined, so use absolute changes and explain practical significance. It requires at least five complete blocks, a declared effect threshold (10% is a practical exploratory default, choose based on the task), and at least 75% of blocks in the same direction. It describes one lower-is-better metric in one profile. It cannot verify actual timings, match conditions for you, establish causality, substitute for other metrics, or provide statistical significance. Exit 1 flags a measured regression, 2 an unverified timing comparison, 0 an improvement or no clear change; inspect the status, requires_review, ranges, and adverse_blocks. Exit zero is not a release decision. Keep correctness, transfer, work, wall time and input handling as separate rows.

## Complex reports and localized views

Pair a complete initial render with one common action and a second, infrequent operation. Example sequence: filter, inspect the actual record, reopen a different result, then restore. For expensive repeated markup, measure hidden media, repeated parses and full-row reconstruction before changing code. Reuse only when invalidation is defined. Check a real attachment if supported. Compare repeated action costs separately from first launch. Verify URL state, sort, focus and action identity even on nested targets. A smaller DOM or a faster handler alone does not prove faster use. Measure at the same viewport scale when possible. If an unusably tiny page becomes readable, report the scale change. Separate input, render, data and navigation costs when diagnosing regressions. For a direction fix prefer isolating the specific technical values once during rendering over scanning or re-writing the whole document on each interaction.

The comparator retains its original status calculation for compatibility. Check requires_review even on an improvement. median_disagreement flags when the percentage change between group medians and the median of paired percentages fall in different threshold bands. Show both values and repeat before claiming consistent benefit. Undefined paired percentages also require review. Record background load, interleave variants and do not present laboratory samples as field data.

### Cost of visual refinement

Start with the same genuine data and density. Record the layout viewport and apparent text scale before comparing. An unreadable auto-shrunk page is a poor speed target. Aim for both readable scale and low work. Profile broad selectors, synchronous reads after writes, duplicate mobile rows, listeners added per cell and re-rendering the entire view on small edits. Use progressive enhancement with an immediate native path. Check an early interaction during startup. A benchmark that samples DOM nodes before the correct language or controls are ready measures only a lower bound. Verify the visible state separately.

If times regress, isolate the suspect change on a disposable copy. Compare the same action with and without that layer, verifying correct output both ways. Keep the quietest implementation that preserves the visual advantage. If the extra time only appears in one run, repeat in a new order before attribution. A higher appearance score cannot clear an unresolved performance concern. Report which layer was retained or removed and what still needs measurement.

### Check the cost of measuring

Reading every row's width, bounding box or visible text inside a frame callback can force offscreen layout. This can distort the comparison when a candidate uses deferred rendering. Record the same user event and completion condition. Where possible measure through the next presented update with a cheap state or identity signal. Then validate visible content, full membership and real interaction outside the timed interval. Check that a newly visible record is usable without a second input. If a slowdown may come from the observer, keep that result and repeat with a lighter observer under the same profile. Include the original method in the repeat and record time spent in each observer. If conclusions disagree, report sensitivity and investigate. Do not erase an unfavorable measurement, silently weaken correctness or treat a DOM marker as a user-visible outcome.


## When a visual refinement adds work

Count the cost of a status strip, typography, locale formatting and rich text decoration against the unchanged state. Avoid a new dependency for a small edit. Use the existing responsive and localization system. Prefer one rendering pass and one authoritative record. Measure readiness and the actual input separately. If a repeated instrumentation read forces layout, keep the geometry probe apart from the input timer. In an editor distinguish first visible text, durable writes and error feedback. A quick render with a lost draft cannot count as a speed win. For a conflict check prefer a revision signal or a verification at save. Avoid full-document decoration and reading live layout on each input.

If the direction changes between runs, preserve the original blocks. Repeat in balanced order on fresh contexts. Report milliseconds as well as ratios, compare paired changes with aggregate medians and retain all failed samples. Flag any repeatable slowdown and reduce reversible visual work first. For tiny utilities with a fast startup, remove added decoration before accepting slower readiness. No clear change does not establish parity.
