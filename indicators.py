import pandas as pd

def calculate(candles):
    if len(candles)<35: return None
    d=pd.DataFrame(candles)
    close=d['close'].astype(float); high=d['high'].astype(float); low=d['low'].astype(float)
    ema9=close.ewm(span=9,adjust=False).mean().iloc[-1]
    ema21=close.ewm(span=21,adjust=False).mean().iloc[-1]
    diff=close.diff(); up=diff.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()
    down=(-diff.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
    rsi=100-100/(1+up/(down.replace(0,float('nan'))))
    tr=pd.concat([high-low,(high-close.shift()).abs(),(low-close.shift()).abs()],axis=1).max(axis=1)
    atr=tr.ewm(alpha=1/14,adjust=False).mean().iloc[-1]
    return dict(ema9=float(ema9),ema21=float(ema21),rsi=float(rsi.iloc[-1]),atr=float(atr))
