# tin_hieu_m.py - tin hieu mua "phuong an M" + so giao dich GIAY (khong dung tien that). Cong cu tham khao, KHONG phai khuyen nghi dau tu.
# Quy tac (da kiem tra 2 nam): VN-Index tren MA50; ma co MA20 > MA50, gia dong cua tren MA50; trong phien gia cham MA20 (thap nhat <= MA20 <= dong cua); RSI 40-60.
# Mua o gia mo cua phien sau (bo neu mo cua cao hon dong cua tin hieu > 3%). Cat lo = gia mua - 1,5 ATR. Tu T+2: ban khi cham cat lo,
# hoac khi gia dong cua duoi MA20 (ban o gia mo cua phien sau), toi da 30 phien. So giay tinh lai tu dau moi lan chay (tu BAT_DAU).
# Ra: out/giay_m.json (bang so giay, co tieu de), out/giay_m_tong.json (tong hop, co tieu de), out/giay_m.md
# De xuat (10/12/2026): ung vien tiem nang = xu huong tang (gia > MA50, MA20 > MA50), gia cach MA20 <= 3%, RSI 40-65; KHONG loc VN-Index, KHONG xet tien mat.
import os, json, datetime as dt, concurrent.futures as cf
import pandas as pd
import nccp_core as m

BAT_DAU = '2026-11-12'      # ngay tin hieu dau tien duoc ghi so
PHI = 0.004                 # phi mua/ban + thue ~0,4% moi lenh khu hoi
N_MAX = 30
U = ("BSR VHM SHB VRE VCG HPG SSI VND VIX HCM VCI MBB VPB STB TPB HDB LPB MSB OCB ACB TCB CTG DIG DXG CEO GEX KBC PVD PVS HAG "
     "NVL PDR KDH DGC FPT MWG PNJ GAS NLG HSG NKG CII PC1 REE GMD VHC POW PVT DPM DCM").split()

def bars(t):
    df = m.fetch(t, 'ONE_DAY', 200); df['date'] = df['ts'].dt.strftime('%Y-%m-%d')
    now = dt.datetime.now(m.VN)
    if now.hour < 15: df = df[df['date'] < now.strftime('%Y-%m-%d')]   # phien hom nay chi dung khi da dong cua
    df = df.drop_duplicates('date').sort_values('date').reset_index(drop=True)
    return m.indicators(df)

def ung_vien(t, d):
    i = len(d) - 1; c, a, m20, m50, r = float(d['close'][i]), float(d['atr'][i]), float(d['ma20'][i]), float(d['ma50'][i]), float(d['rsi'][i])
    if not (c > m50 and m20 > m50 and abs(c / m20 - 1) <= 0.03 and 40 <= r <= 65): return None
    lo = m.tick(min(c, m20)); hi = m.tick(max(c, m20), up=True); stop = m.tick(lo - 1.5 * a)
    t1 = m.tick(hi + 2 * (hi - stop), up=True)
    return [t, d['date'][i], c, round(m20), f'{m.fm(lo)} – {m.fm(hi)}', stop, t1, round(r, 1), round(abs(c / m20 - 1), 4)]

def so_giay(t, d, vni_up):
    out = []; i = d.index[d['date'] >= BAT_DAU]
    if not len(i): return out
    i = int(i[0]); n = len(d)
    while i < n:
        c, a, date = d['close'][i], d['atr'][i], d['date'][i]
        ok = (vni_up.get(date, False) and c > d['ma50'][i] and d['ma20'][i] > d['ma50'][i]
              and d['low'][i] <= d['ma20'][i] <= c and 40 <= d['rsi'][i] <= 60)
        if not ok: i += 1; continue
        lot = int(round(c * 100))
        if i + 1 >= n:
            out.append([t, date, 'CHỜ MUA', '', '', m.tick(c - 1.5 * a), c, '', '', f'mua thử ở giá mở cửa phiên tới (bỏ nếu mở cửa > {m.fm(c * 1.03)} đ)', 0, lot]); break
        j = i + 1; e = float(d['open'][j]); stop = m.tick(e - 1.5 * a)
        if e > c * 1.03:
            out.append([t, date, 'BỎ', d['date'][j], '', '', e, '', '', 'mở cửa tăng quá 3% so với giá tín hiệu', 0, lot]); i = j; continue
        sold = None
        for k in range(j + 2, min(j + 2 + N_MAX, n)):
            o, l = d['open'][k], d['low'][k]
            if o <= stop: sold = (k, o, 'mở cửa dưới cắt lỗ'); break
            if l <= stop: sold = (k, stop, 'chạm cắt lỗ'); break
            if d['close'][k] < d['ma20'][k]:
                sold = (k + 1, d['open'][k + 1], 'đóng cửa dưới MA20') if k + 1 < n else ('next', None, 'đóng cửa dưới MA20 – bán ở giá mở cửa phiên tới'); break
        if sold is None and j + 2 + N_MAX <= n: k = j + 1 + N_MAX; sold = (k, d['close'][k], f'hết {N_MAX} phiên')
        if sold is None or sold[0] == 'next':
            last = float(d['close'][n - 1]); sell_from = d['date'][j + 2] if j + 2 < n else 'T+2'
            note = sold[2] if sold else f'cắt lỗ {m.fm(stop)} đ; bán khi đóng cửa dưới MA20 ({m.fm(d["ma20"][n - 1])} đ); bán được từ {sell_from}'
            out.append([t, date, 'SẼ BÁN' if sold else 'ĐANG GIỮ', d['date'][j], e, stop, last, round(last / e - 1 - PHI, 4), '', note, n - 1 - j, lot]); break
        k, px, why = sold
        out.append([t, date, 'ĐÃ BÁN', d['date'][j], e, stop, float(px), round(px / e - 1 - PHI, 4), d['date'][k], why, k - j, lot]); i = k
    return out

