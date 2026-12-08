"""Frame timing helpers (seconds and frame counts at a fixed FPS)."""

from __future__ import annotations

HOOK_SECONDS = 2.0
NORMAL_PLY_SECONDS = 0.6
COMMENTARY_PLY_SECONDS = 2.5
END_SECONDS = 3.0


def seconds_to_frames(seconds: float, fps: int) -> int:
    """Round duration to the nearest whole frame count (minimum 1)."""
    if seconds <= 0:
        raise ValueError("seconds must be positive")
    frames = round(seconds * fps)
    return max(1, frames)


def ply_duration_seconds(ply: int, commentary_plies: set[int]) -> float:
    if ply in commentary_plies:
        return COMMENTARY_PLY_SECONDS
    return NORMAL_PLY_SECONDS


def segment_frame_counts(
    num_plies: int,
    commentary_plies: set[int],
    *,
    fps: int,
    has_hook: bool,
) -> list[tuple[str, int, int | None]]:
    """
  Return ordered segments: (kind, frame_count, ply_or_none).
  kind is 'hook', 'ply', or 'end'.
  """
    segments: list[tuple[str, int, int | None]] = []
    if has_hook:
        segments.append(("hook", seconds_to_frames(HOOK_SECONDS, fps), None))
    for ply in range(1, num_plies + 1):
        sec = ply_duration_seconds(ply, commentary_plies)
        segments.append(("ply", seconds_to_frames(sec, fps), ply))
    segments.append(("end", seconds_to_frames(END_SECONDS, fps), None))
    return segments


def total_duration_seconds(
    num_plies: int,
    commentary_plies: set[int],
    *,
    has_hook: bool,
) -> float:
    total = END_SECONDS
    if has_hook:
        total += HOOK_SECONDS
    for ply in range(1, num_plies + 1):
        total += ply_duration_seconds(ply, commentary_plies)
    return total