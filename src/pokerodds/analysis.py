"""Надстройки над симуляцией: стадии, ауты, график «следующая карта»."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import combinations
from typing import Dict, List, Optional, Sequence

from .evaluator import category, evaluate
from .i18n import t
from .simulate import Equity, simulate, validate

STAGES = (("preflop", 0), ("flop", 3), ("turn", 4), ("river", 5))


def stage_equities(hero, board, opponents=1, iterations=10000, range_percent=100, seed=None, workers=1) -> Dict[str, Equity]:
    """Эквити на каждой уже пройденной стадии (по первым k картам стола)."""
    validate(hero, board, opponents)
    out = {}
    for name, k in STAGES:
        if k <= len(board):
            out[name] = simulate(hero, board[:k], opponents, iterations, range_percent, seed, workers)
    return out


# ---------- ауты ----------


@dataclass(frozen=True)
class OutsReport:
    current: int  # текущая категория комбинации
    outs: int  # карт, повышающих категорию на следующей улице
    remaining: int  # сколько карт ещё в колоде
    p_next: float  # шанс улучшиться на следующей карте
    p_river: float  # шанс улучшиться к риверу
    distribution: Dict[int, float]  # категория (> текущей) -> шанс закончить ею к риверу


def analyze_outs(hero: Sequence[int], board: Sequence[int]) -> OutsReport:
    """Точный перебор оставшихся карт. Только флоп и тёрн."""
    validate(hero, board, 1)
    if len(board) not in (3, 4):
        raise ValueError(t("outs_only"))
    base = [*hero, *board]
    used = set(base)
    rest = [c for c in range(52) if c not in used]
    cur = category(evaluate(base))
    counts = [0] * 9
    total = 0
    if len(board) == 4:
        extra = ((a,) for a in rest)
    else:
        extra = combinations(rest, 2)
    for cards in extra:
        counts[category(evaluate(base + list(cards)))] += 1
        total += 1
    outs = sum(1 for a in rest if category(evaluate(base + [a])) > cur)
    return OutsReport(
        current=cur,
        outs=outs,
        remaining=len(rest),
        p_next=outs / len(rest),
        p_river=1 - counts[cur] / total,
        distribution={k: counts[k] / total for k in range(cur + 1, 9) if counts[k]},
    )


# ---------- график «следующая карта» ----------


@dataclass(frozen=True)
class NextCard:
    card: int
    equity: Equity
    category: int  # категория комбинации, если придёт эта карта


def _next_card_task(args):
    hero, board, card, opponents, iterations, range_percent, seed = args
    eq = simulate(hero, [*board, card], opponents, iterations, range_percent, seed, 1)
    return NextCard(card, eq, category(evaluate([*hero, *board, card])))


def next_card_equities(
    hero: Sequence[int],
    board: Sequence[int],
    opponents: int = 1,
    iterations: int = 3000,
    range_percent: float = 100,
    seed: Optional[int] = None,
    workers: int = 1,
) -> List[NextCard]:
    """Эквити для каждой возможной следующей карты, от лучшей к худшей."""
    validate(hero, board, opponents)
    if len(board) not in (3, 4):
        raise ValueError(t("chart_only"))
    used = set(hero) | set(board)
    tasks = [
        (tuple(hero), tuple(board), c, opponents, iterations, range_percent, None if seed is None else seed + c)
        for c in range(52)
        if c not in used
    ]
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(_next_card_task, tasks, chunksize=4))
    else:
        results = [_next_card_task(task) for task in tasks]
    return sorted(results, key=lambda r: r.equity.equity, reverse=True)
