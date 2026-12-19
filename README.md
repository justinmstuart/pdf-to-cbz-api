# PDF -> CBZ API

[![Tests](https://github.com/justinmstuart/pdf-to-cbz-api/actions/workflows/tests.yml/badge.svg)](https://github.com/justinmstuart/pdf-to-cbz-api/actions/workflows/tests.yml) ![License](https://img.shields.io/github/license/justinmstuart/pdf-to-cbz-api)

A Flask API that converts PDF files to CBZ format.

Frontend app: [pdf-to-cbz-app](https://github.com/justinmstuart/pdf-to-cbz-app).

## Setup

Clone the repository with submodules:

```bash
git clone --recurse-submodules https://github.com/justinmstuart/pdf-to-cbz-api.git
```

Or, if you've already cloned the repository:

```bash
git submodule update --init --recursive
```

To pull the latest changes from the submodule:

```bash
git submodule update --remote python-utils
```

Then install system dependencies:

**macOS:**

```bash
brew install poppler
```

**Ubuntu/Debian:**

```bash
sudo apt-get install poppler-utils
```

**Fedora/RHEL:**

```bash
sudo dnf install poppler-utils
```

Then install Python dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r python-utils/requirements.txt
```

## Running locally

Set a secret first — the app refuses to start without one (a `.env` file in the project root also works):

```bash
export API_SECRET=your_secret_here
```

```bash
cd src
flask --app app run --debug
```

The API will be available at `http://localhost:5000`. The Docker/gunicorn setup below uses port `8000`.

## Running in production

```bash
gunicorn --config gunicorn.conf.py app:app
```

The app will be available at `http://localhost:8000`.

## Running with Docker

Ensure the submodule is initialised first:

```bash
git submodule update --init --recursive
```

Build the image:

```bash
docker build -t pdf-to-cbz-api .
```

Run the container. `API_SECRET` is required — the server refuses to start without it (gunicorn fails at boot, and every request is rejected if the secret is ever empty). All other variables are optional and fall back to defaults:

```bash
docker run -p 8000:8000 \
  -e API_SECRET=<your_secret> \
  -e GUNICORN_WORKERS=2 \
  -e GUNICORN_THREADS=4 \
  -e GUNICORN_TIMEOUT=120 \
  -e GUNICORN_WORKER_CLASS=gthread \
  -e MAX_CONTENT_LENGTH=1048576000 \
  -e MAX_FORM_MEMORY_SIZE=1048576000 \
  -e CORS_ALLOWED_ORIGINS=http://localhost:3000 \
  pdf-to-cbz-api
```

Or with Docker Compose. Create a `.env` file in the project root:

```env
# Required
API_SECRET=your_secret_here

# Optional — these values are the defaults
GUNICORN_WORKERS=2
GUNICORN_THREADS=4
GUNICORN_TIMEOUT=120
GUNICORN_WORKER_CLASS=gthread
MAX_CONTENT_LENGTH=1048576000
MAX_FORM_MEMORY_SIZE=1048576000

# Optional — comma-separated list of allowed browser origins.
# Leave empty to allow all origins (development default).
# Example for the frontend app: CORS_ALLOWED_ORIGINS=http://localhost:3000
CORS_ALLOWED_ORIGINS=
```

Then start the service:

```bash
docker compose up
```

To run in the background:

```bash
docker compose up -d
```

The API will be available at `http://localhost:8000`.

## Usage

Send a PDF file to the API and save the response as a CBZ file:

```bash
curl http://localhost:8000/pdf-to-cbz/ \
  -H "Authorization: Bearer ${API_SECRET}" \
  -F "file=@/path/to/file.pdf;type=application/pdf" \
  --output file.cbz
```

## Linting

To check code style and quality, use [pylint](https://pylint.org/). The configuration is in `.pylintrc`.

Install dependencies (if not already done):

```bash
pip install -r requirements.dev.txt
```

Run pylint on the codebase:

```bash
pylint src
```

You can adjust linting rules in the `.pylintrc` file.

## Testing

Install the development dependencies (if not already done):

```bash
pip install -r requirements.dev.txt
```

Run the test suite:

```bash
pytest
```

Run with coverage (as in CI):

```bash
pytest --cov=src --cov-report=term-missing
```

## License

This project is licensed under the [MIT License](LICENSE).
