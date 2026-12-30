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


@pytest.mark.parametrize('filename', ['漫画.pdf', 'отчет.pdf'])
def test_non_ascii_pdf_basename_succeeds(client, tmp_path, monkeypatch, filename):
    monkeypatch.chdir(tmp_path)
    stored_names = []

    def fake_process(temp_dir):
        pdf_file = next(Path(temp_dir).glob('*.pdf'))
        stored_names.append(pdf_file.name)
        pdf_file.with_suffix('.cbz').write_bytes(b'PK\x03\x04fake cbz content')

    with patch(
        'blueprints.pdf_to_cbz_bp.process_pdf_files',
        side_effect=fake_process
    ):
        data = {'file': (io.BytesIO(b'%PDF fake'), filename, 'application/pdf')}
        response = client.post(
            '/pdf-to-cbz/',
            headers=AUTH_HEADERS,
            data=data,
            content_type='multipart/form-data',
        )
        assert response.status_code == 200
        assert response.content_type == 'application/vnd.comicbook+zip'
        assert response.data == b'PK\x03\x04fake cbz content'
        assert 'upload.cbz' in response.headers['Content-Disposition']
        response.close()
    assert stored_names == ['upload.pdf']
    assert list((tmp_path / 'temp').iterdir()) == []


def test_non_ascii_unsafe_filename_uses_fallback_stored_name(
    client, tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    stored_paths = []

    def fake_process(temp_dir):
        pdf_file = next(Path(temp_dir).glob('*.pdf'))
        stored_paths.append(pdf_file)
        pdf_file.with_suffix('.cbz').write_bytes(b'PK\x03\x04fake cbz content')

    with patch(
        'blueprints.pdf_to_cbz_bp.process_pdf_files',
        side_effect=fake_process
    ):
        data = {
            'file': (io.BytesIO(b'%PDF fake'), '../../漫画.pdf', 'application/pdf')
        }
        response = client.post(
            '/pdf-to-cbz/',
            headers=AUTH_HEADERS,
            data=data,
            content_type='multipart/form-data',
        )
        assert response.status_code == 200
        assert 'upload.cbz' in response.headers['Content-Disposition']
        response.close()
    assert [path.name for path in stored_paths] == ['upload.pdf']
    assert stored_paths[0].parent.name.startswith('pdf-to-cbz-')
    assert list((tmp_path / 'temp').iterdir()) == []


def test_unsafe_filename_is_sanitized_for_storage(client, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    stored_names = []

    def fake_process(temp_dir):
        pdf_file = next(Path(temp_dir).glob('*.pdf'))
        stored_names.append(pdf_file.name)
        pdf_file.with_suffix('.cbz').write_bytes(b'PK\x03\x04fake cbz content')

    with patch(
        'blueprints.pdf_to_cbz_bp.process_pdf_files',
        side_effect=fake_process
    ):
        data = {'file': (io.BytesIO(b'%PDF fake'), '../../evil.pdf', 'application/pdf')}
        response = client.post(
            '/pdf-to-cbz/',
            headers=AUTH_HEADERS,
            data=data,
            content_type='multipart/form-data',
        )
        assert response.status_code == 200
        assert 'evil.cbz' in response.headers['Content-Disposition']
        response.close()
    assert stored_names == ['evil.pdf']


def test_uppercase_pdf_extension_succeeds(client, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    stored_names = []

    def fake_process(temp_dir):
        pdf_file = next(
            path for path in Path(temp_dir).iterdir() if path.suffix.lower() == '.pdf'
        )
        stored_names.append(pdf_file.name)
        pdf_file.with_suffix('.cbz').write_bytes(b'PK\x03\x04fake cbz content')

    with patch(
        'blueprints.pdf_to_cbz_bp.process_pdf_files',
        side_effect=fake_process
    ):
        data = {'file': (io.BytesIO(b'%PDF fake'), 'Report.PDF', 'application/pdf')}
        response = client.post(
            '/pdf-to-cbz/',
            headers=AUTH_HEADERS,
            data=data,
            content_type='multipart/form-data',
        )
        assert response.status_code == 200
        assert response.data == b'PK\x03\x04fake cbz content'
        assert 'Report.cbz' in response.headers['Content-Disposition']
        response.close()
    assert stored_names == ['Report.PDF']


@pytest.mark.parametrize(
    ('filename', 'mimetype'),
    [
        ('漫画.txt', 'application/pdf'),
        ('漫画.pdf', 'text/plain'),
        ('Report.PDF', 'text/plain'),
    ],
)
def test_invalid_non_ascii_or_uppercase_file_type_returns_400(
    client, filename, mimetype
):
    data = {'file': (io.BytesIO(b'fake content'), filename, mimetype)}
    response = client.post(
        '/pdf-to-cbz/',
        headers=AUTH_HEADERS,
        data=data,
        content_type='multipart/form-data',
    )
    assert response.status_code == 400
    assert response.get_json()['error'] == Errors.INVALID_FILE_TYPE


def test_cors_headers_present_on_post_endpoint(client):
    """Test that CORS headers are present on POST endpoint response."""
    headers = {**AUTH_HEADERS, 'Origin': 'http://example.com'}
    response = client.post('/pdf-to-cbz/', headers=headers)
    assert response.status_code == 400  # Expected: no file in request
    assert 'Access-Control-Allow-Origin' in response.headers
