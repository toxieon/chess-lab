"""CLI entry point for render_clip."""

from __future__ import annotations

import argparse
import io
import logging
import sys
from collections.abc import Iterator
from pathlib import Path

import chess.pgn
from PIL import Image

from render_clip.board_render import (
    AssetCache,
    PlyState,
    _layout_board,
    build_ply_states,
    render_frame,
)
from render_clip.commentary import commentary_by_ply, load_commentary
from render_clip.engine_eval import EvalProvider, resolve_stockfish
from render_clip.ffmpeg_encode import FPS, HEIGHT, WIDTH, encode_video
from render_clip.hook import load_hook
from render_clip.player import detect_player_colour, end_card_lines
from render_clip.timing import segment_frame_counts, total_duration_seconds


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render a vertical chess clip (1080x1920) from a PGN and commentary JSON.",
    )
    parser.add_argument("pgn", type=Path, help="Input game PGN file")
    parser.add_argument("commentary", type=Path, help="commentary.json path")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output .mp4 path")
    parser.add_argument(
        "--post",
        type=Path,
        default=None,
        help="post.md for hook text (default: post.md beside PGN)",
    )
    parser.add_argument(
        "--player",
        default="Brandon",
        help="Player name substring for board orientation (default: Brandon)",
    )
    parser.add_argument(
        "--stockfish",
        default=None,
        help="Path to stockfish binary (default: stockfish on PATH)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Verbose logging",
    )
    return parser.parse_args(argv)


def _load_game(path: Path) -> chess.pgn.Game:
    text = path.read_text(encoding="utf-8")
    game = chess.pgn.read_game(io.StringIO(text))
    if game is None:
        raise ValueError(f"No game found in {path}")
    return game


def _frame_generator(args: argparse.Namespace) -> Iterator[Image.Image]:
    game = _load_game(args.pgn)
    entries = load_commentary(args.commentary)
    by_ply = commentary_by_ply(entries)
    commentary_plies = set(by_ply.keys())
    player_view = detect_player_colour(game, args.player)
    hook = load_hook(args.post, args.pgn)
    states = build_ply_states(game)
    num_plies = len(states)

    _, _, sq = _layout_board(player_view.flip_board)
    cache = AssetCache(piece_px=max(32, int(sq * 0.88)))

    end_lines = end_card_lines(game, player_view)
    segments = segment_frame_counts(
        num_plies,
        commentary_plies,
        fps=FPS,
        has_hook=hook is not None,
    )

    start_board = game.board()
    stockfish = resolve_stockfish(args.stockfish)
    with EvalProvider(stockfish) as ev:
        for kind, frame_count, ply in segments:
            for _ in range(frame_count):
                if kind == "hook":
                    ply_state = PlyState(
                        board=start_board.copy(stack=False),
                        last_move=None,
                    )
                    cp = ev.eval_white_cp(ply_state.board) if ev.available else None
                    yield render_frame(
                        ply_state,
                        flip=player_view.flip_board,
                        white_cp=cp,
                        caption=None,
                        hook_text=hook,
                        end_card=None,
                        cache=cache,
                        show_eval=ev.available,
                    )
                elif kind == "ply":
                    assert ply is not None
                    ply_state = states[ply - 1]
                    cap = by_ply.get(ply)
                    cp = ev.eval_white_cp(ply_state.board) if ev.available else None
                    yield render_frame(
                        ply_state,
                        flip=player_view.flip_board,
                        white_cp=cp,
                        caption=cap,
                        hook_text=None,
                        end_card=None,
                        cache=cache,
                        show_eval=ev.available,
                    )
                elif kind == "end":
                    if states:
                        final = states[-1]
                    else:
                        final = PlyState(
                            board=start_board.copy(stack=False),
                            last_move=None,
                        )
                    cp = ev.eval_white_cp(final.board) if ev.available else None
                    yield render_frame(
                        final,
                        flip=player_view.flip_board,
                        white_cp=cp,
                        caption=None,
                        hook_text=None,
                        end_card=end_lines,
                        cache=cache,
                        show_eval=ev.available,
                    )

    total = total_duration_seconds(num_plies, commentary_plies, has_hook=hook is not None)
    logging.info(
        "Rendered %s plies, ~%.2fs total, output %dx%d @ %dfps",
        num_plies,
        total,
        WIDTH,
        HEIGHT,
        FPS,
    )


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    if not args.pgn.is_file():
        logging.error("PGN not found: %s", args.pgn)
        return 1
    if not args.commentary.is_file():
        logging.error("commentary not found: %s", args.commentary)
        return 1
    try:
        encode_video(_frame_generator(args), args.output)
    except (ValueError, RuntimeError) as exc:
        logging.error("%s", exc)
        return 1
    logging.info("Wrote %s", args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())