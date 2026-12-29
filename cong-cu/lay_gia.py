"""Lấy giá trong phiên của các mã trên trang: MỘT lần hỏi bảng giá Vietcap cho tất cả mã, ghi web/phien.json.
Chạy: python3 lay_gia.py <thư mục web>. In CÓ GIÁ ... (đã ghi file) hoặc BỎ QUA ... (không ghi gì). Không cần cài thêm gói nào."""
import json, sys, time, datetime as dt, urllib.request, os
VN = dt.timezone(dt.timedelta(hours=7)); VC = 'https://trading.vietcap.com.vn'
web = sys.argv[1]; ma = [o['ma'] for o in json.load(open(web + '/tra-cuu.json', encoding='utf8'))['ma']]


def hoi(duong, ds):
    q = urllib.request.Request(VC + '/api/price/' + duong + '/getList', json.dumps({'symbols': ds}).encode(),
                               {'Content-Type': 'application/json', 'Referer': VC + '/', 'Origin': VC, 'User-Agent': 'Mozilla/5.0'})
    for lan in range(3):  # nguồn từ chối thì không thử dồn, lượt sau lấy lại
        try:
            return json.load(urllib.request.urlopen(q, timeout=20))
        except (OSError, ValueError) as e:
            print('lần', lan + 1, duong, e, (e.read(200) if hasattr(e, 'read') else b'').decode('utf8', 'replace'), {k: v[:60] for k, v in (getattr(e, 'headers', None) or {}).items() if k.lower() in ('server', 'via', 'cf-ray', 'retry-after', 'content-type', 'x-cache')})
            if lan == 2: raise
            time.sleep(3 * (lan + 1))


def chi_so(ngay):
    try:
        L = {x['symbol']: x for x in hoi('marketIndex', ['VNINDEX', 'VN30', 'HNXUpcomIndex'])}
    except Exception:
        return {}
    ra = {}
    for k, ten in (('VNINDEX', 'VN-Index'), ('VN30', 'VN30'), ('HNXUpcomIndex', 'UPCoM')):
        x = L.get(k) or {}; g, t = float(x.get('price') or 0), float(x.get('refPrice') or 0)
        if g and t and abs(g / t - 1) < .2 and str(x.get('time', ''))[:10] == ngay:  # giờ UTC, trong phiên trùng ngày Việt Nam
            ra[ten] = [round(g, 2), round(g - t, 2), round(g / t - 1, 5), int(x.get('totalStockIncrease') or 0), int(x.get('totalStockDecline') or 0), round(float(x.get('totalValue') or 0) / 1000)]
    return ra


def main():
    nay = dt.datetime.now(VN); ngay = nay.date().isoformat(); gia = {}; lo = 0
    for x in hoi('symbols', ma):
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
    s = json.dumps({'ngay': ngay, 'gio': gio, 'chi_so': chi_so(ngay), 'gia': gia}, ensure_ascii=False, separators=(',', ':'))
    open(web + '/phien.json', 'w', encoding='utf8').write(s); print(f'CÓ GIÁ {len(gia)} mã lúc {gio} ngày {ngay}, {len(s)} byte')
    if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'], 'a').write('co=1\n')


def giu_gia_cu():
    """Lấy hụt thì chép lại phien.json đang có trên trang, để lần đưa lên này không làm mất giá trong phiên."""
    try:
        s = urllib.request.urlopen('https://namcuongw.github.io/so-tay-co-phieu/phien.json?t=%d' % time.time(), timeout=15).read().decode('utf8'); j = json.loads(s)
        if j['ngay'] == dt.datetime.now(VN).date().isoformat() and len(j['gia']) >= 60:
            open(web + '/phien.json', 'w', encoding='utf8').write(s); print('giữ giá đang có trên trang, lúc', j['gio'])
    except Exception as e: print('không có giá cũ để giữ:', type(e).__name__)


try: main()
except Exception as e: print('BỎ QUA:', type(e).__name__, str(e)[:150])
if not os.path.exists(web + '/phien.json'): giu_gia_cu()
