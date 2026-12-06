# Nitin F&O mobile starter

This is a **read-only spot-price starter**, not a completed F&O analytics system.

## iPhone deployment
1. Create a PRIVATE GitHub repository and upload the files from this ZIP at repository root.
2. In Render, create a Python Web Service from that repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT`
5. In Render > Environment add `KITE_API_KEY`, `KITE_API_SECRET`, and a strong `DASHBOARD_PASSWORD`.
6. Deploy and open your Render URL on iPhone Safari.
7. Unlock dashboard, select Zerodha login, and paste the `request_token` from the redirect URL into the dashboard.
8. Select **Connect Zerodha**, then **Refresh prices**.

## Redirect URL
For manual request-token copying, your registered redirect URL can remain your existing localhost callback. Safari may report the page unavailable, but the browser address bar can still contain `request_token`. Never paste the token into chat or a third-party site. For a production system implement a real HTTPS callback, session protection and persistent encrypted token management.

## Security and limitations
- No automatic order placement. No IP whitelist needed for read-only market quotes.
- Tokens live only in the current Streamlit browser session. Session resets require a fresh Zerodha login.
- Quote data requires an active Kite Connect market-data subscription.
- Not yet a live-streaming dashboard. Manual refresh only.
- The NSE symbols must be checked against the current instrument master; unavailable symbols show a warning.
- PCR/OI/strike calculations and historical indicator modules are scaffolding, not wired into the UI.
- Render public URL is protected by a basic password gate, not enterprise-grade authentication. Use a strong unique password and restrict sharing.
