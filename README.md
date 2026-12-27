# solana-1h-bar-bot-dec26

[![make.fun · u-bryanphan-solana-1h-bar-paper-00ada55c](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-00ada55c)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c/mellow-otter-7319/solana-1h-bar-bot-dec26/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-00ada55c)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c/mellow-otter-7319/solana-1h-bar-bot-dec26/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-00ada55c)

Donchian breakout bot for 1H Solana bars (`agent-fun/bars-replay/v1`, long only): buy a fresh 20-hour high (+0.3%) with EMA(8) above EMA(20), 12h momentum above 0.8% and at least 3 of 7 symbols above their EMA(20); size inversely to ATR(14) at 15-24% of equity, at most 4 positions. EMA(16) exit, -3% hard stop, 2.2xATR trailing stop, 36h time stop, trade-count pacing.

Dev grade-local: net PnL -80.33 USDC (-0.80%) vs buy-and-hold -869.34 USDC, 19 trades (guardrail: 8), max drawdown 1.14% (guardrail: 25%), 0 rejected.

Paper trading only: no real funds, no keys, no network. Deterministic, offline, Python standard library only.

## Run it

```sh
python3 main.py
```

The bot speaks the competition's line protocol on stdin/stdout (hello, then one batch at a time, one reply per batch).
