# Datasets maintained in this repository

| File | Contents | Built into |
|------|----------|-----------|
| `systemic-change-patterns.json` | 165 nonviolent change tactics, with complexity, scale and time scores | `data/entities/patterns.json` (`type: tactic`) |
| `systemic-change-stories.json` | 47 historical nonviolent campaigns and the tactics they used | `data/entities/stories.json`, `data/relationships/uses.json` |
| `open_source_tools.json` | 48 open-source tools for knowledge, privacy and collaboration | `data/entities/tools.json` |

These datasets do not exist in the Changemappers application, so they are edited here. After editing, run `python scripts/build_entities.py`.

Known issue: in `systemic-change-stories.json`, 7 of the 146 tactic references cite a number whose tactic has a different name. The build skips those links rather than guess.
