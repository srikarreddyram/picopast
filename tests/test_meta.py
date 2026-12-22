from picopast import meta


def test_project_title_is_one_of_the_two():
    assert meta.PROJECT_TITLE in (meta.WORKING_TITLE, meta.REGISTERED_TITLE)
    assert meta.TITLE_CHOICE in ("working", "registered")
