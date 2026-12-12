from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.core.config import Settings


@pytest.mark.parametrize("app_env", ["development", "production"])
@pytest.mark.parametrize("database_url", [None, ""])
def test_database_url_is_required(app_env: str, database_url: str | None) -> None:
    with pytest.raises(ValidationError, match="DATABASE_URL"):
        Settings(_env_file=None, database_url=database_url, app_env=app_env)


def test_database_url_is_loaded_from_configured_env_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text(
        "DATABASE_URL=sqlite:///from-env-file.db\nAPP_ENV=development\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file, app_env="development")

    assert settings.database_url == "sqlite:///from-env-file.db"


def test_production_accepts_an_explicit_database_url() -> None:
    settings = Settings(
        _env_file=None,
        app_env="production",
        database_url="postgresql+psycopg://localhost/exportiq",
    )

    assert settings.app_env == "production"
