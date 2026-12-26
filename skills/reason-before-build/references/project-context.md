# Repository project context

Keep only facts that would change a future decision.

## Find a home

1. Use the maintained product, architecture, or policy document that already covers the fact. Do not start a competing summary.
2. If none exists and the fact would otherwise be lost, create one small file where the project keeps its docs, or `docs/PROJECT-CONTEXT.md`. Start from the [template](../assets/project-context.template.md) and drop the sections that do not apply.
3. Add a one-line pointer in the project's agent guidance when that helps people find it. If the user wants every agent to use this skill here, offer the [snippet](../assets/AGENTS.md.snippet). Preserve what is there.

## What to record

Record a change to:

- the product's purpose, a role, a responsibility, or an access boundary;
- a shared measure, its source of truth, or how it adds up across levels;
- a stable workflow or architecture boundary;
- a decision or limit that later work must respect.

Leave out routine code changes, sample values, unconfirmed proposals, task logs, and anything a better source already holds. Write the smallest useful note, keep confirmed facts apart from open questions, link to the source, and remove what is no longer true.

## Trust, but check

A context note helps you find things. It is not proof. Check the facts you rely on against the current code, schema, and maintained documents. The code shows what happens now. The confirmed product rule shows what should happen. When they disagree, report it. Do not pick one silently.

## Limits

- Write only inside this repository, and only when the task allows edits. In a review or a plan, report the correction instead.
- Keep out secrets, personal records, and sensitive internal details.
- Updating a note does not permit a commit or push. Leave agent-wide settings alone.
- If nothing durable changed, leave the file alone.
