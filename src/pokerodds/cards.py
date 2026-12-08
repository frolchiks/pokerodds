"""Карты как целые числа 0..51: ранг = c >> 2 (0 = двойка ... 12 = туз), масть = c & 3."""

from __future__ import annotations

from typing import Iterable, List

from .i18n import t

RANKS = "23456789TJQKA"
SUITS = "shdc"  # пики, червы, бубны, трефы
SUIT_SYMBOLS = "♠♥♦♣"
_SYMBOL_TO_LETTER = {sym: letter for sym, letter in zip(SUIT_SYMBOLS, SUITS)}


def rank_of(card: int) -> int:
    return card >> 2


def suit_of(card: int) -> int:
    return card & 3


def _normalize(text: str) -> str:
    for sym, letter in _SYMBOL_TO_LETTER.items():
        text = text.replace(sym, letter)
    return text.replace("10", "T")


def parse_card(text: str) -> int:
    """'As', 'td', '10h', 'K♠' -> число 0..51."""
    s = _normalize(text.strip())
    if len(s) != 2:
        raise ValueError(t("card_bad", text=text))
    rank, suit = RANKS.find(s[0].upper()), SUITS.find(s[1].lower())
    if rank < 0 or suit < 0:
        raise ValueError(t("card_bad", text=text))
    return rank * 4 + suit


def parse_cards(text: str) -> List[int]:
    """'As Kd', 'AsKd' или 'As,Kd' -> список карт. Пустая строка -> []."""
    s = _normalize(text)
    for sep in " ,;":
        s = s.replace(sep, "")
    if len(s) % 2:
        raise ValueError(t("cards_bad", text=text))
    return [parse_card(s[i : i + 2]) for i in range(0, len(s), 2)]


def ensure_unique(cards: Iterable[int]) -> None:
    cards = list(cards)
    if len(set(cards)) != len(cards):
        raise ValueError(t("dup_card"))


def card_str(card: int, unicode_suits: bool = True) -> str:
    rank = "10" if RANKS[rank_of(card)] == "T" else RANKS[rank_of(card)]
    suit = SUIT_SYMBOLS[suit_of(card)] if unicode_suits else SUITS[suit_of(card)]
    return rank + suit


def cards_str(cards: Iterable[int], unicode_suits: bool = True) -> str:
    return " ".join(card_str(c, unicode_suits) for c in cards)
