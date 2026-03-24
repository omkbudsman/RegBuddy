"""Fast import checks (no database required)."""


def test_fastapi_app_metadata() -> None:
    from app.main import app

    assert app.title == "RegBuddy Layer 1"
