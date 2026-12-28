"""Lấy giá và tính chỉ báo cho sổ mô phỏng M."""
import os, re, sys, json, time, datetime as dt

import requests, numpy as np, pandas as pd

VN = dt.timezone(dt.timedelta(hours=7))

HD = {'Content-Type': 'application/json', 'Referer': 'https://trading.vietcap.com.vn/', 'Origin': 'https://trading.vietcap.com.vn', 'User-Agent': 'Mozilla/5.0'}

URL = 'https://trading.vietcap.com.vn/api/chart/OHLCChart/gap-chart'

def fetch(t, tf, n):
    luu = f'out/gia/{t}.json'
    if tf == 'ONE_DAY' and os.path.exists(luu):
        x = json.load(open(luu)); return bang([{k: (v[-n:] if isinstance(v, list) else v) for k, v in x[0].items()}], t, tf)
    body = {'timeFrame': tf, 'symbols': [t], 'to': int(dt.datetime.now(VN).timestamp()), 'countBack': n}
    for k in range(3):
        try:
            r = requests.post(URL, json=body, headers=HD, timeout=30); r.raise_for_status(); break
        except requests.RequestException as e:
            if k == 2: raise RuntimeError(f'khong lay duoc {tf} {t}: {e}')
            time.sleep(3)
    return bang(r.json(), t, tf)

def bang(x, t, tf):
    x = x[0] if isinstance(x, list) else x
    if not x or not x.get('t'): raise RuntimeError(f'khong co du lieu {tf} {t}')
    df = pd.DataFrame({'ts': pd.to_datetime([int(v) for v in x['t']], unit='s', utc=True).tz_convert(VN), 'open': x['o'], 'high': x['h'], 'low': x['l'], 'close': x['c'], 'volume': x['v']})
    for c in ('open', 'high', 'low', 'close'): df[c] = pd.to_numeric(df[c]).round(0)
    return df

def indicators(p):
    p = p.copy(); c = p['close']
    for n in (20, 50, 200): p[f'ma{n}'] = c.rolling(n).mean()
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1/14, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    p['rsi'] = 100 - 100 / (1 + up / dn)
    tr = pd.concat([p['high'] - p['low'], (p['high'] - c.shift()).abs(), (p['low'] - c.shift()).abs()], axis=1).max(axis=1)
    p['atr'] = tr.ewm(alpha=1/14, adjust=False).mean(); p['vol20'] = p['volume'].rolling(20).mean()
    return p

def fm(x, k=0):
    if x is None or (isinstance(x, float) and np.isnan(x)): return '–'
    return f'{x:,.{k}f}'.replace(',', '_').replace('.', ',').replace('_', '.')

def tick(x, up=False):
    st = 10 if x < 10000 else (50 if x < 50000 else 100)
    return float((np.ceil if up else np.floor)(x / st) * st)
