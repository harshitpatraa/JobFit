import pytest

from app.core.config import Settings


@pytest.mark.parametrize("given,expected", [
    ("postgres://u:p@h:5432/db", "postgresql+psycopg://u:p@h:5432/db"),          # Render / Heroku style
    ("postgresql://u:p@h/db", "postgresql+psycopg://u:p@h/db"),
    ("postgresql+psycopg://u:p@h/db", "postgresql+psycopg://u:p@h/db"),          # already explicit: untouched
    ("sqlite:///./x.db", "sqlite:///./x.db"),
])
def test_database_url_driver_is_normalised(given, expected):
    assert Settings(database_url=given).database_url == expected
