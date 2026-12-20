"""JWT secret startup guard: placeholder secrets are fine in development and
fatal anywhere else (a known signing key means anyone can forge an admin token).
"""

import pytest
from pydantic import ValidationError

from app.config import DEFAULT_JWT_SECRET, Settings


@pytest.fixture(autouse=True)
def _isolate_from_env(monkeypatch):
    # Settings reads real env vars and .env; pin what matters so the test
    # only sees the values it passes explicitly.
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    monkeypatch.delenv("JWT_SECRET", raising=False)


def _settings(**kwargs) -> Settings:
    return Settings(_env_file=None, **kwargs)


def test_development_is_the_default_and_accepts_the_default_secret():
    s = _settings()
    assert s.environment == "development"
    assert s.jwt_secret == DEFAULT_JWT_SECRET


@pytest.mark.parametrize("secret", [DEFAULT_JWT_SECRET, "", "   ", "change-me-to-a-random-secret"])
def test_non_development_refuses_a_placeholder_or_empty_secret(secret):
    with pytest.raises(ValidationError, match="JWT_SECRET must be set"):
        _settings(environment="production", jwt_secret=secret)


def test_non_development_accepts_a_real_secret():
    s = _settings(environment="production", jwt_secret="a-real-randomly-generated-secret")
    assert s.jwt_secret == "a-real-randomly-generated-secret"


def test_guard_reads_environment_variables(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "staging")
    with pytest.raises(ValidationError, match="JWT_SECRET must be set"):
        _settings()
