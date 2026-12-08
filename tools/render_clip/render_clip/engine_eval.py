"""Optional Stockfish centipawn eval from White's perspective."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

import chess
import chess.engine

logger = logging.getLogger(__name__)

DEPTH = 12
TIME_LIMIT = chess.engine.Limit(time=0.08)


def resolve_stockfish(explicit: str | None) -> str | None:
    if explicit:
        path = Path(explicit)
        if path.is_file():
            return str(path.resolve())
        logger.warning("Stockfish not found at %s", explicit)
        return None
    found = shutil.which("stockfish")
    if found:
        return found
    return None


class EvalProvider:
    def __init__(self, stockfish_path: str | None):
        self._engine: chess.engine.SimpleEngine | None = None
        if stockfish_path:
            try:
                self._engine = chess.engine.SimpleEngine.popen_uci(stockfish_path)
            except (chess.engine.EngineError, OSError) as exc:
                logger.warning("Could not start Stockfish (%s); eval bar disabled.", exc)
                self._engine = None
        else:
            logger.info(
                "Stockfish not on PATH; eval bar omitted. "
                "Install stockfish or pass --stockfish."
            )
        self._cache: dict[str, int | None] = {}

    def close(self) -> None:
        if self._engine is not None:
            self._engine.quit()
            self._engine = None

    def __enter__(self) -> EvalProvider:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    @property
    def available(self) -> bool:
        return self._engine is not None

    def eval_white_cp(self, board: chess.Board) -> int | None:
        if self._engine is None:
            return None
        key = board.board_fen() + (" w" if board.turn else " b")
        if key in self._cache:
            return self._cache[key]
        cp = self._compute_white_cp(board)
        self._cache[key] = cp
        return cp

    def _compute_white_cp(self, board: chess.Board) -> int | None:
        if board.is_checkmate():
            if board.turn == chess.WHITE:
                return -30000
            return 30000
        if board.is_stalemate() or board.is_insufficient_material():
            return 0
        # Ply states are stored without a move stack, so check repetition safely.
        try:
            if board.can_claim_threefold_repetition():
                return 0
        except (IndexError, ValueError):
            pass
        try:
            info = self._engine.analyse(board, TIME_LIMIT, info=chess.engine.INFO_SCORE)
        except chess.engine.EngineError:
            return None
        score = info.get("score")
        if score is None:
            return None
        cp = score.white().score(mate_score=100_000)
        if cp is None:
            return None
        return int(max(-1000, min(1000, cp)))