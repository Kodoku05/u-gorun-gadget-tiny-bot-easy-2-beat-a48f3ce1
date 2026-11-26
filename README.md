# Hourly pullback rotation

[![Python](https://img.shields.io/badge/Python-stdlib%20only-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![make.fun](https://img.shields.io/badge/make.fun-Tiny%20Bot%20%242-orange)](https://make.fun/c/u-gorun-gadget-tiny-bot-easy-2-beat-a48f3ce1)

Paper-trading entry for `u-gorun-gadget-tiny-bot-easy-2-beat-a48f3ce1`.
Python standard library only; no network, external signals, randomness, or clock access.
`vendor/makefun_bars.py` is a byte-identical copy of the supplied kit SDK
(SHA-256 `80452b00d2eb1e9c959e73d41cda6ca726cdbe7bfa4065d48278c22eccd276ff`).
The existing MIT LICENSE and repository anchor are preserved.

## Strategy

All seven supplied symbols compete for four long-only slots. Each symbol needs
seven observed closes before it is eligible. On every fresh hourly bar:

1. Rank the universe by six-bar close return, using symbol order to break ties.
2. Enter a top-four symbol only if its six-bar return is at least 60 bps, its
   close is at or above the mean of its last six closes, and its three-bar
   return is nonpositive. This seeks a pullback within a rising relative leader.
3. Buy 12% of current equity initially. During the first three bars after the
   fill, increase toward 24% only if the symbol remains eligible by rank,
   momentum, and trend, and its latest close is nondeclining. Add only while
   the position is below 18% of equity, avoiding repeated tiny adjustments.
   The pullback condition is required for the initial purchase; the add seeks
   confirmation. Every purchase respects available cash and the SDK weight room.
4. After at least two bars from the initial fill, exit if the six-close trend
   fails or the symbol falls outside the top four. There is no fixed loss stop,
   drawdown-triggered liquidation, profit cap, or maximum holding time.
5. Require momentum to exceed estimated round-trip fees, slippage, and current
   depth impact before every buy. This is an activity filter, not a claim that
   trailing momentum guarantees future edge. Keep exits unrestricted by slippage.

Prices, signals, quantities, and money use integers. The SDK owns protocol
validation and serialization. Orders fill next bar; sells never fund buys in
the same reply. At most four positions target 24% each, leaving space below the
25% purchase cap. Price appreciation can increase existing weights, as permitted
by the replay's buy-time cap. No leverage or shorts are used.

**Window clock:** this entry targets the stated 72-bar final. Protocol v1 has no
end timestamp or bar count in hello. The strategy therefore stops all buys,
including additions, at scored sequence 68 and continues allowing exits.
Warm-up bars build indicators but do not count toward that clock. It never uses
dev dates, absolute timestamps, or a fitted trading schedule. The unchanged bot
also stops purchases after sequence 67 in the longer 136-bar dev replay; the
full-dev result below includes that inactivity. The 68-bar diagnostic halves
have no special shorter-horizon override, so a last-bar exit can be rejected
as `after_end` before the replay flattens it.

## Run

The harness supplies newline-delimited hello, batch messages, then done:

```sh
python3 main.py
# Grader-style safe-path invocation also works:
python3 -P -s main.py
```

Each batch produces exactly one JSON reply on stdout; done produces no reply.
There are no third-party dependencies. Only the entry code and SDK are shipped;
no dataset, virtual environment, cache, or transcript bundle is included.

## Local grading

The separate script `/tmp/backtest.py` loads the kit dataset from its original
location. Run from this repository in the build environment:

```sh
python3 -B /tmp/backtest.py
python3 -B /tmp/backtest.py --smoke
```

It imports the exact production Strategy for in-process grading. Smoke mode
instead launches the actual `main.py` subprocess with Python safe-path flags and
exchanges messages in lockstep, then verifies clean exit. It validates wire
orders through the SDK. All windows start cold with 10,000 USDC and their own
account and history; overlapping windows are not independent samples.

The simulator uses one-bar latency; integer-rounded 10 bps fee and 5 bps
slippage on each fill; the exact untouched-pool constant-product depth factor
`1 + amount/D1 (+ amount/D2)`; scaled integer quantities; $1 minimum notional;
25% buy-time position cap; cash, order, and position caps; and forced liquidation
at the final close with close depth and costs. Both tested strategies issue at
most one order per symbol per reply, so the untouched-pool calculation applies.
The comparison baseline matches the kit: equal-notional purchases of all seven
symbols decided on the first batch, then holding until forced liquidation.
Trades below count only the bot's filled orders, including scale-ins, and exclude
forced liquidation. Drawdown includes initial capital, hourly close equity,
and final liquidation. This is a local simulator, not an official remote grade.

### Final production results

All amounts below are USDC; ranges use zero-based bar offsets, end exclusive.

| Window | Bars | Net PnL | Buy-and-hold | Margin | Trades | Max drawdown |
|---|---:|---:|---:|---:|---:|---:|
| Full [0,136) | 136 | -37.124826 | -869.338396 | 832.213570 | 21 | 2.602085% |
| First half [0,68) | 68 | -37.124826 | -660.253229 | 623.128403 | 21 | 2.602085% |
| Second half [68,136) | 68 | -123.107317 | -247.193652 | 124.086335 | 15 | 1.286654% |
| Rolling [0,72) | 72 | -37.124826 | -686.136584 | 649.011758 | 21 | 2.602085% |
| Rolling [32,104) | 72 | -45.757041 | -17.612940 | -28.144101 | 16 | 1.390189% |
| Rolling [64,136) | 72 | -123.107317 | -311.771763 | 188.664446 | 15 | 1.286654% |

The full dataset closes span 2026-10-29 01:00 UTC through 2026-11-03 16:00 UTC.

### Per-symbol realized PnL, including final flatten costs

| Window | FARTCOIN | JITOSOL | POPCAT | RAY | SOL | WETH | WIF |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full [0,136) | 1.648532 | -9.484624 | -23.722966 | -5.565768 | 0.000000 | 0.000000 | 0.000000 |
| First half [0,68) | 1.648532 | -9.484624 | -23.722966 | -5.565768 | 0.000000 | 0.000000 | 0.000000 |
| Second half [68,136) | -34.944903 | -26.544879 | 0.000000 | -24.060063 | -21.978610 | -15.578862 | 0.000000 |
| Rolling [0,72) | 1.648532 | -9.484624 | -23.722966 | -5.565768 | 0.000000 | 0.000000 | 0.000000 |
| Rolling [32,104) | -22.445971 | -9.562744 | -18.373136 | 4.624810 | 0.000000 | 0.000000 | 0.000000 |
| Rolling [64,136) | -34.944903 | -26.544879 | 0.000000 | -24.060063 | -21.978610 | -15.578862 | 0.000000 |

### Selection and limitations

The initial 12-hour momentum / 3-hour pullback rule lost 321.330929 USDC on
full dev and 219.954396 USDC on the middle 72-bar window, trailing its baseline
there by 202.341456 USDC. Shorter momentum with the same pullback structure
improved the sub-period losses. Unstaged six-hour entries produced full PnL
-37.56 USDC, but only 10 trades in the later 72-bar window. The selected
staged version increases the minimum trade count across the three 72-bar tests
to 15, lowers their largest drawdown from 3.065651% to 2.602085%, and improves
the middle-window margin from -36.36 to -28.144101 USDC. The later-window
loss increases from 108.87 to 123.107317 USDC; that tradeoff is explicit.

Other comparisons included trend-following entries without pullbacks, slower
12/24-hour filters, oversold entries with bounce exits, shorter pullback spans,
and wider entry hurdles. None improved the combined activity and sub-period
profile enough to adopt. In particular, a 100-bps entry threshold left only
4–6 trades in some windows, failing the guardrail despite better PnL.

These tests reuse a small development dataset. All final windows above have
negative absolute PnL, although losses are near break-even relative to capital.
The middle 72-bar window underperforms buy-and-hold. No local result promises
profit, eight trades, drawdown compliance, or a paid placement on unseen bars.
There is no paper-capital preservation stop; the full four-slot allocation is
available whenever the signals qualify.

### Protocol and determinism checks

Two complete subprocess passes each replayed all six windows: both exited zero,
with no extra stdout or stderr, matching sequence numbers and SDK-valid orders.
Their reply-byte SHA-256 hashes and all metrics matched each other and the
in-process strategy results. Full-window action SHA-256:
`759a37265b30f6e5ef4ec75b7dc726d8947927779fa3532a5316518d285ae528`.
The three 72-bar windows recorded 21, 16, and 15 trades, with no rejected orders.
No submission, push, or transcript bundle was made.
