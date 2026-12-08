from render_clip.timing import (
    COMMENTARY_PLY_SECONDS,
    END_SECONDS,
    HOOK_SECONDS,
    NORMAL_PLY_SECONDS,
    seconds_to_frames,
    segment_frame_counts,
    total_duration_seconds,
)


def test_seconds_to_frames():
    assert seconds_to_frames(1.0, 30) == 30
    assert seconds_to_frames(0.6, 30) == 18
    assert seconds_to_frames(0.01, 30) == 1


def test_total_duration_with_hook():
    plies = 4
    comm = {2, 4}
    expected = HOOK_SECONDS + END_SECONDS
    expected += NORMAL_PLY_SECONDS + COMMENTARY_PLY_SECONDS
    expected += NORMAL_PLY_SECONDS + COMMENTARY_PLY_SECONDS
    assert total_duration_seconds(plies, comm, has_hook=True) == expected


def test_segment_order():
    segs = segment_frame_counts(2, {2}, fps=30, has_hook=True)
    kinds = [s[0] for s in segs]
    assert kinds == ["hook", "ply", "ply", "end"]
    assert segs[1][2] == 1
    assert segs[2][2] == 2