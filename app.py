import os
from datetime import datetime
import pandas as pd
import streamlit as st
from stocks import STOCKS
from zerodha_api import login_url,exchange_request_token,spot_quotes

st.set_page_config(page_title='Nitin F&O',layout='wide',page_icon='📈')
st.title('Nitin | NSE F&O Watchlist')
st.caption('Read-only monitoring. This starter app shows NSE spot prices; F&O analytics are not connected yet.')

# Password gate: set DASHBOARD_PASSWORD as a Render secret; never commit the password.
password=os.environ.get('DASHBOARD_PASSWORD')
if not password:
    st.error('Set DASHBOARD_PASSWORD in hosting environment before using this app.')
    st.stop()
if not st.session_state.get('authorized'):
    entered=st.text_input('Dashboard password',type='password')
    if st.button('Unlock') and entered==password:
        st.session_state.authorized=True
        st.rerun()
    st.stop()

if not os.environ.get('KITE_API_KEY') or not os.environ.get('KITE_API_SECRET'):
    st.error('Kite API credentials are not configured in Render Environment.')
    st.stop()

# Manual redirect token entry avoids storing access tokens on the cloud disk.
if 'access_token' not in st.session_state:
    st.markdown(f'[1. Login to Zerodha]({login_url()})')
    st.info('After Zerodha redirects, copy request_token from the address bar. Do not share it.')
    request=st.text_input('2. Paste request_token',type='password')
    if st.button('Connect Zerodha') and request:
        try:
            st.session_state.access_token=exchange_request_token(request.strip())
            st.rerun()
        except Exception as e:
            st.error('Login failed. Check that the request token is fresh and your redirect URL is configured.')
    st.stop()

if st.button('Refresh prices'):
    st.rerun()
try:
    quotes=spot_quotes(st.session_state.access_token,[symbol for _,symbol in STOCKS])
    rows=[]
    for name,symbol in STOCKS:
        q=quotes.get('NSE:'+symbol)
        if not q:
            rows.append({'Stock':name,'Symbol':symbol,'LTP (₹)':None,'Change %':None,'Status':'Unavailable / check symbol'})
            continue
        ltp=q.get('last_price'); close=(q.get('ohlc') or {}).get('close')
        rows.append({'Stock':name,'Symbol':symbol,'LTP (₹)':ltp,'Change %':round((ltp/close-1)*100,2) if ltp is not None and close else None,'Status':'Quote received'})
    st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
    st.caption('Retrieved '+datetime.now().strftime('%Y-%m-%d %H:%M:%S')+' server time. Quotes may be delayed/stale outside market hours. Refresh manually.')
    st.warning('PCR, OI, options, RSI, EMA, ATR, BUY/SELL and targets are NOT yet implemented. Do not trade on missing values.')
except Exception:
    st.error('Could not fetch prices. Your access token may have expired; restart your session and log in again.')
if st.button('Disconnect'):
    st.session_state.pop('access_token',None)
    st.rerun()
