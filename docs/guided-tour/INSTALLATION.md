# Install Guided Tour

The installable package is [`skills/guided-tour`](../../skills/guided-tour). Its `SKILL.md` and references use the [Agent Skills format](https://agentskills.io/specification). Use your host’s documented skill directory and invocation method. The optional `agents/openai.yaml` file provides Codex display metadata.

The package ID is `guided-tour`. In Codex, invoke it with `$guided-tour`.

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

For a project-only Codex install, set `AGENT_SKILLS_DIR` to that project’s `.agents/skills` directory before running the command. You can also copy the entire folder using your file manager. The installed folder should contain `SKILL.md`, `references/`, `agents/`, and `LICENSE`.

## Use or update

Open your project in the agent and name **Guided Tour** in the request. In Codex, you can invoke `$guided-tour`. If the skill does not appear, check that `SKILL.md` sits directly inside the installed `guided-tour` folder, then follow your host’s discovery guidance.

For an update, compare the incoming folder with your installed copy and preserve any local edits you want to keep. For a repeatable install, use a reviewed release or commit.
