# Validation

Guided Tour provides instructions that an agent applies to the project it can inspect and run. These checks describe the local evaluation of the initial release candidate.

| Area | Evidence |
| --- | --- |
| Skill package | The installed instructions passed the skill validator and Codex discovered the local copy. |
| Extension preview | Launched an Arabic tour, opened a chapter from the index, inspected the rendered card and spotlight, and verified that exit restored launcher focus. |
| Narrow bilingual layout | Switched the chapter index between Arabic and English in a 336 px browser fixture. Checked horizontal fit, matching corner radius, and clearance around Save. |
| Keyboard interaction | Used Enter, Tab, and Shift+Tab across the host form and guide. Verified that Escape closed the host menu first and a second Escape dismissed the guide. |
| Delayed save | A failed save preserved the draft and step. Retry completed the task. An earlier save result left the reopened tour’s step active. |

The extension preview and the independent fixture ran in a desktop browser. Native toolbar dismissal and reopen, actual screen-reader announcements, and touch with a real soft keyboard remain unverified. The package follows the open Agent Skills format. Discovery and behavior on other agent hosts depend on the host and were not tested in this release check.
