# pokerodds

**English** | [Русский](README.ru.md)

Win-probability calculator for Texas Hold'em on the **preflop, flop, turn and river**.
Pure Python with no required dependencies (saving the chart as an image uses the optional `matplotlib`).

## Features

- **Equity at every stage:** win, tie and loss; ties split the pot equally.
- **Opponent ranges:** any hand, or the "top X% of starting hands" (ranked with the Chen formula).
- **Outs:** exact enumeration of the remaining cards; chance to improve on the next card and by the river, broken down by hand.
- **Next-card chart:** win probability for every possible next card, best to worst (in the terminal or as an image).
- **Pot odds:** required equity to call and the expected value of the call.
- **Speed:** parallel calculation on all CPU cores (`multiprocessing`).
- **Languages:** English and Russian interface.

## Installation

```bash
git clone https://github.com/<your-account>/pokerodds.git
cd pokerodds
pip install -e .            # command-line tool only
pip install -e ".[plot]"    # plus saving the chart as PNG
```

Python 3.9 or newer is required.

## Usage

```bash
pokerodds AsKd                                   # preflop vs one opponent
pokerodds AsKd -b "Qh 7d 2c" -o 2                # flop, two opponents
pokerodds AsKd -b "Qh 7d 2c" -r 30               # opponents play the top 30% of hands
pokerodds AsKd -b "Qh 7d 2c" --pot 100 --call 20 # plus pot odds
pokerodds AhKh -b "2h 7h Qc" --chart             # next-card chart
pokerodds AhKh -b "2h 7h Qc" --plot chart.png    # the same, saved as an image
python -m pokerodds AsKd                         # without installing the command
```

Cards are written as `As Kd`, `AsKd` or `10h 7c`; suits are `s h d c` or `♠ ♥ ♦ ♣`.

| Option | Meaning |
|---|---|
| `-b, --board` | 0, 3, 4 or 5 board cards |
| `-o, --opponents` | 1 to 9 opponents (default 1) |
| `-r, --range` | opponents play the top X% of hands (default 100, i.e. any hand) |
| `-n, --iterations` | simulations for the main calculation (default 30,000) |
| `--pot`, `--call` | pot (including the opponent's bet) and the amount to call |
| `--chart`, `--chart-iterations` | next-card chart and simulations per card |
| `--plot FILE` | save the chart as an image |
| `-w, --workers` | number of processes (0 = number of CPU cores) |
| `--seed` | reproducible result |
| `--lang` | interface language: `ru` or `en` (detected from the system by default) |

### Interface language

The program picks English or Russian from your system language. To force one, use `--lang en` / `--lang ru`
or set the environment variable `POKERODDS_LANG=ru`. The report, help, error messages and chart labels are translated.

### Example output

```text
$ pokerodds AsKd -b "Qh 7d 2c" -o 2 --pot 100 --call 20 --seed 1
Your cards: A♠ K♦
Board:      Q♥ 7♦ 2♣ (flop)
Opponents:  2, any hands

Win probability (equity): 35.3%
  win 34.7%, tie 1.1%, loss 64.2%
  30,000 simulations, margin of error about ±0.6 pp

By stage:
  Preflop   49.5%
  Flop      35.4%
  Turn          -
  River         -

You currently have: High card

Outs: 15 of 47. Chance to improve your hand on the next card: 31.9%, by the river: 60.0%
  Pair             48.8%
  Two pair          8.3%
  Three of a kind   1.4%
  Straight          1.5%

Pot odds: you need at least 16.7% equity (the pot offers 5.0 to 1)
  Calling is profitable, expected value +22.34. Implied odds are not included.
```

Next-card chart (excerpt, ★ = the card improves your hand):

```text
Win probability by next card (turn), ★ = improves your hand:
    3♥ ★ ██████████████████████████████  99.4%  Flush
    5♥ ★ ██████████████████████████████  99.4%  Flush
    4♥ ★ ██████████████████████████████  99.3%  Flush
    6♥ ★ ██████████████████████████████  99.3%  Flush
    9♥ ★ ██████████████████████████████  99.2%  Flush
   10♥ ★ ██████████████████████████████  99.2%  Flush
    J♥ ★ ██████████████████████████████  99.1%  Flush
    8♥ ★ ██████████████████████████████  99.0%  Flush
```

## Use as a library

```python
from pokerodds.cards import parse_cards
from pokerodds.simulate import simulate
from pokerodds.analysis import analyze_outs

hero, board = parse_cards("AsKd"), parse_cards("Qh 7d 2c")
eq = simulate(hero, board, opponents=2, iterations=30000, range_percent=30)
print(eq.equity, eq.win, eq.tie, eq.margin)

outs = analyze_outs(hero, board)
print(outs.outs, outs.p_next, outs.p_river)
```

Library error messages follow the current language; call `pokerodds.i18n.set_language("en")` to choose it.

## How it works

- `cards.py`: a card is an integer 0..51 (rank `c >> 2`, suit `c & 3`) and string parsing.
- `evaluator.py`: best hand from 5-7 cards as a single number (`score // 13**5` is the category). The ace also plays low (A-2-3-4-5 straight).
- `ranges.py`: ranks the 169 starting hands with the Chen formula and picks the top X% by number of combinations.
- `simulate.py`: Monte Carlo with parallel processes, plus exact enumeration on the river (`exact_equity_river`).
- `analysis.py`: equity by stage, outs (exact enumeration) and the next-card chart.
- `potodds.py`: pot odds. `cli.py`, `plotting.py`: interface. `i18n.py`: translations (ru/en) and number formatting.

## Limitations

- Monte Carlo has a margin of error of about `98 / √N` percentage points (about ±0.6 pp at 30,000 simulations); it is printed in the report.
- The Chen formula is an approximation: a heuristic, not a game-theoretic solution.
- The opponents' range does not narrow with the action: a hand is drawn from the top X% independently of the board.
- Pot odds ignore implied odds and future betting.
- "Outs" are counted by hand category, including improvements that come from the board itself.

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests cover translations (same placeholders in every language), the evaluator (all categories, the ace-low straight, kickers), ranges, convergence of the simulation to a known value (AA vs a random hand is about 85.2%), agreement between exact enumeration and Monte Carlo, outs, pot odds and the CLI.

## License

MIT, see [LICENSE](LICENSE).
