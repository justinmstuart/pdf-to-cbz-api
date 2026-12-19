## Summary

<!-- What changed and why. Reference the issue with "Closes #N" when one exists. -->

## Testing

<!-- How you verified the change. CI runs:

pylint src
pytest --cov=src --cov-report=term-missing

-->

## Checklist

- [ ] Tests were added or updated for behavioral changes.
- [ ] `pylint src` and `pytest --cov=src --cov-report=term-missing` pass.
- [ ] README endpoint/error/env-var docs were updated if the API contract changed.
- [ ] No real secrets, `.env` files, or test uploads are committed.
- [ ] The `python-utils` submodule pin is intentional if it changed.
