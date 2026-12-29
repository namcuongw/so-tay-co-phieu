"""Cập nhật số liệu trang công khai Sổ tay cổ phiếu. Chỉ dùng giá công khai và chính số liệu đang có trên trang; không đọc sổ lệnh của ai.
Chạy: python3 capnhat_ngay.py <thư mục có so-lieu.json, tra-cuu.json đang dùng> <thư mục ra>   (đứng trong thư mục có nccp_daily.py, nccp_core.py, tin_hieu_m.py)
Dòng cuối in ra: XONG ... = được đưa lên | KHÔNG CÓ PHIÊN ... = không đưa | DỪNG: ... = lỗi, không đưa."""
import re,subprocess,threading,shutil,sys,json,time,datetime as dt,concurrent.futures as cf,os,math
CU,RA=[os.path.abspath(x) for x in sys.argv[1:3]]; os.makedirs(RA,exist_ok=True); sys.path.insert(0,os.getcwd())
import nccp_daily as N, pandas as pd, requests
NHOM={'Họ Becamex':'BCM IJC TDC BCE UDJ','Bình Dương khác':'ACC BWE TDM',
'Ngân hàng':'VCB BID CTG TCB MBB VPB ACB HDB STB SHB VIB TPB LPB SSB MSB OCB EIB NAB','Chứng khoán':'SSI TCX VND HCM VCI VIX SHS MBS FTS BSI CTS DSE ORS',
'Bất động sản':'VIC VHM VRE VPL NVL KDH NLG DXG PDR DIG TCH HDG CEO HDC','Khu công nghiệp':'KBC IDC SZC VGC SIP GVR PHR',
'Xây dựng, vật liệu':'VCG CTD HHV CII HT1 PC1 LCG','Thép':'HPG HSG NKG','Dầu khí':'BSR GAS PLX PVD PVS PVT OIL','Điện':'POW REE NT2 GEX GEE','Hóa chất, phân bón':'DCM DPM DGC BFC CSV',
'Bán lẻ, tiêu dùng':'MWG FRT PNJ DGW MSN MCH VNM SAB SBT','Thủy sản, nông nghiệp':'VHC ANV DBC HAG PAN','Công nghệ, viễn thông':'FPT CMG CTR VGI','Vận tải, hàng không':'ACV VJC HVN GMD HAH VTP','Dệt may, dược, bảo hiểm':'TNG MSH DHG BVH'}
PHIEN_MANG=requests.Session(); KHOA=threading.Lock()  # hỏi Vietcap lần lượt trên một kết nối; hỏi dồn thì máy chủ của họ treo yêu cầu
VC='https://trading.vietcap.com.vn'; PHIEN_MANG.headers.update({'Referer':VC+'/','Origin':VC,'User-Agent':'Mozilla/5.0'})
def hoi(duong,cho=15,**k):
    for lan in range(4):
        try:
            with KHOA:
                time.sleep(.15); r=PHIEN_MANG.request('POST' if 'json' in k else 'GET',VC+duong,timeout=(10,cho),**k)
            r.raise_for_status(); r.json(); return r
        except (requests.RequestException,ValueError):
            if lan==3: raise
            time.sleep(4*(lan+1))
SAN={x['symbol']:x for x in hoi('/api/price/symbols/getAll',40).json() if x['type']=='STOCK'}
goc=N.get_prices; HN={}; homnay=dt.datetime.now(N.VN).date()
def raw(t):
    r=hoi('/api/chart/OHLCChart/gap-chart',json={'timeFrame':'ONE_DAY','symbols':[t],'to':int(time.time()),'countBack':550})
    os.makedirs('out/gia',exist_ok=True); open(f'out/gia/{t}.json','w').write(r.text)  # sổ mô phỏng dùng lại, khỏi hỏi lần nữa
    x=r.json()
    if not x or not x[0].get('t'): raise RuntimeError('không có dữ liệu')
    x=x[0]; d=pd.DataFrame({'date':pd.to_datetime([int(v) for v in x['t']],unit='s',utc=True).tz_convert(N.VN).date,'open':x['o'],'high':x['h'],'low':x['l'],'close':x['c'],'volume':x['v']})
    for c in ('open','high','low','close','volume'): d[c]=pd.to_numeric(d[c])
    d['date']=pd.to_datetime(d['date']); d=d.drop_duplicates('date').sort_values('date').reset_index(drop=True)
    if dt.datetime.now(N.VN).time()<dt.time(15,5):
        if t=='VNINDEX': HN[t]=bool((d['date']==pd.Timestamp(homnay)).any())
        m=d[d['date']==pd.Timestamp(homnay)]
        if len(m) and t!='VNINDEX': HN[t]=(float(m['close'].iloc[-1]),float(m['volume'].iloc[-1]))
        d=d[d['date']<pd.Timestamp(homnay)].reset_index(drop=True)
    return d
