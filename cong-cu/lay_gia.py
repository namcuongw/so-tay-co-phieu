"""Lấy giá trong phiên của các mã trên trang: MỘT lần hỏi bảng giá Vietcap cho tất cả mã, ghi web/phien.json.
Chạy: python3 lay_gia.py <thư mục web>. In CÓ GIÁ ... (đã ghi file) hoặc BỎ QUA ... (không ghi gì). Không cần cài thêm gói nào."""
import json, sys, time, datetime as dt, urllib.request, os
VN = dt.timezone(dt.timedelta(hours=7)); VC = 'https://trading.vietcap.com.vn'
web = sys.argv[1]; ma = [o['ma'] for o in json.load(open(web + '/tra-cuu.json', encoding='utf8'))['ma']]


def hoi():
    q = urllib.request.Request(VC + '/api/price/symbols/getList', json.dumps({'symbols': ma}).encode(),
                               {'Content-Type': 'application/json', 'Referer': VC + '/', 'Origin': VC, 'User-Agent': 'Mozilla/5.0'})
    for lan in range(3):
        try:
            return json.load(urllib.request.urlopen(q, timeout=20))
        except (OSError, ValueError):
            if lan == 2: raise
            time.sleep(5)


def main():
    nay = dt.datetime.now(VN); ngay = nay.date().isoformat(); gia = {}; lo = 0
    for x in hoi():
        i, m = x.get('listingInfo') or {}, x.get('matchPrice') or {}
        g, tc, tran, san = [int(v or 0) for v in (m.get('matchPrice'), i.get('refPrice'), i.get('ceiling'), i.get('floor'))]
        luc = m.get('receivedTime') or ''
        if m.get('session') in ('ATO', 'ATC'): continue  # giá dự kiến, chưa khớp
        if not g or not luc or not float(m.get('accumulatedVolume') or 0) or i.get('tradingDate') != ngay: continue
        if dt.datetime.fromisoformat(luc.replace('Z', '+00:00')).astimezone(VN).date().isoformat() != ngay: continue
        if not 0 < san <= g <= tran or not san < tc < tran: lo += 1; continue
        gia[i['symbol']] = [g, tc, tran, san]
    if len(gia) < 60 or lo > 5: print(f'BỎ QUA: mới có giá của {len(gia)} mã, {lo} mã giá lạ'); return
    gio = min(nay.strftime('%H:%M'), '15:00')
    s = json.dumps({'ngay': ngay, 'gio': gio, 'gia': gia}, separators=(',', ':'))
    open(web + '/phien.json', 'w').write(s); print(f'CÓ GIÁ {len(gia)} mã lúc {gio} ngày {ngay}, {len(s)} byte')
    if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'], 'a').write('co=1\n')


try: main()
except Exception as e: print('BỎ QUA:', type(e).__name__, str(e)[:150])
