# AGENTS.md

## Project overview

PDF to CBZ API is a Flask service that accepts a multipart PDF upload at `POST /pdf-to-cbz/`, converts it to a CBZ archive through the vendored `python-utils` submodule, and streams the result back to the caller. Requests require a bearer token matching the required `API_SECRET`; the app fails closed at startup when the secret is missing or whitespace-only. Gunicorn serves the app in Docker and local deployments.

## Repository map

- `src/app.py`: Flask app creation, CORS, upload limits, and fail-fast configuration validation.
- `src/blueprints/pdf_to_cbz_bp.py`: request handling, upload validation, conversion call, response, and temp cleanup.
- `src/middleware/auth.py`: bearer-token authentication with constant-time comparison.
- `src/utils/`: error response and temp-file helpers.
- `src/constants/`: route, environment, error, MIME, status-code, and file-extension constants.
- `gunicorn.conf.py`: gunicorn bind, worker, timeout, and logging settings.
- `Dockerfile`, `docker-compose.yml`: container build and local deployment configuration.
- `python-utils/`: git submodule containing the PDF/CBZ conversion scripts.
- `tests/`: pytest suite, including app, auth, blueprint, env, errors, and file-helper tests.
- `requirements.txt`, `requirements.dev.txt`: runtime and dev/test dependencies.
- `.github/workflows/tests.yml`: required CI install, lint, and test sequence.
- `README.md`: API contract, configuration, error reference, and setup instructions.

## Setup and development commands

Clone with submodules and install dependencies from the repository root:

```bash
git submodule update --init --recursive
pip install -r requirements.txt
pip install -r python-utils/requirements.txt
pip install -r requirements.dev.txt
```

Local conversion also requires Poppler (`pdftoppm`, `pdftocairo`, `pdfinfo`): install `poppler` on macOS or `poppler-utils` on Ubuntu/Debian and Fedora/RHEL.

Run the same lint and test commands as CI:

```bash
pylint src
pytest --cov=src --cov-report=term-missing
```

Run locally with gunicorn (set a non-empty `API_SECRET` first):

```bash
export API_SECRET=your_secret_here
gunicorn --config gunicorn.conf.py app:app
```

Build and run the container:

```bash
docker build -t pdf-to-cbz-api .
docker compose up
```

## Coding conventions and safeguards

- Follow `.editorconfig`, `.pylintrc`, and `pyrightconfig.json`; keep functions focused and line length within the configured limit.
- Preserve fail-closed authentication: never allow startup or requests with an empty/whitespace-only `API_SECRET`, and keep the constant-time comparison.
- Keep the `python-utils` submodule wiring in `src/app.py` intact. Do not edit generated copies or bypass the submodule import path.
- Validate uploads before saving or converting; keep upload-size and form-memory limits configured.
- When changing request handling, ensure temporary upload/conversion directories are cleaned up on every path, including conversion errors and missing-CBZ responses. The current code deletes only on success; do not add new leak paths, and cover cleanup in tests.
- When changing error handling, log full details server-side and return stable, safe error responses. Current conversion failures return `str(e)` (documented in README/tests); do not expand raw exception exposure, and update docs/tests intentionally if sanitizing.
- Keep the production Docker image free of secrets and unnecessary dev/test dependencies.
- Update `README.md` when the API contract, error responses, configuration, or setup flow changes.

## Testing guidance

- Tests use pytest under `tests/`; `tests/conftest.py` stubs the `python-utils` submodule so unit tests do not require Poppler or heavy PDF dependencies.
- Add or update tests for every behavior change, including authentication failures, upload validation, conversion errors, missing-CBZ handling, and temp cleanup.
- Tests must not depend on live external services or real user files.
- Run the full pylint and pytest commands above before finishing.

## Adversarial review workflow

Self-review is not sufficient. Before finishing any change:

1. Run the relevant linter and test suite.
2. Spawn one or more fresh adversarial reviewer subagent(s) with the diff, changed files, and issue context. Ask them to try to break the change: authentication or fail-closed regressions, upload/validation bypasses, temp-file leaks, secret or internal-detail exposure, edge cases, regressions, API/documentation mismatches, and missing tests.
3. Address every finding, or explicitly document why a finding is not applicable or is out of scope.
4. Rerun the lint and test commands after making fixes.
5. Do not report the change as complete until the adversarial review is finished and its findings are resolved or documented.

## Contribution checklist

Before submitting a change:

1. Review the diff for unrelated edits, generated files, and local configuration.
2. Confirm documentation and tests reflect any changed behavior.
3. Run `pylint src` and `pytest --cov=src --cov-report=term-missing`.
4. Complete the adversarial review workflow above.
5. Use concise conventional commit messages, such as `docs: add agent instructions` or `fix: clean up temp directories on failure`.
6. Reference the relevant GitHub issue in the pull request. External pull requests require approval from `@justinmstuart` under `.github/workflows/require-owner-review.yml`.
