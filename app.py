import os
from datetime import date, datetime, timedelta
import pandas as pd
import streamlit as st
from stocks import STOCKS
from indicators import calculate
from options import near_atm_pcr
from zerodha_api import client, login_url, exchange_request_token

st.set_page_config(page_title='Nitin F&O',page_icon='📈',layout='wide')
st.title('Nitin | NSE F&O')
st.caption('Read-only dashboard • Quotes refresh on demand • No orders placed')
pwd=os.environ.get('DASHBOARD_PASSWORD')
if not pwd:
    st.error('Set DASHBOARD_PASSWORD in Render Environment.'); st.stop()
if not st.session_state.get('authorized'):
    entered=st.text_input('Dashboard password',type='password')
    if st.button('Unlock') and entered==pwd:
        st.session_state.authorized=True; st.rerun()
    st.stop()
if not os.environ.get('KITE_API_KEY') or not os.environ.get('KITE_API_SECRET'):
    st.error('Set KITE_API_KEY and KITE_API_SECRET in Render Environment.');st.stop()
if 'access_token' not in st.session_state:
    st.markdown(f'[1. Log in to Zerodha]({login_url()})')
    st.info('Copy only request_token from Zerodha redirect URL. Never share it.')
    token=st.text_input('2. Paste request_token',type='password')
    if st.button('Connect Zerodha') and token:
        try:
            st.session_state.access_token=exchange_request_token(token.strip());st.rerun()
        except Exception:
            st.error('Authentication failed. Try a fresh request token.')
    st.stop()

kite=client();kite.set_access_token(st.session_state.access_token)
if st.button('Refresh market data'):
    st.cache_data.clear();st.rerun()

@st.cache_data(ttl=300,show_spinner=False)
def instruments(token,exchange):
    k=client();k.set_access_token(token)
    return k.instruments(exchange)

@st.cache_data(ttl=30,show_spinner=False)
def quotes(token,keys):
    k=client();k.set_access_token(token)
    return k.quote(list(keys)) if keys else {}

@st.cache_data(ttl=300,show_spinner=False)
def candles(token,instrument_token,interval,days):
    k=client();k.set_access_token(token)
    end=datetime.now();start=end-timedelta(days=days)
    return k.historical_data(instrument_token,start,end,interval)

try:
    nse=instruments(st.session_state.access_token,'NSE')
    nfo=instruments(st.session_state.access_token,'NFO')
except Exception:
    st.error('Could not retrieve instrument lists. Check session, subscription and network.');st.stop()

nse_by_symbol={x['tradingsymbol']:x for x in nse if x.get('segment')=='NSE'}
nfo_by_name={}
for item in nfo:
    nfo_by_name.setdefault(item.get('name',''),[]).append(item)

spot_keys=tuple('NSE:'+s for _,s in STOCKS if s in nse_by_symbol)
try:
    spot=quotes(st.session_state.access_token,spot_keys)
except Exception:
    st.error('Market quote request failed. Session may have expired.');st.stop()

rows=[]
for name,symbol in STOCKS:
    q=spot.get('NSE:'+symbol,{})
    ltp=q.get('last_price'); close=(q.get('ohlc') or {}).get('close')
    fno=any(x.get('instrument_type')=='FUT' for x in nfo_by_name.get(symbol,[]))
    rows.append({'Stock':name,'Symbol':symbol,'LTP ₹':ltp,
                 'Change %':round(100*(ltp/close-1),2) if ltp is not None and close else None,
                 'F&O': 'YES' if fno else 'NO / CHECK',
                 'Intraday':'WAIT','Swing':'WAIT'})

t1,t2,t3,t4=st.tabs(['📊 Overview','🟢 Intraday','🔵 Swing','📈 Options'])
with t1:
    st.subheader('28-stock overview')
    st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
    st.caption('Signals show WAIT in the overview until per-stock indicators and option data are evaluated. No fabricated recommendations.')

selected=st.selectbox('Choose stock for detailed analysis',[s for _,s in STOCKS],format_func=lambda s:next((n+' ('+s+')' for n,x in STOCKS if x==s),s))
q=spot.get('NSE:'+selected,{})
ltp=q.get('last_price')
item=nse_by_symbol.get(selected)

def get_ind(interval,days):
    if not item: return None
    try:return calculate(candles(st.session_state.access_token,item['instrument_token'],interval,days))
    except Exception:return None

def signal(ind,pcr,bull,bear):
    if not ind or pcr is None or pd.isna(ind['rsi']) or not ltp:return 'WAIT'
    if ind['ema9']>ind['ema21'] and ind['rsi']>=bull and pcr>=1.05:return 'BUY'
    if ind['ema9']<ind['ema21'] and ind['rsi']<=bear and pcr<=0.95:return 'SELL'
    return 'HOLD'

