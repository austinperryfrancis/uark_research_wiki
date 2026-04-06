from app.utils.filenames import paper_note_filename, sanitize_filename


def test_sanitize_filename() -> None:
    assert sanitize_filename("A/B:C*D?") == "ABCD"


def test_paper_note_filename() -> None:
    assert paper_note_filename(2024, "A Very Long Paper Title") == "2024 - A Very Long Paper Title.md"
