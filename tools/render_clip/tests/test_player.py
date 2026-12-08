import chess.pgn

from render_clip.player import detect_player_colour, end_card_lines


def _game(headers: dict[str, str]) -> chess.pgn.Game:
    game = chess.pgn.Game()
    for k, v in headers.items():
        game.headers[k] = v
    return game


def test_detect_brandon_black_flips():
    game = _game({"White": "Opponent", "Black": "Brandon Neill", "Result": "0-1"})
    view = detect_player_colour(game, "brandon")
    assert view.flip_board is True
    assert view.colour is not None


def test_end_card_brandon_wins():
    game = _game({"White": "X", "Black": "Brandon", "Result": "0-1"})
    view = detect_player_colour(game, "Brandon")
    headline, result = end_card_lines(game, view)
    assert headline == "Brandon wins"
    assert result == "0-1"