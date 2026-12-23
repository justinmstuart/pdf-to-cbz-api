import io
import logging
from pathlib import Path
from unittest.mock import patch

import pytest

from constants.errors import Errors

TEST_SECRET = 'test-secret'
AUTH_HEADERS = {'Authorization': f'Bearer {TEST_SECRET}'}


@pytest.fixture(autouse=True)
def mock_auth():
    with patch('middleware.auth.Env') as mock_env:
        mock_env.API_SECRET = TEST_SECRET
        yield mock_env


def test_no_file_in_request_returns_400(client):
    response = client.post('/pdf-to-cbz/', headers=AUTH_HEADERS)
    assert response.status_code == 400
    assert response.get_json()['error'] == Errors.INVALID_REQUEST_NO_FILE


def test_empty_filename_returns_400(client):
    data = {'file': (io.BytesIO(b''), '', 'application/pdf')}
    response = client.post(
        '/pdf-to-cbz/',
        headers=AUTH_HEADERS,
        data=data,
        content_type='multipart/form-data',
    )
    assert response.status_code == 400
    assert response.get_json()['error'] == Errors.INVALID_REQUEST_NO_FILE


def test_invalid_file_extension_returns_400(client):
    data = {'file': (io.BytesIO(b'fake content'), 'test.txt', 'text/plain')}
    response = client.post(
        '/pdf-to-cbz/',
        headers=AUTH_HEADERS,
        data=data,
        content_type='multipart/form-data',
    )
    assert response.status_code == 400
    assert response.get_json()['error'] == Errors.INVALID_FILE_TYPE


def test_invalid_mimetype_returns_400(client):
    data = {'file': (io.BytesIO(b'fake content'), 'test.pdf', 'text/plain')}
    response = client.post(
        '/pdf-to-cbz/',
        headers=AUTH_HEADERS,
        data=data,
        content_type='multipart/form-data',
    )
    assert response.status_code == 400
    assert response.get_json()['error'] == Errors.INVALID_FILE_TYPE


def test_conversion_exception_returns_500(client, tmp_path, monkeypatch, caplog):
    monkeypatch.chdir(tmp_path)

    def fake_process(_temp_dir):
        raise RuntimeError('secret /internal/path conversion detail')

    with caplog.at_level(logging.ERROR), patch(
        'blueprints.pdf_to_cbz_bp.process_pdf_files',
        side_effect=fake_process
    ):
        data = {'file': (io.BytesIO(b'%PDF fake'), 'test.pdf', 'application/pdf')}
        response = client.post(
            '/pdf-to-cbz/',
            headers=AUTH_HEADERS,
            data=data,
            content_type='multipart/form-data',
        )
    assert response.status_code == 500
    assert response.get_json()['error'] == Errors.CONVERSION_FAILED
    assert 'secret /internal/path' not in response.get_json()['error']
    assert 'secret /internal/path' in caplog.text
    assert any(record.exc_info for record in caplog.records)
    assert list((tmp_path / 'temp').iterdir()) == []


def test_missing_cbz_after_conversion_returns_500(client, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    with patch('blueprints.pdf_to_cbz_bp.process_pdf_files'):
        data = {'file': (io.BytesIO(b'%PDF fake'), 'test.pdf', 'application/pdf')}
        response = client.post(
            '/pdf-to-cbz/',
            headers=AUTH_HEADERS,
            data=data,
            content_type='multipart/form-data',
        )
    assert response.status_code == 500
    assert response.get_json()['error'] == Errors.CONVERSION_FAILED
    assert list((tmp_path / 'temp').iterdir()) == []


def test_successful_conversion_returns_cbz_and_cleans_up(client, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def fake_process(temp_dir):
        pdf_file = next(Path(temp_dir).glob('*.pdf'))
        pdf_file.with_suffix('.cbz').write_bytes(b'PK\x03\x04fake cbz content')

    with patch(
        'blueprints.pdf_to_cbz_bp.process_pdf_files',
        side_effect=fake_process
    ):
        data = {'file': (io.BytesIO(b'%PDF fake'), 'test.pdf', 'application/pdf')}
        response = client.post(
            '/pdf-to-cbz/',
            headers=AUTH_HEADERS,
            data=data,
            content_type='multipart/form-data',
        )
        assert response.status_code == 200
        assert response.content_type == 'application/vnd.comicbook+zip'
        assert list((tmp_path / 'temp').iterdir()) != []
        assert response.data == b'PK\x03\x04fake cbz content'
        response.close()
    assert list((tmp_path / 'temp').iterdir()) == []


def test_cors_headers_present_on_post_endpoint(client):
    """Test that CORS headers are present on POST endpoint response."""
    headers = {**AUTH_HEADERS, 'Origin': 'http://example.com'}
    response = client.post('/pdf-to-cbz/', headers=headers)
    assert response.status_code == 400  # Expected: no file in request
    assert 'Access-Control-Allow-Origin' in response.headers
