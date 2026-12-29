/* Kết quả kinh doanh và nhận định thị trường, tính bằng công thức cố định (không dùng AI).
   gonKD: số liệu CafeF → dạng gọn, giống hệt cong-cu/kinh_doanh.py; sửa một bên thì sửa cả hai.
   Dạng gọn: x ngày lấy; q [[quý, loại, doanh thu, LN trước thuế, LN sau thuế cổ đông mẹ]] mới → cũ, tỷ đ; t [quý, tổng tài sản, nợ phải trả, vốn chủ]; e EPS 4 quý, b giá trị sổ sách (nghìn đ);
   ec EPS tính tới quý nào; pe [[năm, P/E]]; kh [năm, kế hoạch LN trước thuế, sau thuế]; l 'nh' ngân hàng, 'bh' bảo hiểm. */
(function (g) {
  const so = (v) => { const x = typeof v === 'number' ? v : parseFloat(String(v == null ? '' : v).replace(/,/g, '')); return Number.isFinite(x) ? x : null; }, ty = (v) => (v == null ? null : +(v / 1e6).toFixed(1));
  const lay = (x, ...k) => { for (const c of k) { const y = (x.Value || []).find((z) => z.Code === c); if (y && so(y.Value) != null) return so(y.Value); } return null; };
  const cacQuy = (j) => ((j && j.Data && j.Data.Value) || []).filter((x) => /^Q[1-4]-\d{4}$/.test(x.Time));
  function gonKD(kq, ts, cs, pe, kh, ngay) {
    const Q = cacQuy(kq), T = cacQuy(ts)[0], C = Object.fromEntries(((cs && cs.Data) || []).map((x) => [x.Code, x.Value])), co = (c) => Q.length && Q[0].Value.some((y) => y.Code === c);
    const K = kh && kh.Data, tien = (n) => { const v = ((K && K.Values) || []).find((x) => x.Name === n), m = v && /^([\d.]+)(?:,(\d+))? tỷ$/.exec(v.Value || ''); return m ? +(m[1].replace(/\./g, '') + '.' + (m[2] || 0)) : null; };
    return { x: ngay, q: Q.slice(0, 9).map((x) => [x.Time, x.ReportType, ty(lay(x, 'DTTBHCCDV', 'TotalIncome', 'ThuPhiBaoHiem')), ty(lay(x, 'TotalProfit')), ty(lay(x, 'NetIncome', 'LNSTTNDN'))]),
      t: T ? [T.Time, ty(lay(T, 'TotalAsset')), ty(lay(T, 'TotalDebt')), ty(lay(T, 'TotalOwnerCapital', 'VonQui'))] : null, e: so(C.EPScoBan), b: so(C.GiaTriSoSach), ec: (/Quý .*$/.exec(C.ThoiGian || '') || [''])[0],
      pe: ((pe && pe.Data && pe.Data.Value) || []).slice(0, 5).map((x) => [x.Year, lay(x, 'PE')]).filter((x) => x[1] > 0 && x[1] < 100), kh: K && (tien('Lợi nhuận trước thuế') || tien('Lợi nhuận sau thuế')) ? [K.Year, tien('Lợi nhuận trước thuế'), tien('Lợi nhuận sau thuế')] : null, l: co('TotalIncome') ? 'nh' : co('ThuPhiBaoHiem') ? 'bh' : '' };
  }
  const TC = /ngân hàng|chứng khoán|bảo hiểm/i, BH = 'PVI BMI MIG BIC PTI PGI ABI AIC VNR PRE BLI BHI BVH'.split(' '), stt = (q) => +q.slice(3) * 4 + +q[1] - 1, p1 = (v) => (Math.round(v * 1000) / 10).toLocaleString('vi-VN') , dau = (v) => (v > 0 ? '+' : v < 0 ? '−' : '') + p1(Math.abs(v)) + '%';
  const tien = (v) => (v == null ? '—' : (Math.abs(v) >= 100 ? Math.round(v) : v).toLocaleString('vi-VN'));
  /* so hai kỳ: [điểm, chữ]; có lỗ thì không tính phần trăm */
  const soKy = (m, c, nguong) => (m == null || c == null ? [0, 'chưa đủ số liệu'] : m <= 0 ? [-1, c > 0 ? 'từ lãi thành lỗ' : 'đang lỗ'] : c <= 0 ? [1, 'từ lỗ thành lãi'] : [m / c - 1 > nguong ? 1 : m / c - 1 < -nguong ? -1 : 0, m / c > 10 ? 'gấp ' + Math.round(m / c) + ' lần' : dau(m / c - 1)]);
  function chamKD(k, x, gia, nay) {
    if (!k || !k.q || !k.q.length) return null;
    const M = new Map(k.q.map((r) => [stt(r[0]), r])), n = stt(k.q[0][0]), bon = (i, c) => { let s = 0; for (let j = 0; j < 4; j++) { const r = M.get(i - j); if (!r || r[c] == null || r[1] !== k.q[0][1]) return null; s += r[c]; } return s; };
    const het = Date.UTC(Math.floor(n / 4), (n % 4) * 3 + 3, 0), cu = (Date.parse(nay) - het) / 864e5 > 280, r0 = M.get(n), r4 = M.get(n - 4), cung = r4 && r4[1] === r0[1] ? r4 : null, ln = bon(n, 4), lnt = bon(n - 4, 4), dt = bon(n, 2), dtt = bon(n - 4, 2), vc = k.t && k.t[3], tc = !!k.l || TC.test(x.ten + ' ' + x.nhom) || BH.includes(x.ma), roe = ln != null && vc > 0 ? ln / vc : null, no = !tc && vc > 0 && k.t[2] != null ? k.t[2] / vc : null;
    const dk = [['Lợi nhuận 4 quý gần nhất', ...soKy(ln, lnt, 0.1)], ['Lợi nhuận quý ' + r0[0].slice(1).replace('-', '/') + ' so cùng kỳ', ...soKy(r0[4], cung && cung[4], 0.1)], ['Doanh thu 4 quý gần nhất', ...soKy(dt, dtt, 0.05)],
      ['ROE (lãi trên vốn chủ)', roe == null ? 0 : roe >= 0.15 ? 1 : roe < 0.08 ? -1 : 0, roe == null ? 'chưa đủ số liệu' : p1(roe) + '%']];
    if (!tc) dk.push(['Nợ phải trả trên vốn chủ', no == null ? 0 : no <= 1 ? 1 : no > 2 ? -1 : 0, no == null ? 'chưa đủ số liệu' : (Math.round(no * 10) / 10).toLocaleString('vi-VN') + ' lần']);
    if (vc != null && vc <= 0) dk[3] = ['Vốn chủ sở hữu', -1, 'đang âm'];
    const thieu = dk.filter((d) => d[2] === 'chưa đủ số liệu').length, diem = dk.reduce((s, d) => s + d[1], 0), loai = cu || thieu > 2 ? null : (ln != null && ln <= 0) || (vc != null && vc <= 0) || diem <= -2 ? 'yeu' : diem >= 2 ? 'tot' : 'vua';
    const pe = k.e > 0 ? gia / k.e / 1000 : null, pb = k.b > 0 ? gia / k.b / 1000 : null, L = k.pe.map((y) => y[1]).sort((a, b) => a - b), giua = L.length >= 3 ? (L[(L.length - 1) >> 1] + L[L.length >> 1]) / 2 : null;
    const nam = k.kh && k.kh[0], cot = k.kh && (k.kh[1] ? 3 : 4), muc = k.kh && (k.kh[1] || k.kh[2]), trong = nam ? k.q.filter((r) => r[0].slice(3) === String(nam) && r[cot] != null) : [], dat = muc > 0 && trong.length && trong.length === (nam === Math.floor(n / 4) ? n % 4 + 1 : 0) ? [nam, trong.reduce((s, r) => s + r[cot], 0) / muc, trong.length, muc, cot === 3 ? 'trước thuế' : 'sau thuế'] : null;
    return { loai, nhan: { tot: 'tốt', vua: 'trung bình', yeu: 'yếu' }[loai] || (cu ? 'số liệu cũ' : 'thiếu số liệu'), mau: { tot: 'a-pos', yeu: 'a-neg' }[loai] || 'a-neu', quy: r0[0].slice(1).replace('-', '/'), dk, diem, ln, dt, roe, no, pe, pb, giua, nam: L.length, dat, ec: k.ec, lo: k.e != null && k.e <= 0,
      dg: pe == null || giua == null ? '' : pe < giua * 0.8 ? 'thấp hơn' : pe > giua * 1.2 ? 'cao hơn' : 'ngang', bang: k.q.slice(0, 5).map((r) => { const c = M.get(stt(r[0]) - 4); return [r[0].slice(1).replace('-', '/'), tien(r[2]), tien(r[4]), c && c[1] === r[1] ? soKy(r[4], c[4], 0) : [0, '—']]; }) };
  }
  /* kho: số liệu mọi mã; cs: chỉ số trong phiên {luc, so} hoặc null */
  function thiTruong(kho, cs) {
    const v = kho.vni; if (!v) return null; const s = cs && cs.so && cs.so['VN-Index'], song = s && cs.luc > v.ngay + '15:00', gia = song ? s[0] : v.gia, p = song ? s[2] : v.p1, X = kho.ma.filter((x) => !x.them), giaX = (x) => (x.moi ? x.moi[0] : x.gia);
    const co = X.filter((x) => x.ma50 > 0), rong = co.length ? co.filter((x) => giaX(x) > x.ma50).length / co.length : null, nn = X.reduce((a, x) => a + (x.khoi_ngoai_5p_ty || 0), 0), tang = gia > v.ma20 && v.ma20 > v.ma50, giam = gia < v.ma20 && v.ma20 < v.ma50;
    const dk = [['Xu hướng VN-Index', tang ? 1 : giam ? -1 : 0, tang ? 'tăng, trên MA20 và MA50' : giam ? 'giảm, dưới MA20 và MA50' : 'giằng co quanh MA20, MA50'], ['VN-Index so với MA200', gia > v.ma200 ? 1 : -1, dau(gia / v.ma200 - 1)], ['Số mã nằm trên MA50', rong == null ? 0 : rong > 0.6 ? 1 : rong < 0.4 ? -1 : 0, rong == null ? '—' : Math.round(rong * 100) + '% trong ' + co.length + ' mã'],
      ['Khối ngoại 5 phiên (' + X.length + ' mã)', nn > 300 ? 1 : nn < -300 ? -1 : 0, (nn >= 0 ? 'mua ròng ' : 'bán ròng ') + tien(Math.abs(Math.round(nn))) + ' tỷ đ'], ['Thanh khoản phiên ' + v.ngay.slice(8) + '/' + v.ngay.slice(5, 7), v.kl > 1.2 ? (v.p1 > 0 ? 1 : -1) : 0, Math.round(v.kl * 100) + '% trung bình 20 phiên']];
    /* xu hướng tính gấp đôi; còn dưới MA50 thì không gọi là thuận lợi, cho khớp điều kiện mua */
    const diem = dk.reduce((a, d) => a + d[1], dk[0][1]), loai = diem >= 2 && gia > v.ma50 ? 'tot' : diem <= -2 ? 'yeu' : 'vua', G = new Map(); X.forEach((x) => { if (x.pct_20d != null) G.set(x.nhom, (G.get(x.nhom) || []).concat((1 + x.pct_20d) * (giaX(x) / x.gia) - 1)); });
    const nganh = [...G].filter((q) => q[1].length >= 3).map(([t, l]) => [t, l.reduce((a, b) => a + b, 0) / l.length]).sort((a, b) => b[1] - a[1]);
    return { loai, nhan: { tot: 'thuận lợi', vua: 'trung tính', yeu: 'chưa thuận lợi' }[loai], mau: { tot: 'a-pos', vua: 'a-neu', yeu: 'a-neg' }[loai], gia, p, dk, diem, nganh, song: !!song, p20: (1 + v.p20) * (gia / v.gia) - 1, rsi: v.rsi, hom: song && s[3] + s[4] > 0 ? [s[3], s[4]] : null,
      cau: { tot: 'Dòng tiền đang ủng hộ. Có thể tìm mua mã đủ điều kiện, vẫn giữ đúng mức cắt lỗ.', vua: 'Thị trường chưa rõ hướng. Chỉ chọn mã đủ điều kiện, tránh mua đuổi.', yeu: 'Ưu tiên giữ an toàn: hạn chế mua mới, giữ đúng mức cắt lỗ.' }[loai] + (v.rsi < 30 ? ' RSI VN-Index ' + Math.round(v.rsi) + ' là vùng quá bán, có thể hồi kỹ thuật nhưng chưa chắc đổi xu hướng.' : v.rsi > 70 ? ' RSI VN-Index ' + Math.round(v.rsi) + ' là vùng quá mua, dễ điều chỉnh.' : '') };
  }
  g.gonKD = gonKD; g.chamKD = chamKD; g.thiTruong = thiTruong;
})(typeof window === 'undefined' ? globalThis : window);
