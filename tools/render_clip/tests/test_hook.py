from render_clip.hook import parse_hook_from_text


def test_hook_line():
    text = "Some intro\nHook: Brandon's trap in 4 moves\n"
    assert parse_hook_from_text(text) == "Brandon's trap in 4 moves"


def test_hook_section():
    text = "## Hook\nFastest checkmate\n\n## Body\n..."
    assert parse_hook_from_text(text) == "Fastest checkmate"