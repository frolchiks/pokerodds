"""Оценка эквити методом Монте-Карло (с параллельными процессами) и точный перебор на ривере."""

from __future__ import annotations

import math
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import combinations
from typing import Optional, Sequence

from .cards import ensure_unique
from .evaluator import evaluate
from .i18n import t
from .ranges import top_range


@dataclass(frozen=True)
class Equity:
    win: float
    tie: float
    lose: float
    equity: float  # при ничьей доля делится поровну
    iterations: int

    @property
    def margin(self) -> float:
        """Примерная погрешность (95%), в долях единицы."""
        return 1.96 * math.sqrt(0.25 / self.iterations)


def validate(hero: Sequence[int], board: Sequence[int], opponents: int) -> None:
    if len(hero) != 2:
        raise ValueError(t("need_two"))
    if len(board) not in (0, 3, 4, 5):
        raise ValueError(t("board_size"))
    if not 1 <= opponents <= 9:
        raise ValueError(t("opp_range"))
    ensure_unique([*hero, *board])


def _run_chunk(hero, board, opponents, iterations, combos, seed):
    rng = random.Random(seed)
    dead = set(hero) | set(board)
    deck = [c for c in range(52) if c not in dead]
    pool = None
    if combos is not None:
        pool = [p for p in combos if p[0] not in dead and p[1] not in dead]
        if not pool:
            raise ValueError(t("range_empty"))
    need = 5 - len(board)
    win = tie = 0
    eq = 0.0
    for _ in range(iterations):
        if pool is None:
            drawn = rng.sample(deck, 2 * opponents + need)
            hands = [(drawn[2 * k], drawn[2 * k + 1]) for k in range(opponents)]
            full_board = list(board) + drawn[2 * opponents :]
        else:
            taken = set()
            hands = []
            for _k in range(opponents):
                for _try in range(200):
                    a, b = rng.choice(pool)
                    if a not in taken and b not in taken:
                        break
                else:  # диапазон почти исчерпан: берём случайную руку
                    a, b = rng.sample([c for c in deck if c not in taken], 2)
                taken.update((a, b))
                hands.append((a, b))
            rest = [c for c in deck if c not in taken]
            full_board = list(board) + rng.sample(rest, need)
        hero_score = evaluate([*hero, *full_board])
        ties, lost = 0, False
        for a, b in hands:
            s = evaluate([a, b, *full_board])
            if s > hero_score:
                lost = True
                break
            if s == hero_score:
                ties += 1
        if not lost:
            if ties:
                tie += 1
                eq += 1 / (ties + 1)
            else:
                win += 1
                eq += 1
    return win, tie, eq


def simulate(
    hero: Sequence[int],
    board: Sequence[int] = (),
    opponents: int = 1,
    iterations: int = 30000,
    range_percent: float = 100,
    seed: Optional[int] = None,
    workers: int = 1,
) -> Equity:
    """Эквити игрока против `opponents` соперников (случайные руки или топ-X%)."""
    validate(hero, board, opponents)
    combos = None if range_percent >= 100 else top_range(range_percent)
    hero, board = tuple(hero), tuple(board)
    base = seed if seed is not None else random.randrange(1 << 30)
    if workers > 1 and iterations >= 20000:
        sizes = [iterations // workers + (1 if i < iterations % workers else 0) for i in range(workers)]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futures = [
                pool.submit(_run_chunk, hero, board, opponents, n, combos, base + i)
                for i, n in enumerate(sizes)
            ]
            parts = [f.result() for f in futures]
    else:
        parts = [_run_chunk(hero, board, opponents, iterations, combos, base)]
    win = sum(p[0] for p in parts)
    tie = sum(p[1] for p in parts)
    eq = sum(p[2] for p in parts)
    n = iterations
    return Equity(win / n, tie / n, 1 - (win + tie) / n, eq / n, n)


def exact_equity_river(hero: Sequence[int], board: Sequence[int], range_percent: float = 100) -> Equity:
    """Точное эквити против ОДНОГО соперника на ривере (перебор всех его рук)."""
    validate(hero, board, 1)
    if len(board) != 5:
        raise ValueError(t("exact_river_only"))
    dead = set(hero) | set(board)
    if range_percent >= 100:
        combos = list(combinations([c for c in range(52) if c not in dead], 2))
    else:
        combos = [p for p in top_range(range_percent) if p[0] not in dead and p[1] not in dead]
    hs = evaluate([*hero, *board])
    win = tie = 0
    for a, b in combos:
        s = evaluate([a, b, *board])
        if hs > s:
            win += 1
        elif hs == s:
            tie += 1
    n = len(combos)
    return Equity(win / n, tie / n, 1 - (win + tie) / n, (win + tie / 2) / n, n)
