from picopast import meta


def test_project_title_is_one_of_the_two():
    assert meta.PROJECT_TITLE in (meta.WORKING_TITLE, meta.REGISTERED_TITLE)
    assert meta.TITLE_CHOICE in ("working", "registered")


def test_credentials_are_git_ignored():
    from pathlib import Path

    ignored = Path(__file__).resolve().parents[1].joinpath(".gitignore").read_text().split()
    for pattern in (".netrc", ".env", "*.token"):
        assert pattern in ignored
