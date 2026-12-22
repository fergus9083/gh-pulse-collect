## What changed

Link an issue if there is one, and describe the problem you're fixing.

## How I checked it

```sh
python3 -m compileall -q src tests scripts
python3 scripts/lint.py
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m gh_pulse demo --summary
```

Anything worth noting about compatibility or fixtures:
