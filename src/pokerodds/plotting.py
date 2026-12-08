"""Картинка графика «следующая карта» (нужен необязательный пакет matplotlib)."""

from __future__ import annotations

from typing import Sequence

from .analysis import NextCard
from .cards import SUIT_SYMBOLS, card_str, suit_of
from .i18n import num, t

SUIT_COLORS = ("#222222", "#d9534b", "#4a86e8", "#34a853")


def save_next_card_plot(items: Sequence[NextCard], path: str, current_category: int, stage_label: str) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError(t("plot_missing")) from exc

    values = [it.equity.equity * 100 for it in items]
    colors = ["#e0a030" if it.category > current_category else "#9aa0a8" for it in items]
    avg = sum(values) / len(values)
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.bar(range(len(items)), values, color=colors)
    ax.axhline(avg, color="#444", linestyle="--", linewidth=1)
    ax.text(len(items) - 1, avg + 1, t("plot_avg", v=num(avg)), ha="right", fontsize=9)
    ax.set_xticks(range(len(items)))
    ax.set_xticklabels([card_str(it.card) for it in items], rotation=90, fontsize=8)
    for tick, it in zip(ax.get_xticklabels(), items):
        tick.set_color(SUIT_COLORS[suit_of(it.card)])
    ax.set_ylabel(t("plot_ylabel"))
    ax.set_title(t("plot_title", street=stage_label))
    ax.set_xlabel(t("plot_xlabel") + " " + SUIT_SYMBOLS)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
