"""Шансы банка: сколько эквити нужно для колла и каков ожидаемый результат."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .i18n import t


@dataclass(frozen=True)
class PotOdds:
    required_equity: float  # минимальное эквити для безубыточного колла
    pot_to_call: float  # «банк к 1»
    expected_value: Optional[float]  # None, если эквити не задано
    profitable: Optional[bool]


def required_equity(pot: float, call: float) -> float:
    """`pot` включает ставку соперника, `call` - сколько нужно доплатить."""
    if pot < 0 or call <= 0:
        raise ValueError(t("pot_call_invalid"))
    return call / (pot + call)


def evaluate_call(pot: float, call: float, equity: Optional[float] = None) -> PotOdds:
    need = required_equity(pot, call)
    if equity is None:
        return PotOdds(need, pot / call, None, None)
    # скрытые шансы (implied odds) не учитываются
    ev = equity * pot - (1 - equity) * call
    return PotOdds(need, pot / call, ev, equity >= need)
