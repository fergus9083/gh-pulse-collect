---
name: Bug report
about: Report a reproducible parsing, ranking, state or CLI problem
title: "[Bug] "
labels: bug
assignees: ""
---

### Problem

What happened, and what did you expect instead?

### Environment

- Python version:
- OS:
- Command used (redact any local paths):
- Mode: `demo` / `collect --offline` / `collect --source http`

### Minimal reproduction

Prefer a synthetic trending HTML fragment or fixture snippet. **Do not attach real private data, tokens, host paths or internal IPs.**

### Redacted output

Paste only the error JSON / summary; redact anything environment-specific.

### Checklist

- [ ] Verified with `PYTHONPATH=src python3 -m gh_pulse demo --summary`
- [ ] No secrets, real personal data or internal paths included
