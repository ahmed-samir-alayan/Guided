# Install Guided Tour

The installable package is [`skills/guided-tour`](../../skills/guided-tour). Its `SKILL.md` and references use the [Agent Skills format](https://agentskills.io/specification). Use your host’s documented skill directory and invocation method. The optional `agents/openai.yaml` file provides Codex display metadata.

The package ID is `guided-tour`. In Claude Code, type `/guided-tour`. In Codex, use `$guided-tour`.

## Moving from `guided-ui`

Guided Tour was first published with the ID `guided-ui`. If you installed that version, remove its folder. Two copies answer the same requests, and the agent may pick the old one.

1. Look for a `guided-ui` folder in each place you install skills, such as `~/.claude/skills/`, `~/.agents/skills/`, and the same folders inside your projects.
2. Copy out any edits you made to it.
3. Delete the `guided-ui` folder.
4. Install `guided-tour` with the steps below, and start a new session.

## Claude Code

Copy the folder to one of these places:

| Scope | Destination |
| --- | --- |
| All your projects | `~/.claude/skills/guided-tour/` |
| One project | `<project root>/.claude/skills/guided-tour/` |

The copy command under [Manual copy](#manual-copy) works for both. Set the parent folder first, for example `export AGENT_SKILLS_DIR="$HOME/.claude/skills"`. Then type `/guided-tour`, or describe the tour you want and let Claude Code select the skill. See the [Claude Code skills guide](https://code.claude.com/docs/en/skills).

## Codex installer

Ask Codex to install the folder from GitHub:

```text
$skill-installer install the skill from https://github.com/ahmed-samir-alayan/Guided/tree/main/skills/guided-tour
```

See [Build skills](https://learn.chatgpt.com/docs/build-skills) for installation paths and discovery.

## Manual copy

Extract the [skills ZIP](https://github.com/ahmed-samir-alayan/Guided/releases/latest/download/guided-skills.zip) or clone the repository. From the directory containing `skills/`, run:

```sh
(
  set -eu
  install_parent="${AGENT_SKILLS_DIR:-$HOME/.agents/skills}"
  install_target="$install_parent/guided-tour"
  if [ -e "$install_target" ] || [ -L "$install_target" ]; then
    printf '%s\n' 'Guided Tour already exists at the destination. Compare the copies before updating.' >&2
    exit 1
  fi
  mkdir -p "$install_parent"
  mkdir "$install_target"
  cp -R ./skills/guided-tour/. "$install_target/"
)
```

For a project-only Codex install, set `AGENT_SKILLS_DIR` to that project’s `.agents/skills` directory before running the command. You can also copy the entire folder using your file manager. The installed folder should contain `SKILL.md`, `references/`, `assets/`, `scripts/`, `agents/`, and `LICENSE`. The `evals/` folder holds test cases for maintainers, so you can leave it out.

## Optional tools

The skill works without these. They let the agent check more.

| Tool | Used for |
| --- | --- |
| Python 3.9 or later | All scripts |
| [Playwright for Python](https://playwright.dev/python/docs/intro) with Chrome or Chromium | Reading the page, and walking the guide with real clicks and typing |

Without Playwright, the agent can load `scripts/survey.js` and `scripts/tour-audit.js` through any browser tool. The native templates need Xcode or Flutter to build. `terser` or `esbuild` is used only if you rebuild the one-file engine smaller.

## Use or update

Open your project in the agent and name **Guided Tour** in the request. In Codex, you can invoke `$guided-tour`. If the skill does not appear, check that `SKILL.md` sits directly inside the installed `guided-tour` folder, then follow your host’s discovery guidance.

For an update, compare the incoming folder with your installed copy and preserve any local edits you want to keep. Replace the whole folder rather than copying over it: version 3.0.0 has other file names, and the old ones would stay behind. Tours already in your apps keep working, because the engine is copied into each app. For a repeatable install, use a reviewed release or commit.
