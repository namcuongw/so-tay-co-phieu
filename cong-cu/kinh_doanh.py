"""Chép kết quả kinh doanh các mã có sẵn từ CafeF vào web/kinh-doanh.json (dạng gọn, xem đầu file web/kinh-doanh.js).
Chạy: python3 kinh_doanh.py <thư mục web> [số mã mỗi lần, mặc định 40]. Mỗi lần chỉ hỏi các mã lâu chưa kiểm tra nhất; mã nào lỗi thì giữ số cũ."""
import json, re, sys, time, datetime as dt, concurrent.futures as cf, requests
W = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 40; NAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date()
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0'; T0 = time.time()


def hoi(d):
    for k in range(3):
        try:
            r = S.get('https://cafef.vn/du-lieu/Ajax/PageNew/' + d, timeout=8); r.raise_for_status(); return r.json()
        except (requests.RequestException, ValueError):
            if k == 2: raise
            time.sleep(1 + k)


def so(v):
    try: return float(str(v).replace(',', ''))
    except ValueError: return None


ty = lambda v: None if v is None else round(v / 1e6, 1)
gt = lambda x, *k: next((so(y['Value']) for c in k for y in x['Value'] if y['Code'] == c and so(y['Value']) is not None), None)
quy = lambda j: [x for x in ((j.get('Data') or {}).get('Value') or []) if re.fullmatch(r'Q[1-4]-\d{4}', x['Time'])]


def mot(m):
    f = 'FinanceReport.ashx?Type=%d&Symbol=' + m + f'&TotalRow=%d&EndDate=4-{NAY.year}&ReportType=Q&Sort=DESC'
    Q, T = quy(hoi(f % (1, 9)))[:9], quy(hoi(f % (2, 1)))
    if not Q: raise RuntimeError('không có báo cáo quý')
    C = {x['Code']: x['Value'] for x in hoi('ChiSoTaiChinh.ashx?Symbol=' + m).get('Data') or []}; ec = re.search('Quý .*$', C.get('ThoiGian') or '')
    P = ((hoi(f'GetDataChiSoTaiChinh.ashx?Symbol={m}&TotalRow=5&EndDate={NAY.year}&ReportType=Q&Sort=DESC').get('Data') or {}).get('Value') or [])[:5]
    K = hoi('KeHoachKinhDoanh.ashx?Symbol=' + m).get('Data') or {}

    def tien(n):
        k = re.fullmatch(r'([\d.]+)(?:,(\d+))? tỷ', next((x['Value'] or '' for x in K.get('Values') or [] if x['Name'] == n), '')); return float(k[1].replace('.', '') + '.' + (k[2] or '0')) if k else None
    tt, st = tien('Lợi nhuận trước thuế'), tien('Lợi nhuận sau thuế'); co = {y['Code'] for y in Q[0]['Value']}; T = T[0] if T else None
    return {'x': NAY.isoformat(), 'q': [[x['Time'], x['ReportType'], ty(gt(x, 'DTTBHCCDV', 'TotalIncome', 'ThuPhiBaoHiem')), ty(gt(x, 'TotalProfit')), ty(gt(x, 'NetIncome', 'LNSTTNDN'))] for x in Q],
            't': [T['Time'], ty(gt(T, 'TotalAsset')), ty(gt(T, 'TotalDebt')), ty(gt(T, 'TotalOwnerCapital', 'VonQui'))] if T else None, 'e': so(C.get('EPScoBan')), 'b': so(C.get('GiaTriSoSach')), 'ec': ec[0] if ec else '',
            'pe': [[x['Year'], p] for x in P for p in [gt(x, 'PE')] if p and 0 < p < 100], 'kh': [K['Year'], tt, st] if tt or st else None, 'l': 'nh' if 'TotalIncome' in co else 'bh' if 'ThuPhiBaoHiem' in co else ''}


ds = [o['ma'] for o in json.load(open(W + '/tra-cuu.json', encoding='utf8'))['ma']]
try: cu = json.load(open(W + '/kinh-doanh.json', encoding='utf8'))['ma']
except (OSError, ValueError, KeyError): cu = {}
can = sorted(ds, key=lambda m: cu.get(m, {}).get('x', ''))[:N]; loi = {}; moi = dict(cu)


def lam(m):
    if time.time() - T0 > 150: loi[m] = 'hết giờ'; return
    try: moi[m] = mot(m)
    except Exception as e: loi[m] = type(e).__name__ + ' ' + str(e)[:60]


with cf.ThreadPoolExecutor(2) as ex: list(ex.map(lam, can))
s = '{"ma":{\n' + ',\n'.join(json.dumps(m) + ':' + json.dumps(moi[m], ensure_ascii=False, separators=(',', ':'), allow_nan=False) for m in ds if m in moi) + '\n}}\n'
if len(can) > len(loi): open(W + '/kinh-doanh.json', 'w', encoding='utf8').write(s)
print(f'kinh doanh: hỏi {len(can)} mã, lỗi {loi}, có {sum(m in moi for m in ds)}/{len(ds)} mã, {len(s)} byte, {round(time.time() - T0)} giây')