def dung(x): print('DỪNG: '+x); sys.exit(1)
C_SL={d['ten']:d for d in json.load(open(CU+'/so-lieu.json',encoding='utf8'))}; C_TC=json.load(open(CU+'/tra-cuu.json',encoding='utf8')); C_MA={o['ma']:o for o in C_TC['ma']}
DM={r[0]:r for r in C_SL['bang/danh_muc']['values'][1:]}; GOC={}
so=lambda v:float(v) if str(v).strip() not in ('','None') else None
P={}; shutil.rmtree('out',ignore_errors=True)
def gp(t,years=2):
    if t not in P: P[t]=raw(t)
    return P[t]
N.get_prices=gp; N.prop_flow=lambda t,n=60:None  # tự doanh không tính vào điểm
def mot(nh,t,vni):
    s=SAN[t]; w=DM.get(t); d,sig,_,al,_,_=N.analyse({'ma':t,'nguong_duoi':so(w[1]) if w else None,'nguong_tren':so(w[2]) if w else None},vni); GOC[t]=(d,al); p=P[t]
    if len(p)<60: raise RuntimeError('chưa đủ 60 phiên')
    j=lambda v:None if v is None or (isinstance(v,float) and math.isnan(v)) else v
    q=p.tail(120); y=p.tail(250)
    o={'ma':t,'ten':s['organName'],'gon':s['organShortName'],'san':{'HSX':'HOSE','HNX':'HOSE','UPCOM':'UPCoM'}[s['board']],'nhom':nh,'ngay':d['ngay'],'d':[x.strftime('%Y-%m-%d') for x in q['date']],'c':[int(x) for x in q['close']],
       'cao':int(y['high'].max()),'thap':int(y['low'].min()),'sig':[[a,int(b)] for a,b in sig]}
    for k in 'gia pct_1d pct_5d pct_20d rs20_vs_vni ma20 ma50 ma200 rsi14 atr_pct kl_vs_tb20 khoi_ngoai_5p_ty nhan_dinh diem_tin_hieu xu_huong ho_tro_1 khang_cu_1 vung_mua_tu vung_mua_den muc_tieu_1 muc_tieu_2 cat_lo_vung_mua'.split(): o[k]=j(d[k])
    o['gt20']=round(float((p['close']*p['volume']).tail(20).mean()/1e9),2)
    if C_MA.get(t,{}).get('chu'): o['chu']=C_MA[t]['chu']
    # cl0 = mức cắt lỗ tham khảo để biết đã thủng chưa. Mức hôm nay tính lại theo giá hôm nay nên không dùng được.
    # Đã thủng trong 5 phiên gần nhất mà chưa đóng cửa trên mức đó thì giữ nguyên mức đã thủng; còn lại lấy mức của phiên liền trước.
    for n in range(5,0,-1):
        q0=N.indicators(p.iloc[:-n]); z=q0.iloc[-1]; ht=N.levels(q0,atr=z['atr'])[0]; o['cl0']=N.tick((ht[0] if ht else float(z['low']))-float(z['atr']))
        if (p['close'].iloc[-n:]<=o['cl0']).all(): break
    if t in HN: o['moi']=[int(HN[t][0]),round(HN[t][0]/float(p['close'].iloc[-1])-1,4)]
    return o
