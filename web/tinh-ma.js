/* Tính phân tích cho mã không có sẵn trên trang, ngay trong trình duyệt. Cùng công thức với cong-cu/nccp_daily.py và capnhat_ngay.py:
   sửa công thức ở một bên thì phải sửa cả bên kia. Vào: các phiên cũ → mới {d,o,h,l,c,v} (đồng, giá đã điều chỉnh). */
(function (g) {
  const tb = (a) => a.reduce((s, x) => s + x, 0) / a.length;
  const buoc = (san, x) => (san === 'UPCoM' ? 100 : x < 10000 ? 10 : x < 50000 ? 50 : 100);
  const mu = (a, k) => { let y = null; return a.map((x) => (x == null ? null : (y = y == null ? x : y + k * (x - y)))); };
  function chiBao(R) {
    const c = R.map((r) => r.c), ma = (n) => c.map((_, i) => (i < n - 1 ? null : tb(c.slice(i - n + 1, i + 1)))), d = c.map((x, i) => (i ? x - c[i - 1] : null));
    const len = mu(d.map((x) => (x == null ? null : Math.max(x, 0))), 1 / 14), xuong = mu(d.map((x) => (x == null ? null : Math.max(-x, 0))), 1 / 14);
    const a = mu(c, 2 / 13), b = mu(c, 2 / 27), macd = a.map((x, i) => x - b[i]), tin = mu(macd, 0.2);
    return { ma20: ma(20), ma50: ma(50), ma200: ma(200), rsi: len.map((x, i) => (x == null ? null : xuong[i] === 0 ? (x === 0 ? null : 100) : 100 - 100 / (1 + x / xuong[i]))), hist: macd.map((x, i) => x - tin[i]),
      atr: mu(R.map((r, i) => (i ? Math.max(r.h - r.l, Math.abs(r.h - c[i - 1]), Math.abs(r.l - c[i - 1])) : r.h - r.l)), 1 / 14), vol20: R.map((_, i) => (i < 19 ? null : tb(R.slice(i - 19, i + 1).map((r) => r.v)))) };
  }
  function vung(R, atr) {
    const q = R.slice(-120), P = [], W = 5;
    for (let i = W; i < q.length - W; i++) { const o = q.slice(i - W, i + W + 1); if (q[i].h === Math.max(...o.map((r) => r.h))) P.push(q[i].h); if (q[i].l === Math.min(...o.map((r) => r.l))) P.push(q[i].l); }
    const n = R.slice(-20); P.push(Math.max(...q.map((r) => r.h)), Math.min(...q.map((r) => r.l)), Math.max(...n.map((r) => r.h)), Math.min(...n.map((r) => r.l))); P.sort((x, y) => x - y);
    const tol = 0.5 * atr, G = []; for (const x of P) { const k = G[G.length - 1]; if (k && x - k[k.length - 1] <= tol) k.push(x); else G.push([x]); }
    const lv = G.map(tb), c = R[R.length - 1].c; return [lv.filter((x) => x < c).reverse().slice(0, 2), lv.filter((x) => x > c).slice(0, 2)];
  }
  /* meta: {ma, ten, gon, san, nhom}; nn: giá trị khối ngoại ròng từng phiên (tỷ đ) cũ → mới, hoặc null; vni20: thay đổi 20 phiên của VN-Index */
  function tinhMa(R, meta, nn, vni20) {
    const N = R.length; if (N < 60) throw new Error('chưa đủ 60 phiên');
    const X = chiBao(R), i = N - 1, L = R[i], c = L.c, atr = X.atr[i], ch = (n) => c / R[i - n].c - 1, tron = (x, k) => (x == null || !Number.isFinite(x) ? null : +x.toFixed(k));
    const xg = (x) => { const s = buoc(meta.san, x); return Math.floor(x / s + 1e-9) * s; }, len = (x) => { const s = buoc(meta.san, x); return Math.ceil(x / s - 1e-9) * s; };
    const [ht, kc] = vung(R, atr), s1 = ht.length ? ht[0] : L.l, r1 = kc.length ? kc[0] : Math.max(...R.slice(-60).map((r) => r.c)), rs = ch(20) - vni20, f5 = nn && nn.length ? nn.slice(-5).reduce((s, x) => s + x, 0) : null;
    const m20 = X.ma20[i], m50 = X.ma50[i], h = X.hist[i], h1 = X.hist[i - 1], tang = c > m20 && m20 > m50, giam = c < m20 && m20 < m50;
    const sig = [['Xu hướng giá', tang ? 1 : giam ? -1 : 0], ['Động lượng MACD', h > 0 && h > h1 ? 1 : h < 0 && h < h1 ? -1 : 0], ['RSI(14)', X.rsi[i] > 70 ? -1 : X.rsi[i] != null && X.rsi[i] < 30 ? 1 : 0], ['Sức mạnh so với VN-Index 20 phiên', rs > 0.02 ? 1 : rs < -0.02 ? -1 : 0]];
    if (f5 != null) sig.push(['Khối ngoại 5 phiên', f5 > 0 ? 1 : -1]);
    sig.push(['Khối lượng (phiên tăng/giảm)', L.v > 1.5 * X.vol20[i] ? (c > R[i - 1].c ? 1 : -1) : 0]);
    const diem = sig.reduce((s, x) => s + x[1], 0), tu = xg(s1), y = R.slice(-250), q = R.slice(-120);
    /* mức đã thủng trong 5 phiên gần nhất mà chưa hồi lại; không có thì mức của phiên liền trước */
    let cl0 = null; for (let n = 5; n > 0; n--) { const T = R.slice(0, -n), z = T.length - 1, k = vung(T, X.atr[z])[0]; cl0 = xg((k.length ? k[0] : T[z].l) - X.atr[z]); if (R.slice(-n).every((r) => r.c <= cl0)) break; }
    return { ...meta, ngay: L.d, d: q.map((r) => r.d), c: q.map((r) => Math.trunc(r.c)), cao: Math.trunc(Math.max(...y.map((r) => r.h))), thap: Math.trunc(Math.min(...y.map((r) => r.l))), sig,
      gia: c, pct_1d: tron(ch(1), 4), pct_5d: tron(ch(5), 4), pct_20d: tron(ch(20), 4), rs20_vs_vni: tron(rs, 4), ma20: tron(m20, 0), ma50: tron(m50, 0), ma200: tron(X.ma200[i], 0), rsi14: tron(X.rsi[i], 1), atr_pct: tron(atr / c, 4), kl_vs_tb20: tron(L.v / X.vol20[i], 2), khoi_ngoai_5p_ty: tron(f5, 2),
      nhan_dinh: diem >= 2 ? 'Tích cực' : diem <= -2 ? 'Tiêu cực' : 'Trung tính', diem_tin_hieu: diem, xu_huong: tang ? 'Tăng (giá > MA20 > MA50)' : giam ? 'Giảm (giá < MA20 < MA50)' : 'Đi ngang / giằng co', ho_tro_1: tron(s1, 0), khang_cu_1: tron(r1, 0),
      vung_mua_tu: tu, vung_mua_den: Math.max(tu, len(Math.min(s1 + 0.5 * atr, Math.max(c, s1)))), muc_tieu_1: xg(r1), muc_tieu_2: kc.length > 1 ? xg(kc[1]) : len(r1 + 1.5 * atr), cat_lo_vung_mua: xg(s1 - atr), gt20: tron(tb(R.slice(-20).map((r) => r.c * r.v)) / 1e9, 2), cl0 };
  }
  /* Lịch sử giá CafeF (mới → cũ, nghìn đồng, chưa điều chỉnh) thành các phiên cũ → mới, giá đã điều chỉnh. Hàng lỗi thì bỏ. */
  function docLichSu(rows, san, den) {
    const M = new Map();
    for (const r of rows) {
      const t = /^(\d\d)\/(\d\d)\/(\d{4})$/.exec(r && r.Ngay), v = t && [r.GiaMoCua, r.GiaCaoNhat, r.GiaThapNhat, r.GiaDongCua, r.GiaDieuChinh, r.GiaThamChieu].map((x) => +x * 1000); if (!t) continue;
      const d = t[3] + '-' + t[2] + '-' + t[1]; if (d > den || !v.every(Number.isFinite) || !(v[3] > 0)) continue;
      const c = v[3], h = Math.max(v[1] || c, c), l = Math.min(v[2] || c, c); M.set(d, { d, o: v[0] || c, h, l, c, v: Math.max(0, +r.KhoiLuongKhopLenh || 0), dc: v[4], tc: v[5] });
    }
    const R = [...M.values()].sort((a, b) => (a.d < b.d ? -1 : 1)); g.tinhMaDieuChinh(R, san);
    return R;
  }
  g.tinhMa = tinhMa; g.docLichSu = docLichSu;
  g.tinhMaDieuChinh = (R) => { for (const r of R) { const k = r.dc > 0 ? r.dc / r.c : 1; for (const f of 'ohlc') r[f] = Math.round(r[f] * k); } };
})(typeof window === 'undefined' ? globalThis : window);
