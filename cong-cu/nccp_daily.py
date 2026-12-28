"""Tính chỉ báo kỹ thuật, vùng giá và nhận định cho từng mã. Công cụ tham khảo, không phải khuyến nghị đầu tư."""
import os, re, sys, json, html, time, datetime as dt

import requests

import pandas as pd

import numpy as np

VN = dt.timezone(dt.timedelta(hours=7))

UA = {'User-Agent': 'Mozilla/5.0'}

CF = 'https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/'

def get_prices(t, years=2):
    now = dt.datetime.now(VN)
    body = {'timeFrame': 'ONE_DAY', 'symbols': [t], 'to': int(now.timestamp()), 'countBack': int(years * 260) + 30}
    hd = {'Content-Type': 'application/json', 'Referer': 'https://trading.vietcap.com.vn/', 'Origin': 'https://trading.vietcap.com.vn', 'User-Agent': 'Mozilla/5.0'}
    for k in range(3):
        try:
            r = requests.post('https://trading.vietcap.com.vn/api/chart/OHLCChart/gap-chart', json=body, headers=hd, timeout=30); r.raise_for_status(); break
        except requests.RequestException as e:
            if k == 2: raise RuntimeError(f'khong lay duoc gia {t}: {e}')
            time.sleep(3)
    x = r.json(); x = x[0] if isinstance(x, list) else x
    if not x or not x.get('t'): raise RuntimeError(f'khong co du lieu gia {t}')
    df = pd.DataFrame({'date': pd.to_datetime([int(v) for v in x['t']], unit='s', utc=True).tz_convert(VN).date,
                       'open': x['o'], 'high': x['h'], 'low': x['l'], 'close': x['c'], 'volume': x['v']})
    for c in ('open', 'high', 'low', 'close'): df[c] = pd.to_numeric(df[c]).round(0)
    df['date'] = pd.to_datetime(df['date'])
    if now.time() < dt.time(15, 5): df = df[df['date'] < pd.Timestamp(now.date())]
    return df.drop_duplicates('date').sort_values('date').reset_index(drop=True)

def foreign_flow(t, n=60):
    try:
        for k in range(3):
            try: r = requests.get(CF + f'GDKhoiNgoai.ashx?Symbol={t}&PageIndex=1&PageSize={n}', headers=UA, timeout=(10, 15)).json(); break
            except (requests.RequestException, ValueError):
                if k == 2: raise
                time.sleep(3)
        d = pd.DataFrame(r['Data']['Data']); d['date'] = pd.to_datetime(d['Ngay'], dayfirst=True); d['net_bn'] = d['GTDGRong'] / 1e9
        return d[['date', 'net_bn', 'DangSoHuu']].sort_values('date')
    except Exception as e:
        print(f'  ! {t}: khong lay duoc khoi ngoai ({e})'); return None

def prop_flow(t, n=60):
    try:
        r = requests.get(CF + f'GDTuDoanh.ashx?Symbol={t}&PageIndex=1&PageSize={n}', headers=UA, timeout=30).json()
        d = pd.DataFrame(r['Data']['Data']['ListDataTudoanh']); d['date'] = pd.to_datetime(d['Date'], dayfirst=True); d['net_bn'] = (d['GtMua'] - d['GtBan']) / 1e9
        return d[['date', 'net_bn']].sort_values('date')
    except Exception as e:
        print(f'  ! {t}: khong lay duoc tu doanh ({e})'); return None

def indicators(p):
    p = p.copy(); c = p['close']
    for n in (10, 20, 50, 200): p[f'ma{n}'] = c.rolling(n).mean()
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    p['rsi'] = 100 - 100 / (1 + up / dn)
    p['macd'] = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    p['hist'] = p['macd'] - p['macd'].ewm(span=9, adjust=False).mean()
    tr = pd.concat([p['high'] - p['low'], (p['high'] - c.shift()).abs(), (p['low'] - c.shift()).abs()], axis=1).max(axis=1)
    p['atr'] = tr.ewm(alpha=1 / 14, adjust=False).mean(); p['vol20'] = p['volume'].rolling(20).mean()
    return p

def levels(p, look=120, win=5, atr=None):
    q = p.tail(look); hi, lo = q['high'].values, q['low'].values; pts = []
    for i in range(win, len(q) - win):
        if hi[i] == hi[i - win:i + win + 1].max(): pts.append(hi[i])
        if lo[i] == lo[i - win:i + win + 1].min(): pts.append(lo[i])
    pts += [q['high'].max(), q['low'].min(), p['high'].tail(20).max(), p['low'].tail(20).min()]
    pts = sorted(pts); tol = 0.5 * (atr or q['close'].iloc[-1] * 0.02); g = []
    for x in pts:
        if g and x - g[-1][-1] <= tol: g[-1].append(x)
        else: g.append([x])
    lv = [float(np.mean(a)) for a in g]; last = p['close'].iloc[-1]
    return sorted([l for l in lv if l < last], reverse=True)[:2], sorted([l for l in lv if l > last])[:2]

