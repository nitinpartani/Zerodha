# Nitin F&O - 4-tab iPhone dashboard

## Replace existing GitHub files
Upload/replace `app.py`, `stocks.py`, `indicators.py`, `options.py`, `zerodha_api.py`, `requirements.txt` in the repository root. Render should redeploy on commit.

## Render settings
Build: `pip install -r requirements.txt`
Start: `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT`
Environment variables: `KITE_API_KEY`, `KITE_API_SECRET`, `DASHBOARD_PASSWORD` (secrets, never committed).

## Login
Unlock with dashboard password. Follow Zerodha login URL, copy `request_token` from redirect URL, paste in dashboard and connect. Tokens expire and must be renewed. Do not share tokens.

## Scope and cautions
- Overview: spot LTP/change and F&O futures contract eligibility for 28 requested symbols. Overview signals stay WAIT; detailed signals appear per selected stock.
- Intraday: 5-minute EMA9/21, RSI14, ATR14 and near-ATM PCR gating.
- Swing: daily indicators and PCR gating. Daily candles may be in progress.
- Options: nearest expiry, ATM +/- 2 listed strikes, CE/PE LTP and OI, nearest futures OI.
- Futures OI change is not implemented because a prior-session baseline is needed.
- Quote refresh is manual; caching is used to avoid excessive API calls. Not WebSocket streaming.
- Some requested equities may lack active NSE F&O contracts. No fabricated values.
- Spot-based ATR stop/targets are not option-premium stop/targets.
- This is not a trading recommendation and never places orders.
- Protect the Render URL and password. The simple password gate is not production-grade authentication.
