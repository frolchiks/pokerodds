"""Оценка лучшей пятикарточной комбинации из 5-7 карт.

Результат: целое число, большее число = сильнее рука. Категория = score // 13**5.
"""

from __future__ import annotations

from typing import Iterable, Optional, Sequence

from .i18n import get_language

HAND_NAMES = (
    "Старшая карта",
    "Пара",
    "Две пары",
    "Тройка",
    "Стрит",
    "Флеш",
    "Фулл-хаус",
    "Каре",
    "Стрит-флеш",
)
HAND_NAMES_EN = (
    "High card",
    "Pair",
    "Two pair",
    "Three of a kind",
    "Straight",
    "Flush",
    "Full house",
    "Four of a kind",
    "Straight flush",
)
_BASE = 13**5


def _straight_high(mask: int) -> int:
    """Старший ранг стрита в маске рангов или -1. Туз может быть единицей (A-2-3-4-5 -> 3)."""
    m = (mask << 1) | ((mask >> 12) & 1)
    for r in range(12, 2, -1):
        if ((m >> (r - 3)) & 31) == 31:
            return r
    return -1


_STRAIGHT = [_straight_high(m) for m in range(1 << 13)]


def _score(category: int, ranks: Sequence[int]) -> int:
    s = category
    for i in range(5):
        s = s * 13 + (ranks[i] if i < len(ranks) else 0)
    return s


def _top(rc: Sequence[int], skip: Iterable[int], n: int) -> list:
    skip = set(skip)
    out = []
    for r in range(12, -1, -1):
        if rc[r] > 0 and r not in skip:
            out.append(r)
            if len(out) == n:
                break
    return out


def evaluate(cards: Iterable[int]) -> int:
    rc = [0] * 13
    suit_mask = [0] * 4
    suit_count = [0] * 4
    all_mask = 0
    for c in cards:
        r, s = c >> 2, c & 3
        rc[r] += 1
        suit_mask[s] |= 1 << r
        suit_count[s] += 1
        all_mask |= 1 << r

    flush_suit = -1
    for s in range(4):
        if suit_count[s] >= 5:
            flush_suit = s

    if flush_suit >= 0:
        high = _STRAIGHT[suit_mask[flush_suit]]
        if high >= 0:
            return _score(8, (high,))

    quad = -1
    trips, pairs = [], []
    for r in range(12, -1, -1):
        n = rc[r]
        if n == 4:
            quad = r
        elif n == 3:
            trips.append(r)
        elif n == 2:
            pairs.append(r)

    if quad >= 0:
        return _score(7, (quad, *_top(rc, (quad,), 1)))
    if trips and (len(trips) > 1 or pairs):
        if len(trips) > 1:
            pair = max(trips[1], pairs[0] if pairs else -1)
        else:
            pair = pairs[0]
        return _score(6, (trips[0], pair))
    if flush_suit >= 0:
        ranks = [r for r in range(12, -1, -1) if (suit_mask[flush_suit] >> r) & 1][:5]
        return _score(5, ranks)
    high = _STRAIGHT[all_mask]
    if high >= 0:
        return _score(4, (high,))
    if trips:
        return _score(3, (trips[0], *_top(rc, (trips[0],), 2)))
    if len(pairs) >= 2:
        return _score(2, (pairs[0], pairs[1], *_top(rc, (pairs[0], pairs[1]), 1)))
    if pairs:
        return _score(1, (pairs[0], *_top(rc, (pairs[0],), 3)))
    return _score(0, _top(rc, (), 5))


def category(score: int) -> int:
    """Номер категории 0..8 (индекс в HAND_NAMES)."""
    return score // _BASE


def hand_names(lang: Optional[str] = None) -> tuple:
    """Названия комбинаций на языке `lang` (по умолчанию текущий язык интерфейса)."""
    return HAND_NAMES_EN if (lang or get_language()) == "en" else HAND_NAMES


def hand_name(cards: Iterable[int], lang: Optional[str] = None) -> str:
    return hand_names(lang)[category(evaluate(cards))]
