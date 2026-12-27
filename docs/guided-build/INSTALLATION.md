# Install Guided Build

Follow the [shared installation guide](../INSTALLATION.md) with the [`reason-before-build` folder](../../skills/reason-before-build). The folder ID stays the same for existing installations. Name **Guided Build** when you ask for help with a software change.

The skill instructions and reference tables can be read on their own. The optional scripts need Python 3.9 or later. The browser walk also needs a compatible Chromium browser. Set `CHROME_PATH` if its executable is in a custom location.

To list the supported changes, run this from the installed skill folder:

```sh
python3 scripts/cases.py
```

When updating, replace the entire folder after saving your own edits. Project instructions you added separately stay in your project.
