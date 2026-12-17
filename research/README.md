# Reproduce the planning exercises

Run from the repository root with Python and NumPy. The programs print results and never use footage, a service or a trained model.

- `python research/geometry.py` varies baseline and distance at fixed angular noise, then simulates sightlines past a van and a simplified scale fit. It uses exact camera positions and no field data. The random seed is fixed.
- `python research/economics.py` varies the fraction of records needing another visit. All times, labour rates, depreciation and costs are hypothetical inputs. Replace them before any business decision.

## Independent evaluation tables

Copy the header-only files to an ignored working directory. Use anonymous IDs. Reserve observations from different routes, operators and seasons for evaluation. Reference collection may use independent measurements that are never provided to the production solver.

| Template | Grain | Keep separate |
|---|---|---|
| [routes.csv](routes.csv) | One method and pass per route | Capture, review, recapture, export, machine time, rejected sections and resource use |
| [reference.csv](reference.csv) | One eligible or excluded reference object | Independent location, visibility, stem count, diameter protocol and uncertainty. Hide until scoring |
| [audit.csv](audit.csv) | One match, miss, extra, duplicate or unresolved association | Preserve empty candidate IDs for misses and empty reference IDs for extras. Score before and after review |

Summarize per block first. Count each accepted asset once. Compare tablet capture, a single walk, a walk with guided returns and an equal-distance unguided return. Report precision and both visible and all-tree recall. Include failures in route coverage and time totals. A cheap method can still lose money if office review or repeated visits dominate. See [evaluation targets](../docs/ROADMAP.md).
