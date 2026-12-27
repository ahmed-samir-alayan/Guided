# Maintaining Guided

Each folder under `skills/` is a complete installable package. Keep its ID and the name in `SKILL.md` stable. Put optional tools and template files next to the instructions that use them. Keep the package in the shared [Agent Skills format](https://agentskills.io/specification).

Put the skill's public page, banner, and setup guide in `docs/`. Keep the main README focused on the collection. Place interactive demos and examples on the individual skill's page.

For new contributions, apply the [Guided family standards](../GUIDED.md), preserve author and license information, and update the relevant changelog. Tag the reviewed commit and attach the three installable folders at the root of `guided-skills.zip`. Build it from the tag with `git archive --format=zip --output=guided-skills.zip v2.0.0:skills`, using the tag for the release you are preparing.
