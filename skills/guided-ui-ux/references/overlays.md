# Modal interaction test

Use only on a disposable local copy with safe open and close actions. Import scripts/overlay.py in a Python Playwright sync test. Add the absolute scripts directory to the test import path. Pass locators for **one** modal, opener and safe close action. Keep the existing fixture login, routing, mock data and test isolation. The helper drives real events without intercepting requests. Use a fresh page and discard it afterward.

```python
from overlay import inspect_modal
result = inspect_modal(page, page.get_by_role("button", name="Edit"),
                       page.locator("#editor"), close=page.locator("#cancel"),
                       fixture=True, resize=360, tabs=40)
print(result)
```

Interpret each check separately. Confirm the dialog name in the accessibility tree. The name probe checks markup, and the tab sampling looks for a return to the starting control. A long list, a programmatically focused heading or a focus redirect may require a manual traverse. A cycle can also be too short. Check all expected controls in order. An absent step, timeout or missing selector stays unverified. Reproduce failure manually before claiming harm.

The script starts with focus on the trigger. Check whether Tab can reach it separately. It tries Enter, focus entry, reverse and forward traversal, Escape, focus restoration, pointer reopen, resize and optional pointer close. Verify resize during text entry, scroll access, narrow-first open, confirmation of dirty changes, nested pickers, reduced motion and an adjacent consumer separately. For nonmodal popovers check appropriate outside access instead of requiring a focus trap.

For a consequential review, try changing the underlying choice while the dialog is open. Verify scope, cancellation and the final effect with [record scope](record-scope.md). After resize check the focused element and the next Tab even when the popup closes intentionally.
