# Security Policy

## Supported versions

pdf-to-cbz-api is actively developed. Security fixes land on `main` and ship with the next release where releases exist.

| Version | Supported |
| --- | --- |
| Latest release | ✅ |
| `main` | ✅ |
| Older releases | ❌ |

## Reporting a vulnerability

Please do not open a public issue for security problems. Report privately through GitHub's **Report a vulnerability** form:

<https://github.com/justinmstuart/pdf-to-cbz-api/security/advisories/new>

Include how you found the issue and, if you can, the exact steps or configuration that triggers it. Expect a response within a few days.

## Scope notes

- The API accepts uploaded PDFs over HTTP. `Authorization: Bearer <API_SECRET>` is required on every conversion request, and startup fails closed when `API_SECRET` is empty.
- Uploaded files are written under `temp/` while a conversion runs and the temporary directory is removed on the success path.
- Keep `API_SECRET` and any deployment secrets in the environment or `.env` (never committed). Restrict `CORS_ALLOWED_ORIGINS` in production when serving a browser frontend.