def main():
    t0=time.time(); vni=gp('VNINDEX')
    dong=dt.datetime.now(N.VN).time()>=dt.time(15,5); nay=homnay.isoformat(); luc=dt.datetime.now(N.VN).strftime('%Y-%m-%d %H:%M'); phien=vni['date'].iloc[-1].strftime('%Y-%m-%d')
    if not (phien==nay if dong else HN.get('VNINDEX')): print('KHÔNG CÓ PHIÊN giao dịch ngày '+nay+', không đưa gì lên.'); return
    ds=[(n,t) for n,x in NHOM.items() for t in x.split()]; assert len({t for _,t in ds})==len(ds)
    lech=[t for _,t in ds if t not in SAN]; print('không có trong danh sách sàn:',lech)
    out,loi=[],[]
    for nhomsan in (True,False):  # bước giá UPCoM là 100 đ; mã HNX đã sang HOSE từ 28/12/2026
        if not nhomsan:
            N.tick=lambda x,up=False:None if x is None else float((math.ceil if up else math.floor)(x/100+(-1e-9 if up else 1e-9))*100)
        with cf.ThreadPoolExecutor(5) as ex:
            fs={ex.submit(mot,n,t,vni):t for n,t in ds if t in SAN and (SAN[t]['board']!='UPCOM')==nhomsan}
            for f in cf.as_completed(fs):
                try: out.append(f.result())
                except Exception as e: loi.append((fs[f],str(e)[:100]))
    thu={t:i for i,(_,t) in enumerate(ds)}; out.sort(key=lambda o:thu[o['ma']])
    from collections import Counter
    chung=list(Counter(tuple(o['d']) for o in out).most_common(1)[0][0])
    for o in out:
        if o['d']==chung: del o['d']
    try: vn30=[y['symbol'] for y in hoi('/api/price/symbols/getByGroup',params={'group':'VN30'}).json()]
    except (requests.RequestException,ValueError): vn30=C_TC['vn30']; print('không tải được danh sách VN30, giữ danh sách cũ')
    co={o['ma'] for o in out}; print('VN30',len(vn30),'thiếu',[t for t in vn30 if t not in co])
    # mã lỗi thì giữ số cũ, tối đa 5 mã
    thieu=[t for _,t in ds if t not in co]
    if len(thieu)>5: dung(f'thiếu {len(thieu)} mã: {loi[:5]}')
    for t in thieu:
        if t in C_MA: o=dict(C_MA[t]); o.setdefault('d',C_TC['d']); o.pop('moi',None); out.append(o)
    out.sort(key=lambda o:thu[o['ma']])
    if [t for t in DM if t not in co]: dung('thiếu mã trong bảng theo dõi')
    if len(vn30)!=30: dung('danh sách VN30 lạ')
    cham=[o['ma'] for o in out if o['ngay']!=phien]
    if dong and len(cham)>12: dung(f'{len(cham)} mã chưa có phiên {phien}')
    if not dong and sum('moi' in o for o in out)<100: dung('ít mã có giá trong phiên')
    la=[o['ma'] for o in out if not o['gia']>0 or abs(o['moi'][1] if 'moi' in o else o['pct_1d'])>0.155]
    if len(la)>2: dung(f'giá bất thường: {la[:8]}')
    kh={'d','chu','moi','cl0'}
    for o in out:
        if o['ma'] in C_MA and set(o)-kh!=set(C_MA[o['ma']])-kh: dung('cấu trúc đổi ở '+o['ma'])
        if len(o['c'])!=len(o.get('d',chung)): dung('số phiên lệch ở '+o['ma'])
    q=N.indicators(vni.copy()); z=q.iloc[-1]; c=q['close']; tl=lambda n:round(float(c.iloc[-1]/c.iloc[-1-n]-1),5)  # số VN-Index cho mục Nhận định thị trường
    vn={'ngay':z['date'].strftime('%Y-%m-%d'),'gia':round(float(z['close']),2),'p1':tl(1),'p5':tl(5),'p20':tl(20),**{k:round(float(z[k]),2) for k in ('ma20','ma50','ma200')},'rsi':round(float(z['rsi']),1),'kl':round(float(z['volume']/z['vol20']),2)}
    res={'vni':vn,'vn30':sorted(vn30),'d':chung,'cap_nhat':nay+' 15:00' if dong else luc,'ma':out}
    # bảng giá
    M={o['ma']:o for o in out}; L=dict(C_SL); g0=C_SL['bang/gia_moi']['values']; gv=[g0[0]]
    for r in g0[1:]:
        o=M.get(r[0])
        if not o: gv.append(r); continue
        gv.append([r[0],*o['moi'],'',luc[11:],nay] if 'moi' in o else [r[0],int(o['gia']),o['pct_1d'],'','15:00',o['ngay']])
    L['bang/gia_moi']={'cap_nhat':luc,'values':gv,'ten':'bang/gia_moi'}
    # nhật ký: thêm phiên mới nhất cho các mã theo dõi
    x1=lambda v:'' if v is None else str(int(v)) if float(v)==int(v) else str(v); moi=[]
    for t in DM:
        d,al=GOC[t]; moi.append([d['ngay'],t,x1(d['gia']),x1(d['pct_1d']),d['nhan_dinh'],x1(d['diem_tin_hieu']),x1(d['ho_tro_1']),x1(d['khang_cu_1']),x1(d['cat_lo_tham_khao']),f"{N.fm(d['vung_mua_tu'])} – {N.fm(d['vung_mua_den'])}",x1(d['muc_tieu_1']),x1(d['muc_tieu_2']),x1(d['cat_lo_vung_mua']),d['ke_hoach'].replace('Tín hiệu mua: xem danh sách M (Bảng tin).','Xem thêm mục Tín hiệu M.'),'; '.join(al)])
    if '(Bảng tin)' in str(moi): dung('câu kế hoạch đổi mẫu')
    dau=next(v['values'][0] for k,v in C_SL.items() if k.startswith('nhat_ky/')); khoa={(r[0],r[1]) for r in moi}; nmax=max(r[0] for r in moi)
    for th in sorted({r[0][:7] for r in moi}):
        k='nhat_ky/'+th; cu=L.get(k,{'values':[dau]})['values'][1:]
        L[k]={'cap_nhat':luc,'thang':th,'values':[dau]+sorted([r for r in cu if (r[0],r[1]) not in khoa]+[r for r in moi if r[0][:7]==th],key=lambda r:r[0]),'ten':k}
    for k in list(L):
        if k.startswith('nhat_ky/'): L[k]={**L[k],'values':[L[k]['values'][0]]+[r if r[0]==nmax else r[:13]+['',''] for r in L[k]['values'][1:]]}
    for k in sorted(k for k in L if k.startswith('nhat_ky/'))[:-6]: del L[k]
    # sổ mô phỏng M: tính lại từ giá công khai; lỗi thì giữ bảng cũ, chỉ sửa điều kiện thị trường
    tren=bool(vni['close'].iloc[-1]>vni['close'].rolling(50).mean().iloc[-1]); gm=C_SL['bang/giay_m']; ghi=''
    try:
        k=subprocess.run([sys.executable,'-W','ignore','tin_hieu_m.py'],capture_output=True,text=True,timeout=150)
        if k.returncode or 'Lỗi dữ liệu' in k.stdout: raise RuntimeError((k.stderr or k.stdout)[-150:])
        a,b=[json.load(open('out/'+f,encoding='utf8')) for f in ('giay_m.json','giay_m_tong.json')]
        if a[0]!=gm['values'][0] or [r[0] for r in b]!=[r[0] for r in gm['tong']]: raise RuntimeError('mẫu bảng đổi')
        gm={'cap_nhat':luc,'values':a,'tong':b,'ten':'bang/giay_m'}
    except Exception as e: ghi='; sổ mô phỏng giữ bản cũ ('+str(e)[:100].replace('\n',' ')+')'
    gm={**gm,'tong':[[r[0],'Có' if tren else 'Không – không mở lệnh mới'] if r[0]=='VN-Index trên MA50' else r for r in gm['tong']]}; L['bang/giay_m']=gm
    sl='[\n'+',\n'.join(json.dumps(L[k],ensure_ascii=False,allow_nan=False) for k in sorted(L))+'\n]\n'; tc=json.dumps(res,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    for f,s_,cu in (('so-lieu.json',sl,60000),('tra-cuu.json',tc,180000)):
        if re.search(r'docs\.google|drive\.google|claude\.ai|@|so_lenh|vi_the|tien_mat',s_): dung('nghi có dữ liệu lạ trong '+f)
        if not cu*.5<len(s_)<cu*4: dung('cỡ file lạ: '+f+' '+str(len(s_)))
        open(RA+'/'+f,'w',encoding='utf8').write(s_)
    # danh sách mọi cổ phiếu (tên ngắn, sàn) để trang kiểm tra mã người xem nhập; lỗi thì giữ file cũ
    ck={t:[' '.join(str(x['organShortName'] or x['organName'] or t).split())[:60],{'HSX':'HOSE','HNX':'HNX','UPCOM':'UPCoM'}[x['board']]] for t,x in sorted(SAN.items()) if re.fullmatch('[A-Z0-9]{3}',t) and x.get('board') in ('HSX','HNX','UPCOM')}
    if len(ck)>=1000: open(RA+'/ma-ck.json','w',encoding='utf8').write('{\n'+',\n'.join(json.dumps(t)+':'+json.dumps(v,ensure_ascii=False,separators=(',',':')) for t,v in ck.items())+'\n}\n')
    import hashlib
    for f in ('so-lieu.json','tra-cuu.json'): print('SHA',f,hashlib.sha256(open(RA+'/'+f,'rb').read()).hexdigest())
    print(f"XONG phiên {phien if dong else nay+' (chưa đóng cửa)'}: {len(out)} mã, giữ số cũ {thieu}, chậm phiên {len(cham)}, VN-Index {'trên' if tren else 'dưới'} MA50, {round(time.time()-t0)} giây{ghi}")
try: main()
except SystemExit: raise
except Exception as e: dung(type(e).__name__+' '+str(e)[:200])
