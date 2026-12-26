# Fit the surface

Load this when a stop is inside a dialog, menu, tab, or scroll area, when a task crosses pages, or for a browser extension. Single controls are in [elements.md](elements.md).

| Surface | Rules |
| --- | --- |
| **Tabs and panes** | Look for the target in the open pane only. If a stop needs another tab, let the person open it as practice, or open it in `prepare`. Tell them why the view changes. |
| **Menus** | First stop: open the menu, finished by the menu opening. Keep the card off the open menu (`aria-controls` is followed, or use `avoid`). Some menus close when focus leaves them. Then explain items from the closed button. |
| **Dialogs** | The card must be inside the dialog. Target the dialog itself, not its inner form, so the ring follows the visible edge. The dialog keeps its own title, focus trap, and Escape. After it closes, the next stop is back on the page. |
| **Scroll areas, sticky bars** | Scroll only the needed container, once, and only when the target is cut off. Check the target's top edge against the sticky bar. |
| **Several pages** | A full page load ends the tour. Before it, save `{ tour, step }`. On the next page offer "Continue the guide", and call `start({ at: step })` when it is pressed. Inside a single-page app the tour goes on by itself: finish the step with `doneWhen: () => location.pathname === '/new'`. |
| **Sign-in, checkout, or another site in the middle** | End the tour before it. Start a second one after. |

## Browser extension

Read the manifest to see which surface the user means. Popup, options page, side panel, and injected page UI are different surfaces.

- **Toolbar popup.** The browser destroys it when focus leaves. Closing and opening again are two lives.
  - Save the place at each step with the extension's storage. An unload handler may never run.
  - On reopen, check the saved step before offering to resume. Never auto-start.
  - Popups are small. Prefer one to three stops and short text. Do not let the card make the popup grow or scroll sideways.
  - Ship the engine as local module files inside the extension.
  - A popup page opened in a normal tab proves layout only. Focus-loss closing needs the real toolbar button.
- **Options page and side panel.** Run the tour there at its live width. To cross from popup to options, pass only `{ tour, step }`.
- **Injected into a page.** Keep existing permissions. Scope the CSS. If access is refused or the page changes, close the tour and leave the page usable.
