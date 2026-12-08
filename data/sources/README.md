# Datasets maintained in this repository

| File | Contents | Built into |
|------|----------|-----------|
| `systemic-change-patterns.json` | 171 nonviolent change tactics, with complexity, scale and time scores | `data/entities/patterns.json` (`type: tactic`) |
| `systemic-change-stories.json` | 47 historical nonviolent campaigns and the tactics they used | `data/entities/stories.json`, `data/relationships/uses.json` |
| `open_source_tools.json` | 48 open-source tools for knowledge, privacy and collaboration | `data/entities/tools.json` |

These datasets do not exist in the Changemappers application, so they are edited here. After editing, run `python scripts/build_entities.py`.

Every tactic reference in `systemic-change-stories.json` must match a tactic by number and name, or by name alone; the build stops otherwise. Tactics #166–#171 were added in 2.0.0 for references whose tactic was missing; they have no complexity, scale or time scores yet.
