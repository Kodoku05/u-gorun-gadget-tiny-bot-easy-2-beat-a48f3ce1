"""Causal hourly momentum rotation with pullback entries; integer math only."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars


class Strategy:
    def __init__(self, lookback=6, entry_bps=60, pullback_bps=0,
                 slots=4, hold_bars=2, exit_rank=4):
        self.lookback = lookback
        self.entry_bps = entry_bps
        self.pullback_bps = pullback_bps
        self.slots = slots
        self.hold_bars = hold_bars
        self.exit_rank = exit_rank
        self.history = {}
        self.opened = {}

    def on_batch(self, state, batch):
        fresh = {b["symbol"] for b in batch["bars"]}
        for symbol in sorted(fresh):
            h = self.history.setdefault(symbol, [])
            h.append(state.close(symbol))
            del h[:-49]
        for symbol in state.positions:
            self.opened.setdefault(symbol, state.seq)
        for symbol in list(self.opened):
            if symbol not in state.positions:
                del self.opened[symbol]
        if state.warming_up:
            return []

        signals = {}
        for symbol, h in sorted(self.history.items()):
            if symbol not in fresh or len(h) <= self.lookback:
                continue
            momentum = (h[-1] - h[-1-self.lookback]) * 10000 // h[-1-self.lookback]
            pullback = (h[-1] - h[-4]) * 10000 // h[-4]
            trend = h[-1] * self.lookback >= sum(h[-self.lookback:])
            signals[symbol] = (momentum, pullback, trend)
        ranked = sorted(signals, key=lambda s: (-signals[s][0], s))
        ranks = {s: i + 1 for i, s in enumerate(ranked)}
        orders = []
        for symbol, position in sorted(state.positions.items()):
            if symbol not in signals:
                continue
            age = state.seq - self.opened[symbol]
            if age >= self.hold_bars and (not signals[symbol][2] or ranks[symbol] > self.exit_rank):
                orders.append({"side": "sell", "symbol": symbol, "qty": position.qty,
                               "max_slippage_bps": 10000})

        # The contest has 72 scored hourly bars; warm-up is outside that clock.
        # Protocol v1 supplies no end time. Never infer it from dev timestamps.
        if state.seq - state.warmup_bars >= 68:
            return orders[:state.hello["caps"]["max_orders_per_bar"]]
        caps = state.hello["caps"]
        room = min(self.slots, caps["max_open_positions"]) - len(state.positions)
        cash = state.cash  # This reply's sells cannot fund its buys.
        minimum = int(state.hello["fees"]["min_notional_quote_units"])
        for symbol in ranked[:self.slots]:
            momentum, pullback, trend = signals[symbol]
            # Start at 12%; confirm within three bars before increasing to 24%.
            held = state.positions.get(symbol)
            value = state.value(symbol, held.qty) if held else 0
            h = self.history[symbol]
            # Add only as the pullback starts recovering, not into a new down bar.
            if held and h[-1] < h[-2]:
                continue
            if held and (state.seq - self.opened[symbol] > 3 or value * 10000 >= state.equity * 1800):
                continue
            if ((room <= 0 and not held) or not trend or momentum < self.entry_bps
                    or (not held and pullback > self.pullback_bps)):
                continue
            target = state.equity * (2400 if held else 1200) // 10000
            stake = min(max(0, target - value), state.weight_room(symbol), cash)
            # The signal must also clear the estimated fee/slippage/impact hurdle.
            impact = state.impact_bps(symbol, stake) or 0
            hurdle = 2 * (state.hello["fees"]["fee_bps"] + state.hello["fees"]["slippage_bps"] + impact)
            if stake < minimum or momentum <= hurdle:
                continue
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": stake, "max_slippage_bps": 10000})
            cash -= stake
            room -= int(not held)
        return orders[:caps["max_orders_per_bar"]]

if __name__ == "__main__":
    makefun_bars.run(Strategy().on_batch)
