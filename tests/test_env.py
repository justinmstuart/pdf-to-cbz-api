import os
import subprocess
import sys
from unittest.mock import patch

import pytest

from constants.env import validate


def test_validate_raises_when_api_secret_is_empty():
    with patch('constants.env.Env') as mock_env:
        mock_env.API_SECRET = ''

        with pytest.raises(RuntimeError, match='API_SECRET'):
            validate()


def test_validate_raises_when_api_secret_is_whitespace():
    with patch('constants.env.Env') as mock_env:
        mock_env.API_SECRET = '   '

        with pytest.raises(RuntimeError, match='API_SECRET'):
            validate()


def test_validate_passes_when_api_secret_is_set():
    with patch('constants.env.Env') as mock_env:
        mock_env.API_SECRET = 'a-real-secret'

        validate()  # must not raise


def test_app_module_refuses_to_import_without_api_secret(tmp_path):
    """Gunicorn imports src/app.py at boot; without API_SECRET that import
    must fail so the server never starts with authentication disabled."""
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    src_dir = os.path.join(repo_root, 'src')

    # Stub the python-utils submodule the same way conftest.py does, so the
    # import exercises the real app wiring without the submodule's heavy
    # dependencies (pdf2image and friends are not installed for unit tests).
    script = (
        'import sys, types; '
        "dotenv = types.ModuleType('dotenv'); "
        'dotenv.load_dotenv = lambda *args, **kwargs: None; '
        "sys.modules['dotenv'] = dotenv; "
        "scripts = types.ModuleType('scripts'); "
        "pdf_to_cbz = types.ModuleType('scripts.pdf_to_cbz'); "
        'pdf_to_cbz.process_pdf_files = lambda *args, **kwargs: None; '
        "sys.modules['scripts'] = scripts; "
        "sys.modules['scripts.pdf_to_cbz'] = pdf_to_cbz; "
        'import app; print("IMPORTED_OK")'
    )
    # Stub dotenv so a local .env file cannot satisfy validation: load_dotenv()
    # searches upward from src/constants/env.py, not from the subprocess cwd.
    # Also strip API_SECRET from the environment.
    env = {key: value for key, value in os.environ.items() if key != 'API_SECRET'}
    env['PYTHONPATH'] = src_dir

    result = subprocess.run(
        [sys.executable, '-c', script],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode != 0
    assert 'IMPORTED_OK' not in result.stdout
    assert 'API_SECRET' in result.stderr
