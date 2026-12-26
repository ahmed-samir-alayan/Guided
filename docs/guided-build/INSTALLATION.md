# Install Guided Build

The skill is one folder: [`skills/reason-before-build`](../../skills/reason-before-build). It follows the [Agent Skills format](https://agentskills.io/specification). Its ID is `reason-before-build`, and its display name is Guided Build.

## Claude Code

| For | Copy the folder to |
| --- | --- |
| All your projects | `~/.claude/skills/reason-before-build/` |
| One project | `<project>/.claude/skills/reason-before-build/` |

Then type `/reason-before-build`, with a mode word if you like, or describe the change. See the [Claude Code skills guide](https://code.claude.com/docs/en/skills).

## Codex, Copilot CLI, Cursor, and other hosts

Many hosts read `~/.agents/skills/` for you and `<project>/.agents/skills/` for one project. The [general guide](../INSTALLATION.md) lists the documented places and a copy command that never replaces an existing folder.

## What it needs

| Part | Needed for |
| --- | --- |
| Nothing | The instructions and all reference tables |
| Python 3.9 or later | The eight scripts. No package is installed |
| Chrome, Edge, or Chromium | `walk.py`. If the browser is in an unusual place, set `CHROME_PATH` to the program |

Check that it runs:

```sh
python3 ~/.claude/skills/reason-before-build/scripts/cases.py
```

You should see 24 kinds of change. Without Python or a browser, the agent does the same checks by hand and says what it could not run.

## Update

1. Compare your copy with the new folder, and keep your own edits aside.
2. Replace the whole folder. Do not merge file by file: the scripts and the reference tables belong together.
3. Start a new session.

Coming from 1.1.0: the ID is the same, so nothing else changes. Keep only one copy, because two copies answer the same requests.

The `evals` folder is for maintainers. You can delete it from an installed copy.

## Remove

Delete the `reason-before-build` folder, and the lines you added to a project's `AGENTS.md`, if any. The scripts leave nothing else on your computer: `work.py`, `finish.py`, and `walk.py --out` write to a temporary folder or to one that was named.
