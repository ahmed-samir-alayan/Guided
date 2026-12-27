# Install Guided Decisions

Follow the [shared installation guide](../INSTALLATION.md) with the [`guided-decisions` folder](../../skills/guided-decisions). Name **Guided Decisions** in a request to use it.

The optional scripts need Python 3.9 or later and use only its standard library. To see a worked comparison, run this from the installed skill folder:

```sh
python3 scripts/compare.py --example | python3 scripts/compare.py -
```

The output shows a recommendation and one open question. The exit code is 1 because the example decision is still open.

When updating, replace the entire folder after saving your own edits. Project decision records are stored separately in `.reasoned-call/`.
