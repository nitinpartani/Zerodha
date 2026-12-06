import os
from kiteconnect import KiteConnect

def client():
    key=os.environ.get('KITE_API_KEY','')
    if not key: raise RuntimeError('KITE_API_KEY not configured')
    return KiteConnect(api_key=key)

def login_url(): return client().login_url()

def exchange_request_token(token):
    secret=os.environ.get('KITE_API_SECRET','')
    if not secret: raise RuntimeError('KITE_API_SECRET not configured')
    return client().generate_session(token,api_secret=secret)['access_token']

def spot_quotes(access_token,symbols):
    k=client(); k.set_access_token(access_token)
    return k.quote(['NSE:'+s for s in symbols])
