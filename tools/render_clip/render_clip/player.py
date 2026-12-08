"""Detect player colour and end-card copy from PGN headers."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import chess.pgn

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PlayerView:
    player_name: str
    colour: chess.Color | None
    flip_board: bool
    warned_missing: bool


def detect_player_colour(
    game: chess.pgn.Game,
    player_query: str,
) -> PlayerView:
    query = player_query.strip()
    if not query:
        query = "Brandon"
    q_lower = query.lower()

    headers = game.headers
    white = headers.get("White", "")
    black = headers.get("Black", "")
    colour: chess.Color | None = None

    white_hit = q_lower in white.lower()
    black_hit = q_lower in black.lower()

    if white_hit and black_hit:
        colour = chess.WHITE
        logger.warning(
            "Player %r matches both White and Black; defaulting to White at bottom.",
            query,
        )
    elif white_hit:
        colour = chess.WHITE
    elif black_hit:
        colour = chess.BLACK

    if colour is None:
        logger.warning(
            "Player %r not found in PGN headers (White=%r, Black=%r); "
            "defaulting to White at bottom.",
            query,
            white,
            black,
        )
        return PlayerView(
            player_name=query,
            colour=None,
            flip_board=False,
            warned_missing=True,
        )

    return PlayerView(
        player_name=query,
        colour=colour,
        flip_board=colour == chess.BLACK,
        warned_missing=False,
    )


def end_card_lines(
    game: chess.pgn.Game,
    player_view: PlayerView,
) -> tuple[str, str]:
    """Return (headline, result_line) for the end card."""
    result = game.headers.get("Result", "*")
    white = game.headers.get("White", "White")
    black = game.headers.get("Black", "Black")

    headline = "Draw"
    if result == "1-0":
        headline = f"{white} wins"
    elif result == "0-1":
        headline = f"{black} wins"
    elif result == "1/2-1/2":
        headline = "Draw"
    else:
        headline = "Game over"

    query = player_view.player_name.lower()
    player_won = False
    is_draw = result == "1/2-1/2"

    if player_view.colour == chess.WHITE and result == "1-0":
        player_won = True
    elif player_view.colour == chess.BLACK and result == "0-1":
        player_won = True
    elif player_view.colour is None:
        if query in white.lower() and result == "1-0":
            player_won = True
        elif query in black.lower() and result == "0-1":
            player_won = True

    if is_draw:
        display_headline = "Draw"
    elif player_won:
        display_headline = f"{player_view.player_name} wins"
    else:
        if result == "1-0":
            display_headline = f"{white} wins"
        elif result == "0-1":
            display_headline = f"{black} wins"
        else:
            display_headline = headline

    return display_headline, result