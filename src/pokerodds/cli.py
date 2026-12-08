"""Командная строка: python -m pokerodds AsKd --board Qh7d2c -o 2 -r 30 --pot 100 --call 20"""

from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

from . import __version__
from .analysis import STAGES, NextCard, analyze_outs, next_card_equities, stage_equities
from .cards import card_str, cards_str, parse_cards
from .evaluator import category, evaluate, hand_names
from .i18n import LANGUAGES, detect_language, integer, num, pct, set_language, t
from .plotting import save_next_card_plot
from .potodds import evaluate_call
from .simulate import Equity, simulate, validate

BOARD_KEYS = {0: "board_preflop", 3: "board_flop", 4: "board_turn", 5: "board_river"}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pokerodds", description=t("desc"), epilog=t("epilog"), allow_abbrev=False)
    p.add_argument("hero", help=t("h_hero"))
    p.add_argument("-b", "--board", default="", help=t("h_board"))
    p.add_argument("-o", "--opponents", type=int, default=1, help=t("h_opp"))
    p.add_argument("-r", "--range", type=float, default=100, dest="range_percent", help=t("h_range"))
    p.add_argument("-n", "--iterations", type=int, default=30000, help=t("h_iter"))
    p.add_argument("--pot", type=float, help=t("h_pot"))
    p.add_argument("--call", type=float, help=t("h_call"))
    p.add_argument("--chart", action="store_true", help=t("h_chart"))
    p.add_argument("--chart-iterations", type=int, default=3000, help=t("h_chart_iter"))
    p.add_argument("--plot", metavar="FILE", help=t("h_plot"))
    p.add_argument("-w", "--workers", type=int, default=0, help=t("h_workers"))
    p.add_argument("--seed", type=int, help=t("h_seed"))
    p.add_argument("--lang", choices=LANGUAGES, help=t("h_lang"))
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def _pick_language(argv: Optional[List[str]]) -> str:
    """Язык нужен до сборки основного парсера (для справки), поэтому --lang читаем отдельно."""
    pre = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    pre.add_argument("--lang")
    known, _ = pre.parse_known_args(argv)
    return known.lang if known.lang in LANGUAGES else detect_language()


def _ascii_chart(items: List[NextCard], current: int) -> List[str]:
    names = hand_names()
    top = max(i.equity.equity for i in items) or 1
    lines = []
    for it in items:
        bar = "█" * max(1, round(it.equity.equity / top * 30))
        mark = "★" if it.category > current else " "
        lines.append(f"  {card_str(it.card):>4} {mark} {bar:<30} {pct(it.equity.equity):>6}  {names[it.category]}")
    return lines


def format_report(args, hero, board, workers) -> str:
    names = hand_names()
    out: List[str] = []
    n = len(board)
    out.append(t("r_cards") + cards_str(hero))
    out.append(t("r_board", cards=cards_str(board) if board else "-", street=t(BOARD_KEYS[n])))
    rng = t("r_any") if args.range_percent >= 100 else t("r_top", p=f"{args.range_percent:g}")
    out.append(t("r_opp", n=args.opponents, rng=rng))
    out.append("")

    main: Equity = simulate(hero, board, args.opponents, args.iterations, args.range_percent, args.seed, workers)
    out.append(t("r_equity", x=pct(main.equity)))
    out.append(t("r_breakdown", w=pct(main.win), t=pct(main.tie), l=pct(main.lose)))
    out.append(t("r_sims", n=integer(main.iterations), m=num(main.margin * 100)))

    if n > 0:
        stages = stage_equities(hero, board, args.opponents, max(10000, args.iterations // 3),
                                args.range_percent, args.seed, workers)
        out.append("")
        out.append(t("r_stages"))
        for key, _k in STAGES:
            value = pct(stages[key].equity) if key in stages else "-"
            out.append(f"  {t('stage_' + key):<8} {value:>6}")
    if n >= 3:
        out.append("")
        out.append(t("r_current", name=names[category(evaluate([*hero, *board]))]))

    if n in (3, 4):
        r = analyze_outs(hero, board)
        out.append("")
        line = t("r_outs", outs=r.outs, rest=r.remaining, pn=pct(r.p_next))
        out.append(line + (t("r_outs_river", pr=pct(r.p_river)) if n == 3 else ""))
        for cat, p in r.distribution.items():
            out.append(f"  {names[cat]:<15} {pct(p):>6}")

    if args.pot is not None and args.call is not None:
        po = evaluate_call(args.pot, args.call, main.equity)
        out.append("")
        out.append(t("r_potodds", need=pct(po.required_equity), ratio=num(po.pot_to_call)))
        sign = "+" if po.expected_value >= 0 else "−"
        key = "r_call_ok" if po.profitable else "r_call_bad"
        out.append(t(key, ev=sign + num(abs(po.expected_value), 2)))

    if args.chart or args.plot:
        out.append("")
        if n not in (3, 4):
            out.append(t("r_chart_na"))
        else:
            items = next_card_equities(hero, board, args.opponents, args.chart_iterations,
                                       args.range_percent, args.seed, workers)
            cur = category(evaluate([*hero, *board]))
            street = t("board_turn") if n == 3 else t("board_river")
            out.append(t("r_chart_hdr", street=street))
            out.extend(_ascii_chart(items, cur))
            if args.plot:
                save_next_card_plot(items, args.plot, cur, street)
                out.append("")
                out.append(t("r_saved", path=args.plot))
    return "\n".join(out)


def main(argv: Optional[List[str]] = None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    set_language(_pick_language(argv))
    parser = build_parser()
    args = parser.parse_args(argv)
    if (args.pot is None) != (args.call is None):
        parser.error(t("err_pot_call"))
    try:
        hero, board = parse_cards(args.hero), parse_cards(args.board)
        validate(hero, board, args.opponents)
        if not 0 < args.range_percent <= 100:
            raise ValueError(t("range_bounds"))
        if args.call is not None and (args.call <= 0 or args.pot < 0):
            raise ValueError(t("pot_call_invalid"))
    except ValueError as exc:
        parser.error(str(exc))
    workers = args.workers or os.cpu_count() or 1
    try:
        print(format_report(args, hero, board, workers))
    except RuntimeError as exc:
        print(t("err_prefix", error=exc), file=sys.stderr)
        return 1
    except BrokenPipeError:  # например, `pokerodds ... | head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    return 0


if __name__ == "__main__":
    sys.exit(main())
