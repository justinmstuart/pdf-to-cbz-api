from unittest.mock import patch

import pytest

TEST_SECRET = 'test-secret'


@pytest.fixture(autouse=True)
def set_api_secret():
    with patch('middleware.auth.Env') as mock_env:
        mock_env.API_SECRET = TEST_SECRET
        yield mock_env


def test_missing_auth_header_returns_401(client):
    response = client.post('/pdf-to-cbz/')
    assert response.status_code == 401


def test_wrong_token_returns_401(client):
    response = client.post('/pdf-to-cbz/', headers={'Authorization': 'Bearer wrong-token'})
    assert response.status_code == 401


def test_valid_token_passes_auth(client):
    response = client.post('/pdf-to-cbz/', headers={'Authorization': f'Bearer {TEST_SECRET}'})
    # Auth passes but no file in request → 400
    assert response.status_code == 400


def test_empty_token_returns_401(client):
    response = client.post('/pdf-to-cbz/', headers={'Authorization': 'Bearer '})
    assert response.status_code == 401


def test_non_ascii_token_returns_401_not_500(client):
    # compare_digest raises on non-ASCII str, so the check encodes to bytes;
    # a unicode token must be rejected cleanly.
    response = client.post('/pdf-to-cbz/', headers={'Authorization': 'Bearer töken'})
    assert response.status_code == 401


def test_unset_secret_fails_closed(client):
    # An empty API_SECRET must reject every request, including a request
    # with an empty bearer token that would otherwise match it.
    with patch('middleware.auth.Env') as empty_env:
        empty_env.API_SECRET = ''

        no_header = client.post('/pdf-to-cbz/')
        empty_bearer = client.post('/pdf-to-cbz/', headers={'Authorization': 'Bearer '})

    assert no_header.status_code == 401
    assert empty_bearer.status_code == 401
