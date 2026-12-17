# Contributing

## Development setup

```bash
python3 -m pip install -e ".[dev]"
git config --local core.hooksPath .githooks
```

Follow [AGENTS.md](AGENTS.md). Stage the change, select affected test nodes and run `git hook run pre-commit`. Include `[skip ci]` in the commit body.

## Change rules for this repo

1. If you change workflow behavior, update tests in `tests/`.
2. If you change governance semantics, update these together:
   - `README.md`
   - `AGENTS.md`
   - `.github/copilot-instructions.md`
   - `.github/agent-control.yaml`
3. Do not weaken phase gates or audit logging just to make a flow easier.
4. When touching vendor delegation, document local fallback behavior.
5. Keep new files and docs aligned with the repository's DDD vocabulary.

## Pull request checklist

- explain the user-visible behavior change
- list impacted phases or artifacts
- mention added or updated tests
- call out vendor/environment prerequisites if applicable
