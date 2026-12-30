# PDF -> CBZ API

[![Tests](https://github.com/justinmstuart/pdf-to-cbz-api/actions/workflows/tests.yml/badge.svg)](https://github.com/justinmstuart/pdf-to-cbz-api/actions/workflows/tests.yml) ![License](https://img.shields.io/github/license/justinmstuart/pdf-to-cbz-api)

A Flask API that converts PDF files to CBZ format.

Frontend app: [pdf-to-cbz-app](https://github.com/justinmstuart/pdf-to-cbz-app).

## Demo

With the Docker/gunicorn deployment running:

```bash
curl -sS -D - -o demo-comic.cbz -X POST http://localhost:8000/pdf-to-cbz/ \
  -H "Authorization: Bearer $API_SECRET" \
  -F "file=@demo-comic.pdf;type=application/pdf"
tar -tf demo-comic.cbz
```

![Terminal demo: curl uploads demo-comic.pdf with a bearer token and receives 200 OK with an attachment named demo-comic.cbz, tar lists three page PNGs, and uploading a .txt returns 400 Invalid file type, only PDF allowed](docs/demo.png)

## Table of Contents

- [Demo](#demo)
- [API Reference](#api-reference)
  - [Endpoint](#endpoint)
  - [Authentication](#authentication)
  - [Request](#request)
  - [Success response](#success-response)
  - [Error responses](#error-responses)
  - [Size limits](#size-limits)
  - [Examples](#examples)
- [Environment Variables](#environment-variables)
- [Architecture and Flow](#architecture-and-flow)
- [Setup](#setup)
- [Running Locally](#running-locally)
- [Running in Production](#running-in-production)
- [Running with Docker](#running-with-docker)
- [Linting](#linting)
- [Testing](#testing)
- [License](#license)

## API Reference

### Endpoint

`POST /pdf-to-cbz/`

Accepts a PDF upload as `multipart/form-data` and returns the converted CBZ archive as a binary download.

### Authentication

Every request must include the shared secret in the `Authorization` header:

```http
Authorization: Bearer <API_SECRET>
```

`API_SECRET` is required at startup: if it is unset or whitespace-only, the app fails fast at import instead of starting with authentication disabled. Requests with a missing header or an invalid bearer token return `401 Unauthorized`.

### Request

| Part | Required | Description |
| --- | --- | --- |
| `file` | Yes | The PDF file. The filename must end in `.pdf` (case-insensitive) and the part `Content-Type` must be `application/pdf`. |

The request body must use `Content-Type: multipart/form-data`. The API checks **both** the filename extension (against the original uploaded filename, so non-ASCII basenames such as `漫画.pdf` are accepted) and the uploaded part's MIME type, so a PDF renamed to `.txt` or a `.pdf` file sent with a non-PDF part type is rejected.

### Success response

| Field | Value |
| --- | --- |
| Status | `200 OK` |
| `Content-Type` | `application/vnd.comicbook+zip` |
| `Content-Disposition` | `attachment; filename="<sanitized-name>.cbz"` |
| Body | Binary CBZ archive |

The download filename is derived from the sanitized upload filename (`werkzeug.utils.secure_filename`) with its extension replaced by `.cbz`. For example, uploading `My Comic.pdf` produces a response filename of `My_Comic.cbz`. Characters removed by `secure_filename` do not appear in the server-provided filename. If the sanitized name has no usable basename or `.pdf` extension (for example, a basename made up only of non-ASCII characters), the stored and download names fall back to `upload.pdf` and `upload.cbz`.

### Error responses

Validation and conversion errors return JSON with an `error` field. Authentication, size-limit, and routing errors use Flask's default HTML error responses because no custom handlers are registered for them.

| Status | Body | When |
| --- | --- | --- |
| `400 Bad Request` | `{"error": "Invalid request, no file"}` | The `file` part is missing, or the uploaded filename is empty. |
| `400 Bad Request` | `{"error": "Invalid file type, only PDF allowed"}` | The filename does not end in `.pdf`, or the uploaded part is not `application/pdf`. |
| `401 Unauthorized` | Default Flask HTML response | The `Authorization` header is missing or the bearer token does not match `API_SECRET` (the app refuses to start when `API_SECRET` is empty or whitespace-only). |
| `405 Method Not Allowed` | Default Flask HTML response | A method other than `POST` is used on `/pdf-to-cbz/`. |
| `413 Request Entity Too Large` | Default Flask HTML response | The request exceeds `MAX_CONTENT_LENGTH` (or a request part exceeds the configured form limit). |
| `500 Internal Server Error` | `{"error": "Failed to convert PDF to CBZ"}` | The PDF conversion raised an exception. The exception and stack trace are logged server-side and not returned to the client. |
| `500 Internal Server Error` | `{"error": "Failed to convert PDF to CBZ"}` | Conversion completed without raising, but the expected `.cbz` file was not found. |

### Size limits

`MAX_CONTENT_LENGTH` and `MAX_FORM_MEMORY_SIZE` default to `1048576000` bytes (about 1 GB) each and are configurable through environment variables. `MAX_CONTENT_LENGTH` caps the total request body size; `MAX_FORM_MEMORY_SIZE` caps non-file multipart fields. Uploads are processed synchronously, so large PDFs are also bounded by gunicorn's `GUNICORN_TIMEOUT` (120 seconds by default).

### Examples

Successful conversion:

```bash
curl http://localhost:8000/pdf-to-cbz/ \
  -H "Authorization: Bearer ${API_SECRET}" \
  -F "file=@/path/to/file.pdf;type=application/pdf" \
  --output file.cbz
```

Inspecting a validation error:

```bash
curl -i http://localhost:8000/pdf-to-cbz/ \
  -H "Authorization: Bearer ${API_SECRET}" \
  -F "file=@/path/to/file.txt;type=text/plain"
```

```http
HTTP/1.1 400 BAD REQUEST
Content-Type: application/json

{"error":"Invalid file type, only PDF allowed"}
```

## Environment Variables

Create a `.env` file in the project root (loaded with `python-dotenv`), or set variables in the process/Docker environment.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `API_SECRET` | Yes | *(none)* | Shared bearer secret for API requests. Must be non-empty and not whitespace-only; startup fails fast otherwise. |
| `CORS_ALLOWED_ORIGINS` | No | *(empty)* | Comma-separated list of allowed browser origins (for example `http://localhost:3000,https://example.com`). When empty, all origins are allowed. |
| `MAX_CONTENT_LENGTH` | No | `1048576000` | Maximum request body size in bytes. |
| `MAX_FORM_MEMORY_SIZE` | No | `1048576000` | Maximum size in bytes for non-file multipart form fields. |
| `GUNICORN_WORKERS` | No | `2` | Number of gunicorn worker processes. |
| `GUNICORN_THREADS` | No | `4` | Number of worker threads (used with the default `gthread` worker class). |
| `GUNICORN_TIMEOUT` | No | `120` | Gunicorn request timeout in seconds. |
| `GUNICORN_WORKER_CLASS` | No | `gthread` | Gunicorn worker class. |

## Architecture and Flow

The repository is a small Flask service split into blueprints, middleware, and utilities:

```
src/
├── app.py                 # Flask app, CORS setup, config, and fail-fast validation
├── blueprints/
│   └── pdf_to_cbz_bp.py   # POST /pdf-to-cbz/ request handling and response
├── middleware/auth.py     # Bearer-token authentication
├── utils/                 # Error response and temp-file helpers
└── constants/             # Routes, env config, MIME types, errors, status codes
```

A conversion request flows through these steps:

1. `src/app.py` loads configuration from the environment and refuses to import if `API_SECRET` is unset or whitespace-only. It configures CORS from `CORS_ALLOWED_ORIGINS` and applies the upload-size limits.
2. The request reaches the `pdf_to_cbz` blueprint at `/pdf-to-cbz/`, where `require_api_key` validates the `Authorization: Bearer ...` header with a constant-time comparison.
3. The blueprint checks for the `file` part, validates the `.pdf` extension and `application/pdf` part type, and saves the upload under a unique `temp/pdf-to-cbz-<random>/` directory created with `tempfile.mkdtemp`.
4. The route calls `process_pdf_files(temp_dir)` from the vendored [`python-utils`](https://github.com/justinmstuart/python-utils) git submodule (`scripts/pdf_to_cbz.py`). That module renders the PDF pages to PNG images with `pdf2image`/Poppler, zips the images into a `.cbz`, and optimizes the archive with the submodule's CBZ processor.
5. The route locates the generated `<name>.cbz` and streams it back with `application/vnd.comicbook+zip` and an attachment disposition.
6. The temporary directory is deleted immediately on conversion failures and missing-CBZ errors. On success it is deleted in a response close callback after streaming completes.

The Docker image installs Poppler, copies the `python-utils/scripts/` code and the pinned runtime requirements from `requirements.txt` and `python-utils/requirements.txt` (development and test tools in `requirements.dev.txt` and `python-utils/requirements.dev.txt` are excluded), and runs gunicorn against `app:app`.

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

For API tests and linting, also install the API development dependencies:

```bash
pip install -r requirements.dev.txt
```

The vendored `python-utils` submodule has its own development requirements (`python-utils/requirements.dev.txt`); install those only if you plan to run or lint the submodule directly. The API test suite stubs the submodule.

## Running Locally

Set a secret first — the app refuses to start without one (a `.env` file in the project root also works):

```bash
export API_SECRET=your_secret_here
```

```bash
cd src
flask --app app run --debug
```

The API will be available at `http://localhost:5000`. The Docker/gunicorn setup below uses port `8000`.

## Running in Production

```bash
gunicorn --config gunicorn.conf.py app:app
```

The app will be available at `http://localhost:8000`. Gunicorn binds to `0.0.0.0:8000`, changes into `src`, logs access/errors to stdout/stderr, and reads the `GUNICORN_*` variables documented above. `API_SECRET` is required; set it (and a restricted `CORS_ALLOWED_ORIGINS` for a browser frontend) before starting.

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
