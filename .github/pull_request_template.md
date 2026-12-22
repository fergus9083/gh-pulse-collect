## What problem does this solve

Link the issue if any, and state the real problem (not a hypothetical use case).

## What changed

- Code:
- Tests / fixtures:
- Docs:

## Verification (paste commands and results)

```sh
python3 -m compileall -q src tests scripts
python3 scripts/lint.py
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m gh_pulse demo --summary
```

- [ ] All four commands pass locally
- [ ] Tests use synthetic fixtures only, no live network dependency

## Privacy and license checklist

- [ ] No secrets, real values, internal IPs, private repos or host absolute paths
- [ ] Fixtures contain only synthetic `example-org/*` / `example-lab/*` names
- [ ] No new runtime dependency; any optional dependency is OSI-approved and noted in README
- [ ] No binary files added
- [ ] Ranking / dedup contract unchanged, or explicitly documented in CHANGELOG.md