if __name__ == '__main__':
    now = dt.datetime.now(m.VN).strftime('%Y-%m-%d %H:%M')
    v = bars('VNINDEX'); vni_up = dict(zip(v['date'], v['close'] > v['ma50'])); today = v['date'].iloc[-1]
    rows, errs = [], []
    uv = []
    def go(t):
        try:
            d = bars(t); return so_giay(t, d, vni_up), ung_vien(t, d), None
        except Exception as e: return [], None, f'{t}: {e}'
    with cf.ThreadPoolExecutor(6) as ex:
        for r, u, e in ex.map(go, U):
            rows += r
            if u: uv.append(u)
            if e: errs.append(e)
    uv.sort(key=lambda u: u[8])   # gan MA20 nhat truoc
    rows.sort(key=lambda r: ({'CHỜ MUA': 0, 'SẼ BÁN': 1, 'ĐANG GIỮ': 2, 'ĐÃ BÁN': 3, 'BỎ': 4}[r[2]], r[1]), reverse=False)
    head = ['Mã', 'Ngày tín hiệu', 'Trạng thái', 'Ngày mua', 'Giá mua', 'Cắt lỗ', 'Giá hiện tại / giá bán', 'Lãi/lỗ (sau phí)', 'Ngày bán', 'Ghi chú', 'Số phiên', 'Giá 1 lô (đ)']
    done = [r for r in rows if r[2] == 'ĐÃ BÁN']; win = [r for r in done if r[7] > 0]; hold = [r for r in rows if r[2] in ('ĐANG GIỮ', 'SẼ BÁN')]
    tong = [['Chỉ số', 'Giá trị'], ['Lệnh giấy đã đóng', len(done)], ['Thắng', len(win)], ['Tỷ lệ thắng', round(len(win) / len(done), 4) if done else ''],
            ['Lãi/lỗ TB mỗi lệnh (sau phí)', round(sum(r[7] for r in done) / len(done), 4) if done else ''], ['Đang giữ (giấy)', len(hold)],
            ['Lãi/lỗ tạm tính TB lệnh đang giữ', round(sum(r[7] for r in hold) / len(hold), 4) if hold else ''],
            ['Tín hiệu mới chờ mua', sum(r[2] == 'CHỜ MUA' for r in rows)], ['VN-Index trên MA50', 'Có' if vni_up.get(today) else 'Không – không mở lệnh mới'],
            ['Bắt đầu ghi sổ', BAT_DAU], ['Cập nhật', now]]
    os.makedirs('out', exist_ok=True)
    json.dump([head] + rows[:150], open('out/giay_m.json', 'w', encoding='utf-8'), ensure_ascii=False, default=float)
    json.dump(tong, open('out/giay_m_tong.json', 'w', encoding='utf-8'), ensure_ascii=False, default=float)
    json.dump([['Mã', 'Ngày', 'Giá đóng cửa', 'MA20', 'Vùng mua', 'Cắt lỗ', 'Chốt lời 1', 'RSI14', 'Cách MA20']] + uv, open('out/ung_vien.json', 'w', encoding='utf-8'), ensure_ascii=False, default=float)
    new = [r for r in rows if r[2] == 'CHỜ MUA']; sell = [r for r in rows if r[2] == 'SẼ BÁN']
    md = [f'Tín hiệu M (giấy) {now}: VN-Index {"trên" if vni_up.get(today) else "dưới"} MA50']
    if uv: md.append('ĐỀ XUẤT mã tiềm năng' + ('' if vni_up.get(today) else ' (thị trường chung dưới MA50 – rủi ro cao hơn)') + ': ' + '; '.join(f'{u[0]} {m.fm(u[2])} (vùng mua {u[4]}, cắt lỗ {m.fm(u[5])}, chốt lời {m.fm(u[6])})' for u in uv[:5]))
    else: md.append('ĐỀ XUẤT mã tiềm năng: chưa có mã nào đạt điều kiện.')
    md += [f'MUA THỬ phiên tới: ' + ', '.join(f'{r[0]} ~{m.fm(r[6])} (1 lô ≈ {m.fm(r[11] / 1e6, 2)} tr, cắt lỗ ~{m.fm(r[5])})' for r in new)] if new else ['Không có tín hiệu mua mới.']
    if sell: md.append('BÁN (giấy) phiên tới: ' + ', '.join(r[0] for r in sell))
    md.append(f'Sổ giấy: {len(done)} lệnh đã đóng' + (f', thắng {len(win)}/{len(done)}, TB {sum(r[7] for r in done) / len(done) * 100:+.1f}%' if done else '') + f'; đang giữ {len(hold)}.')
    if errs: md.append('Lỗi dữ liệu: ' + '; '.join(errs))
    open('out/giay_m.md', 'w', encoding='utf-8').write('\n'.join(md)); print('\n'.join(md)); print(len(rows), 'dong')
