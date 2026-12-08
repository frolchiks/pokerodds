"""Переводы интерфейса и сообщений об ошибках (ru / en) и форматирование чисел."""

from __future__ import annotations

import locale
import os
from typing import Optional

LANGUAGES = ("ru", "en")

# ключ -> (русский, английский)
_MESSAGES = {
    # ошибки
    "card_bad": ("Не удалось разобрать карту: {text!r}", "Could not parse card: {text!r}"),
    "cards_bad": ("Не удалось разобрать карты: {text!r}", "Could not parse cards: {text!r}"),
    "dup_card": ("Одна и та же карта указана дважды", "The same card appears more than once"),
    "need_two": ("Нужно ровно две карты игрока", "Exactly two hole cards are required"),
    "board_size": ("На столе должно быть 0, 3, 4 или 5 карт", "The board must have 0, 3, 4 or 5 cards"),
    "opp_range": ("Соперников может быть от 1 до 9", "The number of opponents must be between 1 and 9"),
    "range_empty": ("Диапазон соперников пуст при заданных картах", "The opponents' range is empty for the given cards"),
    "exact_river_only": ("Точный перебор доступен только на ривере (5 карт на столе)",
                         "Exact enumeration is only available on the river (5 board cards)"),
    "range_bounds": ("Диапазон должен быть в пределах (0, 100]", "The range must be within (0, 100]"),
    "outs_only": ("Ауты считаются на флопе и тёрне", "Outs are calculated on the flop and turn only"),
    "chart_only": ("График следующей карты строится на флопе и тёрне",
                   "The next-card chart is built on the flop and turn only"),
    "pot_call_invalid": ("Банк должен быть >= 0, а сумма колла > 0", "The pot must be >= 0 and the call amount > 0"),
    "err_pot_call": ("--pot и --call нужно указывать вместе", "--pot and --call must be given together"),
    "err_prefix": ("Ошибка: {error}", "Error: {error}"),
    # справка командной строки (знак %% нужен argparse)
    "desc": ("Шансы на победу в Texas Hold'em на префлопе, флопе, тёрне и ривере.",
             "Win probability in Texas Hold'em on the preflop, flop, turn and river."),
    "epilog": ("Примеры карт: As Kd, AsKd, 10h 7c. Масти: s h d c или ♠ ♥ ♦ ♣.",
               "Card examples: As Kd, AsKd, 10h 7c. Suits: s h d c or ♠ ♥ ♦ ♣."),
    "h_hero": ("ваши две карты, например AsKd", "your two cards, e.g. AsKd"),
    "h_board": ("карты стола: 0, 3, 4 или 5, например 'Qh 7d 2c'", "board cards: 0, 3, 4 or 5, e.g. 'Qh 7d 2c'"),
    "h_opp": ("число соперников 1-9 (по умолчанию 1)", "number of opponents 1-9 (default 1)"),
    "h_range": ("соперники играют топ-X%% рук (по умолчанию 100, то есть любые)",
                "opponents play the top X%% of hands (default 100, i.e. any hand)"),
    "h_iter": ("симуляций для основного расчёта", "simulations for the main calculation"),
    "h_pot": ("банк, включая ставку соперника", "pot, including the opponent's bet"),
    "h_call": ("сумма, которую нужно доплатить для колла", "amount you must pay to call"),
    "h_chart": ("график по следующей карте (флоп и тёрн)", "next-card chart (flop and turn)"),
    "h_chart_iter": ("симуляций на каждую карту графика", "simulations per chart card"),
    "h_plot": ("сохранить график в картинку (нужен matplotlib)", "save the chart as an image (needs matplotlib)"),
    "h_workers": ("число процессов (0 = по числу ядер)", "number of processes (0 = number of CPU cores)"),
    "h_seed": ("seed для воспроизводимого результата", "seed for a reproducible result"),
    "h_lang": ("язык интерфейса (по умолчанию определяется по системе)",
               "interface language (detected from the system by default)"),
    # отчёт
    "r_cards": ("Ваши карты: ", "Your cards: "),
    "r_board": ("Стол:       {cards} ({street})", "Board:      {cards} ({street})"),
    "board_preflop": ("префлоп", "preflop"),
    "board_flop": ("флоп", "flop"),
    "board_turn": ("тёрн", "turn"),
    "board_river": ("ривер", "river"),
    "r_opp": ("Соперников: {n}, {rng}", "Opponents:  {n}, {rng}"),
    "r_any": ("любые руки", "any hands"),
    "r_top": ("топ-{p}% рук (оценка по формуле Чена)", "top {p}% of hands (Chen formula estimate)"),
    "r_equity": ("Шанс победы (эквити): {x}", "Win probability (equity): {x}"),
    "r_breakdown": ("  победа {w}, ничья {t}, поражение {l}", "  win {w}, tie {t}, loss {l}"),
    "r_sims": ("  {n} симуляций, погрешность около ±{m} п.п.", "  {n} simulations, margin of error about ±{m} pp"),
    "r_stages": ("По стадиям:", "By stage:"),
    "stage_preflop": ("Префлоп", "Preflop"),
    "stage_flop": ("Флоп", "Flop"),
    "stage_turn": ("Тёрн", "Turn"),
    "stage_river": ("Ривер", "River"),
    "r_current": ("Сейчас у вас: {name}", "You currently have: {name}"),
    "r_outs": ("Ауты: {outs} из {rest}. Шанс улучшить комбинацию на следующей карте: {pn}",
               "Outs: {outs} of {rest}. Chance to improve your hand on the next card: {pn}"),
    "r_outs_river": (", к риверу: {pr}", ", by the river: {pr}"),
    "r_potodds": ("Шансы банка: нужно эквити не меньше {need} (банк даёт {ratio} к 1)",
                  "Pot odds: you need at least {need} equity (the pot offers {ratio} to 1)"),
    "r_call_ok": ("  Колл выгоден, ожидаемый результат {ev}. Скрытые шансы (implied odds) не учитываются.",
                  "  Calling is profitable, expected value {ev}. Implied odds are not included."),
    "r_call_bad": ("  Колл невыгоден, ожидаемый результат {ev}. Скрытые шансы (implied odds) не учитываются.",
                   "  Calling is unprofitable, expected value {ev}. Implied odds are not included."),
    "r_chart_na": ("График следующей карты доступен только на флопе и тёрне.",
                   "The next-card chart is only available on the flop and turn."),
    "r_chart_hdr": ("Шанс победы по следующей карте ({street}), ★ = улучшает комбинацию:",
                    "Win probability by next card ({street}), ★ = improves your hand:"),
    "r_saved": ("График сохранён: {path}", "Chart saved: {path}"),
    # график-картинка
    "plot_ylabel": ("Шанс победы, %", "Win probability, %"),
    "plot_title": ("Шанс победы по следующей карте ({street}). Жёлтые улучшают комбинацию",
                   "Win probability by next card ({street}). Yellow bars improve your hand"),
    "plot_avg": ("в среднем {v}%", "average {v}%"),
    "plot_xlabel": ("Следующая карта", "Next card"),
    "plot_missing": ("Для --plot установите matplotlib: pip install 'pokerodds[plot]'",
                     "Install matplotlib to use --plot: pip install 'pokerodds[plot]'"),
}


