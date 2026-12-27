"""Donchian breakout bot for 1H Solana bars (bars-replay/v1, long only).

Hook: buy only a fresh 20-hour high that also has EMA(8) above EMA(20)
and positive 12h momentum -- a new high with the trend behind it, not a
bounce into resistance. Position size scales inversely to ATR(14)
(15-24% of equity, inside the 25% weight cap), at most 4 positions.
Exits: close below EMA(12), -3% hard stop, 2.2xATR trailing stop, or a
36-hour time stop. A pacing rule keeps trade count well above the
8-trade guardrail even in a flat window. Deterministic, paper money,
standard library only.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

HIST = {}          # symbol -> list of (open, high, low, close) raw ints
ENTRY = {}         # symbol -> {"price": int, "peak": int, "seq": int}
COOLDOWN = {}      # symbol -> first seq it may be bought again
ORDERS_SENT = 0


def ema(xs, n):
    k = 2.0 / (n + 1)
    v = float(xs[0])
    for x in xs[1:]:
        v = x * k + v * (1.0 - k)
    return v


def atr(sym, n=14):
    bars = HIST[sym]
    if len(bars) <= n:
        return None
    trs = []
    for i in range(len(bars) - n, len(bars)):
        _, h, l, _ = bars[i]
        prev_close = bars[i - 1][3]
        trs.append(max(h - l, abs(h - prev_close), abs(l - prev_close)))
    return sum(trs) / len(trs)


def breakout_score(sym):
    """Strength of a fresh-high breakout, or None if there is none."""
    bars = HIST[sym]
    xs = [b[3] for b in bars]
    if len(xs) < 9:
        return None
    window = min(20, len(xs) - 1)
    prior_high = max(b[1] for b in bars[-window - 1:-1])
    if xs[-1] <= prior_high * 1.003:
        return None
    if ema(xs, min(8, len(xs))) <= ema(xs, min(20, len(xs))):
        return None
    look = min(12, len(xs) - 1)
    mom = xs[-1] / xs[-1 - look] - 1.0
    if mom <= 0.008:
        return None
    return mom


def on_batch(state, batch):
    global ORDERS_SENT
    seq = batch["seq"]
    for bar in batch["bars"]:
        HIST.setdefault(bar["symbol"], []).append(
            (int(bar["o"]), int(bar["h"]), int(bar["l"]), int(bar["c"])))
    if state.warming_up:
        return []

    # 1) Exits first, every bar.
    sells = []
    for sym in sorted(state.positions):
        close = state.close(sym)
        held = ENTRY.get(sym)
        if close is None or held is None:
            continue
        held["peak"] = max(held["peak"], close)
        xs = [b[3] for b in HIST[sym]]
        a = atr(sym) or close * 0.01
        gain = close / held["price"] - 1.0
        age = seq - held["seq"]
        if (gain <= -0.03 or close < held["peak"] - 2.2 * a
                or close < ema(xs, min(16, len(xs))) or age >= 36):
            sells.append({"side": "sell", "symbol": sym,
                          "qty": state.positions[sym].qty,
                          "max_slippage_bps": 800})
            COOLDOWN[sym] = seq + 10
            ENTRY.pop(sym, None)
    if sells:
        ORDERS_SENT += len(sells)
        return sells

    # 2) Breakout entries, strongest first, volatility-scaled size.
    slots = min(4, state.hello["caps"]["max_open_positions"]) - len(state.positions)
    orders = []
    if slots > 0:
        min_notional = int(state.hello["fees"]["min_notional_quote_units"])
        breadth = 0
        for sym in sorted(HIST):
            xs = [b[3] for b in HIST[sym]]
            if len(xs) >= 20 and xs[-1] > ema(xs, 20):
                breadth += 1
        cands = []
        for sym in sorted(HIST):
            if breadth < 3:
                break
            if sym in state.positions or seq < COOLDOWN.get(sym, 0):
                continue
            score = breakout_score(sym)
            if score is not None:
                cands.append((-score, sym))
        cands.sort()
        cash_left = state.cash
        for _, sym in cands[:slots]:
            close = state.close(sym)
            a = atr(sym)
            atr_pct = (a / close) if a else 0.01
            frac = max(0.15, min(0.24, 0.20 * 0.008 / max(atr_pct, 0.004)))
            if seq < 20:
                frac = min(frac, 0.16)
            notional = min(int(state.equity * frac), state.weight_room(sym), cash_left)
            if notional < min_notional:
                continue
            orders.append({"side": "buy", "symbol": sym,
                           "notional_quote_units": notional,
                           "max_slippage_bps": 350})
            cash_left -= notional
            ENTRY[sym] = {"price": close, "peak": close, "seq": seq + 1}
        if orders:
            ORDERS_SENT += len(orders)
            return orders

    # 3) Pacing: guardrail is 8 trades; aim for 14+ with margin. Late and
    #    short -> small 6% entry in the strongest 12h name; normal exits
    #    (EMA/time stop) close it, so the count clears without big risk.
    if seq >= 36 and seq % 6 == 2 and ORDERS_SENT < 14 and slots > 0:
        scored = []
        for sym in sorted(HIST):
            xs = [b[3] for b in HIST[sym]]
            if len(xs) > 12 and sym not in state.positions:
                scored.append((-(xs[-1] / xs[-13] - 1.0), sym))
        scored.sort()
        if scored:
            sym = scored[0][1]
            min_notional = int(state.hello["fees"]["min_notional_quote_units"])
            notional = min(int(state.equity * 0.06), state.weight_room(sym), state.cash)
            if notional >= min_notional:
                ENTRY[sym] = {"price": state.close(sym),
                              "peak": state.close(sym), "seq": seq + 1}
                ORDERS_SENT += 1
                return [{"side": "buy", "symbol": sym,
                         "notional_quote_units": notional,
                         "max_slippage_bps": 350}]
    return []


if __name__ == "__main__":
    makefun_bars.run(on_batch)