contracts=nfo_by_name.get(selected,[])
today=date.today()
opts=[x for x in contracts if x.get('instrument_type') in ('CE','PE') and x.get('expiry') and x['expiry']>=today]
expiry=min((x['expiry'] for x in opts),default=None)
opt_for_exp=[x for x in opts if x['expiry']==expiry]
strikes=sorted({float(x['strike']) for x in opt_for_exp})
atm=min(strikes,key=lambda strike:abs(strike-ltp)) if strikes and ltp else None
if atm is not None:
    idx=strikes.index(atm); nearby=set(strikes[max(0,idx-2):idx+3]); opt_for_exp=[x for x in opt_for_exp if float(x['strike']) in nearby]
futs=[x for x in contracts if x.get('instrument_type')=='FUT' and x.get('expiry') and x['expiry']>=today]
fut=min(futs,key=lambda x:x['expiry']) if futs else None
keys=tuple('NFO:'+x['tradingsymbol'] for x in opt_for_exp+([fut] if fut else []))
try:nfo_quotes=quotes(st.session_state.access_token,keys)
except Exception:nfo_quotes={}
enriched=[]
for x in opt_for_exp:
    y=dict(x); y['oi']=nfo_quotes.get('NFO:'+x['tradingsymbol'],{}).get('oi');enriched.append(y)
analysis=near_atm_pcr(enriched,ltp,expiry) if expiry and ltp and enriched else None
pcr=analysis['pcr'] if analysis else None
fut_oi=nfo_quotes.get('NFO:'+fut['tradingsymbol'],{}).get('oi') if fut else None

def levels(ind,side,mult,targets):
    if not ind or not ltp or side not in ('BUY','SELL'):return ('—','—','—','—')
    direction=1 if side=='BUY' else -1
    atr=ind['atr']
    return tuple(round(x,2) for x in (ltp,ltp-direction*mult*atr,ltp+direction*targets[0]*atr,ltp+direction*targets[1]*atr))

def show_trade(interval,days,bull,bear,stop,t1m,t2m):
    ind=get_ind(interval,days)
    side=signal(ind,pcr,bull,bear)
    st.metric('Indicative signal',side)
    st.caption('BUY/SELL requires EMA, RSI, and near-ATM PCR confirmation. WAIT means missing data; HOLD means no new signal.')
    if not ind:
        st.warning('Historical candles or indicators unavailable.');return
    st.write({'EMA 9':round(ind['ema9'],2),'EMA 21':round(ind['ema21'],2),'RSI 14':round(ind['rsi'],2),'ATR 14':round(ind['atr'],2),'PCR':round(pcr,3) if pcr is not None else 'Unavailable'})
    entry,sl,t1,t2=levels(ind,side,stop,(t1m,t2m))
    st.dataframe(pd.DataFrame([{'Direction':side,'Entry ₹':entry,'Stop ₹':sl,'Target 1 ₹':t1,'Target 2 ₹':t2}]),hide_index=True,use_container_width=True)
    st.caption('Levels refer to underlying spot, not option premiums. Not automatic orders or personalized investment advice.')

with t2:
    st.subheader('Intraday • 5-minute indicators')
    show_trade('5minute',12,55,45,1.5,2,3)
with t3:
    st.subheader('Swing • daily indicators')
    show_trade('day',120,52,48,2,3,5)
with t4:
    st.subheader('Near-ATM options and futures')
    st.write({'F&O futures available':bool(fut),'Expiry':str(expiry) if expiry else 'Unavailable',
              'ATM strike':atm if atm is not None else 'Unavailable',
              'PCR (ATM ±2 listed strikes)':round(pcr,3) if pcr is not None else 'Unavailable',
              'Futures OI':fut_oi if fut_oi is not None else 'Unavailable'})
    option_rows=[]
    for x in opt_for_exp:
        z=nfo_quotes.get('NFO:'+x['tradingsymbol'],{})
        option_rows.append({'Strike':x['strike'],'Type':x['instrument_type'],'LTP ₹':z.get('last_price'),'OI':z.get('oi'),'Lot':x.get('lot_size'),'Symbol':x['tradingsymbol']})
    if option_rows:st.dataframe(pd.DataFrame(option_rows),hide_index=True,use_container_width=True)
    else:st.warning('No active option contracts identified for this symbol.')
    st.caption('PCR is calculated from selected near-ATM strikes, not the entire option chain. Futures OI change requires a stored previous baseline and is not yet supported.')
st.divider()
st.caption('Read-only • No order execution • Data refreshes on button press / cache expiry; not tick-by-tick streaming.')
if st.button('Disconnect Zerodha'):
    st.session_state.pop('access_token',None);st.rerun()