def detect_language() -> str:
    """POKERODDS_LANG, затем переменные локали, затем системная локаль. Неизвестное -> en."""
    for var in ("POKERODDS_LANG", "LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        value = os.environ.get(var)
        if value:
            return "ru" if value.lower().startswith("ru") else "en"
    try:  # Windows: например 'Russian_Russia'
        loc = locale.getlocale()[0] or ""
    except (ValueError, TypeError):
        loc = ""
    return "ru" if loc.lower().startswith("ru") else "en"


_current: Optional[str] = None


def get_language() -> str:
    global _current
    if _current is None:
        _current = detect_language()
    return _current


def set_language(lang: str) -> None:
    global _current
    if lang not in LANGUAGES:
        raise ValueError(f"Unsupported language: {lang!r}; choose from {LANGUAGES}")
    _current = lang


def t(key: str, **kwargs) -> str:
    text = _MESSAGES[key][LANGUAGES.index(get_language())]
    return text.format(**kwargs) if kwargs else text


def num(x: float, digits: int = 1) -> str:
    s = f"{x:.{digits}f}"
    return s.replace(".", ",") if get_language() == "ru" else s


def pct(x: float, digits: int = 1) -> str:
    return num(x * 100, digits) + "%"


def integer(n: int) -> str:
    return f"{n:,}".replace(",", "\u00a0") if get_language() == "ru" else f"{n:,}"
