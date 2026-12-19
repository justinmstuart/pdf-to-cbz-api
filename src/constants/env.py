import os
from dotenv import load_dotenv

load_dotenv()

class Env:
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', '1048576000'))
    MAX_FORM_MEMORY_SIZE = int(os.getenv('MAX_FORM_MEMORY_SIZE', '1048576000'))
    GUNICORN_WORKERS = int(os.getenv('GUNICORN_WORKERS', '2'))
    GUNICORN_THREADS = int(os.getenv('GUNICORN_THREADS', '4'))
    GUNICORN_TIMEOUT = int(os.getenv('GUNICORN_TIMEOUT', '120'))
    GUNICORN_WORKER_CLASS = os.getenv('GUNICORN_WORKER_CLASS', 'gthread')
    API_SECRET = os.getenv('API_SECRET', '')
    CORS_ALLOWED_ORIGINS = os.getenv('CORS_ALLOWED_ORIGINS', '')


def validate():
    """Fail fast at startup when required configuration is missing.

    Gunicorn imports the Flask app at boot, so raising here prevents the
    server from ever starting with authentication disabled.
    """
    if not Env.API_SECRET.strip():
        raise RuntimeError(
            'API_SECRET must be set to a non-empty value. Refusing to start '
            'with authentication disabled — set API_SECRET in the environment '
            'or a .env file and try again.'
        )
