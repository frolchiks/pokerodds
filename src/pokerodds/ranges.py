"""Диапазоны рук соперника: «топ-X% стартовых рук» по приближённой формуле Чена."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from typing import List, Tuple

from .cards import RANKS
from .i18n import t

Combo = Tuple[int, int]  # две карты, a < b
TOTAL_COMBOS = 1326


@dataclass(frozen=True)
class HandClass:
    hi: int
    lo: int
    suited: bool
    score: float

    @property
    def combos(self) -> int:
        return 6 if self.hi == self.lo else (4 if self.suited else 12)

    @property
    def label(self) -> str:
        a, b = RANKS[self.hi], RANKS[self.lo]
        return a + b if self.hi == self.lo else a + b + ("s" if self.suited else "o")


def chen_score(hi: int, lo: int, suited: bool) -> float:
    """Формула Чена с небольшой добавкой для стабильной сортировки."""

    def value(r: int) -> float:
        return {12: 10, 11: 8, 10: 7, 9: 6}.get(r, (r + 2) / 2)

    points = value(hi)
    if hi == lo:
        return max(5.0, points * 2) + hi / 100
    if suited:
        points += 2
    gap = hi - lo - 1
    points -= 0 if gap <= 0 else {1: 1, 2: 2, 3: 4}.get(gap, 5)
    if gap <= 1 and hi < 10:
        points += 1
    return math.ceil(points) + (hi * 13 + lo) / 1000


def _hand_classes() -> List[HandClass]:
    classes = []
    for hi in range(13):
        for lo in range(hi + 1):
            if hi == lo:
                classes.append(HandClass(hi, lo, False, chen_score(hi, lo, False)))
            else:
                classes.append(HandClass(hi, lo, True, chen_score(hi, lo, True)))
                classes.append(HandClass(hi, lo, False, chen_score(hi, lo, False)))
    return sorted(classes, key=lambda c: c.score, reverse=True)


HAND_CLASSES: List[HandClass] = _hand_classes()


def _class_combos(cls: HandClass) -> List[Combo]:
    out = []
    for a, b in combinations(range(52), 2):
        ra, rb = a >> 2, b >> 2
        if {ra, rb} != {cls.hi, cls.lo}:
            continue
        same_suit = (a & 3) == (b & 3)
        if cls.hi == cls.lo or same_suit == cls.suited:
            out.append((a, b))
    return out


@lru_cache(maxsize=None)
def top_range(percent: float) -> Tuple[Combo, ...]:
    """Все комбинации карт из топ-`percent`% стартовых рук (100 = все 1326)."""
    if not 0 < percent <= 100:
        raise ValueError(t("range_bounds"))
    limit = percent / 100 * TOTAL_COMBOS
    combos: List[Combo] = []
    for cls in HAND_CLASSES:
        if len(combos) >= limit:
            break
        combos.extend(_class_combos(cls))
    return tuple(combos)


def range_labels(percent: float) -> List[str]:
    """Названия классов рук в диапазоне, например ['AA', 'KK', 'AKs', ...]."""
    limit, acc, out = percent / 100 * TOTAL_COMBOS, 0, []
    for cls in HAND_CLASSES:
        if acc >= limit:
            break
        out.append(cls.label)
        acc += cls.combos
    return out