def fm(x, k=0):
    if x is None or (isinstance(x, float) and np.isnan(x)): return '–'
    return f'{x:,.{k}f}'.replace(',', '_').replace('.', ',').replace('_', '.')

def pc(x): return '–' if x is None else f'{x*100:+.1f}%'.replace('.', ',')

def tick(x, up=False):
    if x is None: return None
    st = 10 if x < 10000 else (50 if x < 50000 else 100)
    return float((np.ceil if up else np.floor)(x / st) * st)

def num(x, k=4):
    if x is None: return None
    x = float(x); return None if np.isnan(x) else round(x, k)

def analyse(cfg, vni):
    t = cfg['ma']; p = indicators(get_prices(t)); L = p.iloc[-1]; P = p['close']
    ff, pf = foreign_flow(t), prop_flow(t); sup, res = levels(p, atr=L['atr'])
    ch = lambda n: P.iloc[-1] / P.iloc[-1 - n] - 1
    v = vni['close']; rs20 = ch(20) - (v.iloc[-1] / v.iloc[-21] - 1)
    s1 = sup[0] if sup else float(L['low']); r1 = res[0] if res else float(P.tail(60).max())
    stop = min(s1 - L['atr'], L['close'] * 0.93); rr = (r1 - L['close']) / max(L['close'] - stop, 1)
    f5 = ff['net_bn'].tail(5).sum() if ff is not None else None; f20 = ff['net_bn'].tail(20).sum() if ff is not None else None
    p5 = pf['net_bn'].tail(5).sum() if pf is not None else None; own = ff['DangSoHuu'].iloc[-1] if ff is not None else None
    sig = [('Xu hướng giá', 1 if L['close'] > L['ma20'] > L['ma50'] else (-1 if L['close'] < L['ma20'] < L['ma50'] else 0)),
           ('Động lượng MACD', 1 if L['hist'] > 0 and L['hist'] > p['hist'].iloc[-2] else (-1 if L['hist'] < 0 and L['hist'] < p['hist'].iloc[-2] else 0)),
           ('RSI(14)', -1 if L['rsi'] > 70 else (1 if L['rsi'] < 30 else 0)),
           ('Sức mạnh so với VN-Index 20 phiên', 1 if rs20 > 0.02 else (-1 if rs20 < -0.02 else 0))]
    if f5 is not None: sig.append(('Khối ngoại 5 phiên', 1 if f5 > 0 else -1))
    sig.append(('Khối lượng (phiên tăng/giảm)', (1 if P.iloc[-1] > P.iloc[-2] else -1) if L['volume'] > 1.5 * L['vol20'] else 0))
    score = int(sum(s for _, s in sig)); stance = 'Tích cực' if score >= 2 else ('Tiêu cực' if score <= -2 else 'Trung tính')
    c, m20, m50 = L['close'], L['ma20'], L['ma50']
    trend = 'Tăng (giá > MA20 > MA50)' if c > m20 > m50 else ('Giảm (giá < MA20 < MA50)' if c < m20 < m50 else 'Đi ngang / giằng co')
    d = {'ngay': L['date'].strftime('%Y-%m-%d'), 'ma': t, 'gia': num(c, 0), 'pct_1d': num(ch(1)), 'pct_5d': num(ch(5)), 'pct_20d': num(ch(20)),
         'rs20_vs_vni': num(rs20), 'ma20': num(m20, 0), 'ma50': num(m50, 0), 'ma200': num(L['ma200'], 0), 'rsi14': num(L['rsi'], 1), 'macd_hist': num(L['hist'], 0),
         'atr14': num(L['atr'], 0), 'atr_pct': num(L['atr'] / c), 'kl_vs_tb20': num(L['volume'] / L['vol20'], 2), 'gt_tb20_ty': num((p['close'] * p['volume']).tail(20).mean() / 1e9, 0),
         'khoi_ngoai_5p_ty': num(f5, 2), 'khoi_ngoai_20p_ty': num(f20, 2), 'tu_doanh_5p_ty': num(p5, 2), 'so_huu_nn_pct': num(own, 2),
         'ho_tro_1': num(s1, 0), 'ho_tro_2': num(sup[1], 0) if len(sup) > 1 else None, 'khang_cu_1': num(r1, 0), 'khang_cu_2': num(res[1], 0) if len(res) > 1 else None,
         'diem_tin_hieu': score, 'nhan_dinh': stance, 'cat_lo_tham_khao': num(stop, 0), 'rr': num(rr, 2), 'xu_huong': trend}
    # vung mua tot / muc tieu / cat lo theo vung mua (tham khao)
    a = float(L['atr']); c = float(c)
    z_lo = tick(s1); z_hi = max(z_lo, tick(min(s1 + 0.5 * a, max(c, s1)), up=True))
    stop_z = tick(s1 - a); mid = (z_lo + z_hi) / 2
    t1 = tick(r1); t2 = tick(res[1]) if len(res) > 1 else tick(r1 + 1.5 * a, up=True)
    rr_z = (t1 - mid) / max(mid - stop_z, 1)
    if c < s1: tt = 'Dưới hỗ trợ 1 – chờ giá lấy lại HT1 rồi mới tính'
    elif c <= z_hi: tt = 'Giá đang trong vùng mua tốt'
    elif c >= r1 - 0.5 * a: tt = 'Sát kháng cự – không nên mua đuổi'
    else: tt = 'Trên vùng mua – chờ điều chỉnh về vùng mua'
    if 'Giảm' in trend: tt += '; xu hướng giảm: chỉ mua khi giá đóng cửa lại trên MA20'
    if L['rsi'] > 70: tt += '; RSI quá mua'
    if c < stop_z: kh = f'Đứng ngoài: giá đã thủng mức cắt lỗ của vùng mua ({fm(stop_z)} đ). Người đang nắm giữ tuân thủ cắt lỗ; chờ nền giá mới.'
    elif c < z_lo: kh = f'Giá đang thử hỗ trợ {fm(z_lo)} đ; người đang giữ chú ý mức cắt lỗ {fm(stop_z)} đ.'
    elif c <= z_hi: kh = f'Giá trong vùng hỗ trợ {fm(z_lo)}–{fm(z_hi)} đ (chỉ để tham khảo, không phải tín hiệu mua); người đang giữ: cắt lỗ dưới {fm(stop_z)} đ, chốt lời {fm(t1)}/{fm(t2)} đ.'
    elif c >= r1 - 0.5 * a: kh = f'Giá sát kháng cự {fm(t1)} đ. Người đang giữ cân nhắc chốt lời một phần.'
    else: kh = f'Giá trên vùng hỗ trợ {fm(z_lo)}–{fm(z_hi)} đ ({pc(z_hi / c - 1)} so với giá hiện tại), dưới kháng cự {fm(t1)} đ.'
    if stance == 'Tiêu cực' and c >= stop_z: kh += ' Tín hiệu kỹ thuật tiêu cực.'
    kh += ' Tín hiệu mua: xem danh sách M (Bảng tin).'
    gthl = cfg.get('gia_tri_hop_ly')
    d.update({'vung_mua_tu': z_lo, 'vung_mua_den': z_hi, 'muc_tieu_1': t1, 'muc_tieu_2': t2, 'cat_lo_vung_mua': stop_z,
              'rr_vung_mua': num(rr_z, 2), 'trang_thai': tt, 'ke_hoach': kh, 'gia_tri_hop_ly': float(gthl) if gthl else None,
              'mua_theo_gia_tri_den': tick(0.85 * float(gthl)) if gthl else None})
    since = cfg.get('ngay_gia_cuoi') or '1900-01-01'
    q = p[p['date'] > pd.Timestamp(since)].tail(30)
    d_rows = [[r.date.strftime('%Y-%m-%d'), num(r.close, 0), num(r.ma20, 0), num(r.ma50, 0), d['ho_tro_1'], d['khang_cu_1'], d['cat_lo_tham_khao'], z_lo, z_hi, t2] for r in q.itertuples()]
    alerts = []
    lo, hi = cfg.get('nguong_duoi'), cfg.get('nguong_tren')
    if lo and c <= float(lo): alerts.append(f'Giá {fm(c)} đ đã chạm/xuống dưới ngưỡng dưới {fm(float(lo))} đ')
    if hi and c >= float(hi): alerts.append(f'Giá {fm(c)} đ đã chạm/vượt ngưỡng trên {fm(float(hi))} đ')
    if c < stop: alerts.append(f'Giá {fm(c)} đ dưới mức cắt lỗ tham khảo {fm(stop)} đ')
    if abs(ch(1)) >= 0.065: alerts.append(f'Biến động mạnh trong phiên: {pc(ch(1))}')
    docs, err = [], []
    return d, sig, d_rows, alerts, docs, err
