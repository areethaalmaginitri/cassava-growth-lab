"""Mesin simulasi singkong; port Python dari persamaan pada app.R."""
from __future__ import annotations
import numpy as np
import pandas as pd

PARTISI_DEFAULT = np.array([[.45,.30,.25,0],[.45,.30,.20,.05],[.21,.23,.06,.50],[.10,.15,.05,.70]], dtype=float)
DEFAULTS = {
    'Tapanuli Utara': dict(Lat=2.2614, Alt=925),
    'Banyumas': dict(Lat=-7.53, Alt=1550),
}
BASE = dict(tgl_tanam='2015-01-01', tinggi_angin=2, tb=10, gdd_fase=[260,510,1260,850],
    k=.78, sla=242.613, rue=1.64, kg=.11, km=.0005, LAI_awal=.89,
    wdaun_awal=82.73, wbatang_awal=520.11, wakar_awal=3.37, wumbi_awal=950.45,
    partisi=PARTISI_DEFAULT.copy(), KATawal=.3245, KL=.40, TLP=.0455, Zr=600,
    runoff_frac=.4, coef_Ic=.4233, LAI_maks_Ic=3., kc_fase=[.30,.55,.80,.55],
    U=8., alpha=3.5, reset_hujan=5., KA_umbi=65., sen_daun=0.)

def defaults(region):
    p = BASE.copy(); p.update(DEFAULTS[region]); p['partisi'] = PARTISI_DEFAULT.copy()
    return p

def read_weather(file):
    # Mendukung file upload Streamlit maupun path CSV/XLSX bawaan aplikasi.
    from pathlib import Path
    from io import BytesIO
    if isinstance(file, (str, Path)):
        path = Path(file); name = path.name.lower()
        if name.endswith(('.xlsx', '.xls')): d = pd.read_excel(path)
        else:
            raw = path.read_bytes(); sep = ';' if b';' in raw.splitlines()[0] else ','
            d = pd.read_csv(BytesIO(raw), sep=sep)
    else:
        name = file.name.lower()
        if name.endswith(('.xlsx','.xls')): d = pd.read_excel(file)
        else:
            raw = file.getvalue(); sep = ';' if b';' in raw.splitlines()[0] else ','
            d = pd.read_csv(BytesIO(raw), sep=sep)
    norm = {''.join(c for c in str(c).lower() if c.isalnum()): c for c in d.columns}
    aliases = {'tgl':['tgl','tanggal','date','waktu'], 'tmax':['tmax','tmaks','tx','suhumax','suhumaks','suhumaksimum','tmaksimum'],
      'tmin':['tmin','tn','suhumin','suhuminimum','tminimum'], 'suhu':['suhu','tavg','tmean','tave','suhurerata','suhurata','suhuratarata'],
      'rh':['rh','rhavg','kelembaban','kelembapan'], 'ch':['ch','curahhujan','hujan','rr','rain','precip'],
      'Rs':['rs','radiasi','srad','radiasimatahari','solar'], 'angin':['angin','ws','wind','windspeed','kecepatanangin']}
    cols={k: next((norm[a] for a in v if a in norm), None) for k,v in aliases.items()}
    if any(cols[k] is None for k in ['tgl','rh','ch','Rs','angin']):
        if d.shape[1] == 6:
            d.columns=['tgl','suhu','rh','ch','Rs','angin']; cols={k:k for k in d.columns}; cols.update(tmax=None,tmin=None)
        else: raise ValueError('Kolom wajib: tanggal, RH, CH, Rs, angin, serta Tmax/Tmin atau suhu. Periksa header file.')
    if cols['suhu'] is None and (cols['tmax'] is None or cols['tmin'] is None):
        raise ValueError('Data harus memiliki Tmax dan Tmin atau suhu rata-rata.')
    out=pd.DataFrame()
    out['tgl']=pd.to_datetime(d[cols['tgl']], dayfirst=True, errors='coerce')
    for k in ['tmax','tmin','suhu','rh','ch','Rs','angin']:
        out[k]=pd.to_numeric(d[cols[k]],errors='coerce') if cols.get(k) else np.nan
    if out.tgl.isna().any() or out.tgl.duplicated().any(): raise ValueError('Tanggal tidak valid atau duplikat.')
    if out.tmax.isna().all() or out.tmin.isna().all(): out['tmax']=out['suhu']; out['tmin']=out['suhu']
    out['suhu']=out.suhu.fillna((out.tmax+out.tmin)/2)
    if (out.tmax<out.tmin).any(): raise ValueError('Terdapat Tmax lebih rendah daripada Tmin.')
    return out.sort_values('tgl').reset_index(drop=True)

def simulate(p, weather):
    p=p.copy(); d=weather.copy(); d['tgl']=pd.to_datetime(d.tgl)
    required=['Lat','Alt','tinggi_angin','tb','k','sla','rue','kg','km','LAI_awal','wdaun_awal','wbatang_awal','wakar_awal','wumbi_awal','KATawal','KL','TLP','Zr','runoff_frac','coef_Ic','LAI_maks_Ic','U','alpha','reset_hujan','KA_umbi','sen_daun']
    bad=[x for x in required if not np.isfinite(float(p[x]))]
    if bad: raise ValueError('Parameter tidak valid: '+', '.join(bad))
    gdd=np.asarray(p['gdd_fase'],float); kcphase=np.asarray(p['kc_fase'],float); part=np.asarray(p['partisi'],float)
    if len(gdd)!=4 or (gdd<=0).any(): raise ValueError('Ambang GDD empat fase harus positif.')
    if len(kcphase)!=4 or (kcphase<=0).any(): raise ValueError('Kc empat fase harus positif.')
    if part.shape!=(4,4) or np.isnan(part).any() or (part<0).any() or not np.allclose(part.sum(axis=1),1,atol=1e-6): raise ValueError('Jumlah partisi setiap fase harus sama dengan 1. Gunakan normalisasi.')
    if p['TLP']<0 or p['TLP']>p['KATawal'] or p['KATawal']>p['KL'] or p['KL']>=1: raise ValueError('Syarat air tanah: TLP ≤ KAT awal ≤ KL < 1.')
    if not (0<p['KA_umbi']<95): raise ValueError('Kadar air umbi harus di antara 0–95%.')
    if not (0 <= p['sen_daun'] < 1): raise ValueError('Laju gugur daun (sen_daun) harus berada pada rentang 0 sampai kurang dari 1 per hari, sesuai appkalib.R.')
    if not (0<p['k'] and 0<p['sla'] and 0<p['rue'] and 0<=p['kg']<1 and p['km']>=0 and p['Zr']>0 and p['U']>0 and p['alpha']>0 and p['reset_hujan']>0 and p['LAI_maks_Ic']>0): raise ValueError('Ada parameter pertumbuhan/air di luar batas yang diperbolehkan.')
    if not (0<=p['runoff_frac']<1 and p['coef_Ic']>=0 and p['LAI_awal']>0 and p['wdaun_awal']>0 and p['wbatang_awal']>=0 and p['wakar_awal']>=0 and p['wumbi_awal']>=0): raise ValueError('Ada parameter kondisi awal atau limpasan di luar batas.')
    if not (-90<=p['Lat']<=90 and -400<=p['Alt']<5000 and .2<p['tinggi_angin']<25): raise ValueError('Periksa lintang, elevasi, dan tinggi pengukuran angin.')
    imput = {}
    for c in ['tmax','tmin','suhu','rh','Rs','angin']:
        if d[c].isna().all(): raise ValueError(f'Tidak ada data valid untuk {c}.')
        imput[c] = d[c].isna().copy()
        d[c + '_diimputasi'] = imput[c]
        d[c]=d[c].fillna(d[c].mean())
    imput['CH'] = d.ch.isna().copy()
    d['CH_diimputasi'] = imput['CH']
    d['ch']=d.ch.fillna(0)
    plant=pd.Timestamp(p['tgl_tanam']); d=d[d.tgl>=plant].reset_index(drop=True)
    if len(d)<2: raise ValueError('Data cuaca setelah tanggal tanam tidak mencukupi.')
    gday=np.maximum(0,(d.tmax.to_numpy()+d.tmin.to_numpy())/2-p['tb'])
    gcum=np.r_[0,np.cumsum(gday[1:])]
    harvest=np.where(gcum>=gdd.sum())[0]
    if not len(harvest): raise ValueError(f'Umur panen belum tercapai. GDD tersedia {gcum.max():.1f}, kebutuhan {gdd.sum():.1f} °C.hari. Tambah data atau ubah tanggal tanam/ambang GDD.')
    n=int(harvest[0])+1; d=d.iloc[:n].reset_index(drop=True); gday=gday[:n]; gcum=gcum[:n]
    if not np.all(np.diff(d.tgl.to_numpy()).astype('timedelta64[D]').astype(int)==1): raise ValueError('Ada tanggal yang hilang pada periode simulasi.')
    if (d.ch<0).any() or (d.rh<0).any() or (d.rh>100).any() or (d.Rs<0).any() or (d.angin<0).any() or (d.tmax<d.tmin).any(): raise ValueError('Rentang data cuaca tidak valid.')
    phase=np.minimum(4,np.searchsorted(np.r_[0,np.cumsum(gdd)],gcum,side='right'))
    phase=np.maximum(1,phase)
    phase_thermal=np.minimum(4,(phase-1)+(gcum-np.r_[0,np.cumsum(gdd)][phase-1])/gdd[phase-1])
    s=np.minimum(1,gcum/gdd.sum()); s[-1]=1; ds=np.r_[0,np.diff(s)]; kc=kcphase[phase-1]
    names=['Inisiasi','Perkembangan','Batang-Daun','Pematangan']
    cols=['ETo','ETc','Em','Ea','Tm','Ta','ETa','Intersepsi','CH_ef','Runoff','Infiltrasi','Perkolasi','SimpananAir_mm','KAT','WDF','Qint','Bp','Ba','Rg','Rm','Daun','Batang','Akar','Umbi','Total','LAI','ResiduAir_mm','ResiduBiomassa_gm2','Gugur']
    a={c:np.zeros(n) for c in cols}; a['GDD_hari']=gday; a['GDD_kumul']=gcum; a['FaseNo']=phase; a['Fase']=[names[x-1] for x in phase]; a['FaseTermal']=phase_thermal; a['s']=s; a['ds']=ds
    for c in ['Daun','Batang','Akar','Umbi']:
        a[c][0]=p[{'Daun':'wdaun_awal','Batang':'wbatang_awal','Akar':'wakar_awal','Umbi':'wumbi_awal'}[c]]
    a['LAI'][0]=p['LAI_awal']; a['Total'][0]=sum(a[x][0] for x in ['Daun','Batang','Akar','Umbi'])
    a['SimpananAir_mm'][0]=p['KATawal']*p['Zr']; a['KAT'][0]=p['KATawal']; a['WDF'][0]=np.clip((p['KATawal']-p['TLP'])/(p['KL']-p['TLP']),0,1)
    Sfc=p['KL']*p['Zr']; Swp=p['TLP']*p['Zr']; phi=np.deg2rad(p['Lat']); patm=101.3*((293-.0065*p['Alt'])/293)**5.26; gamma=.000665*patm
    e1=0.; stage2=0
    for i in range(1,n):
        T=float(d.suhu[i]); RH=float(d.rh[i]); CH=float(d.ch[i]); J=int(d.tgl[i].dayofyear)
        dr=1+.033*np.cos(2*np.pi*J/365); delta=.409*np.sin(2*np.pi*J/365-1.39)
        ws=np.arccos(np.clip(-np.tan(phi)*np.tan(delta),-1,1))
        Ra=(24*60/np.pi)*.082*dr*(ws*np.sin(phi)*np.sin(delta)+np.cos(phi)*np.cos(delta)*np.sin(ws))
        Rs=float(d.Rs[i]); Rso=(.75+2e-5*p['Alt'])*Ra; es=.6108*np.exp(17.27*T/(T+237.3)); ea_v=RH/100*es
        Delta=4098*es/(T+237.3)**2; Rns=.77*Rs
        Rnl=4.903e-9*(T+273.16)**4*(.34-.14*np.sqrt(ea_v))*max(0,1.35*min(1,Rs/Rso)-.35) if Rso>0 else 0
        Rn=Rns-Rnl; u2=float(d.angin[i])*4.87/np.log(67.8*p['tinggi_angin']-5.42)
        eto=max(0,(.408*Delta*Rn+gamma*(900/(T+273))*u2*(es-ea_v))/(Delta+gamma*(1+.34*u2)))
        etc=kc[i]*eto; lai0=a['LAI'][i-1]
        ic=min(CH,p['coef_Ic']*min(lai0,p['LAI_maks_Ic'])); eff=CH-ic; runoff=p['runoff_frac']*eff; infil=eff-runoff
        after=a['SimpananAir_mm'][i-1]+infil; perc=max(0,after-Sfc); avail=after-perc
        em=etc*np.exp(-p['k']*lai0); tm=max(0,etc-em)
        if infil>=p['reset_hujan']: e1=0.; stage2=0
        if e1<p['U']: eapot=em
        else: stage2+=1; eapot=min(em,p['alpha']*(np.sqrt(stage2)-np.sqrt(stage2-1)))
        take=max(0,avail-Swp); ea=min(eapot,take)
        if e1<p['U']: e1+=ea
        water_factor=np.clip(take/(Sfc-Swp),0,1); ta=min(tm*water_factor,max(0,take-ea)); wdf=ta/tm if tm>1e-12 else 1
        store=avail-ea-ta; qint=Rs*(1-np.exp(-p['k']*lai0)); bp=p['rue']*qint; ba=bp*wdf; rg=p['kg']*ba; bnet=ba-rg
        q10=2**((T-20)/10); old=np.array([a['Daun'][i-1],a['Batang'][i-1],a['Akar'][i-1],a['Umbi'][i-1]])
        alloc=bnet*part[phase[i]-1]; resp=np.minimum(p['km']*q10*old,old+alloc); new=old+alloc-resp
        # appkalib.R: gugur = sen_daun * biomassa daun setelah alokasi dan respirasi.
        gugur=p['sen_daun']*new[0]
        new[0]=new[0]-gugur
        a['Gugur'][i]=gugur
        for c,v in zip(['Daun','Batang','Akar','Umbi'],new): a[c][i]=v
        total=new.sum(); lai=p['sla']*new[0]/10000
        vals={'ETo':eto,'ETc':etc,'Em':em,'Ea':ea,'Tm':tm,'Ta':ta,'ETa':ea+ta,'Intersepsi':ic,'CH_ef':eff,'Runoff':runoff,'Infiltrasi':infil,'Perkolasi':perc,'SimpananAir_mm':store,'KAT':store/p['Zr'],'WDF':wdf,'Qint':qint,'Bp':bp,'Ba':ba,'Rg':rg,'Rm':resp.sum(),'Total':total,'LAI':lai,'ResiduAir_mm':store-(a['SimpananAir_mm'][i-1]+CH-ic-runoff-perc-ea-ta),'ResiduBiomassa_gm2':(total-a['Total'][i-1])-(bnet-resp.sum()-gugur)}
        for k,v in vals.items(): a[k][i]=v
    out=pd.DataFrame({'Tanggal':d.tgl,'HST':np.arange(1,n+1),'Fase':a['Fase'],'FaseNo':phase,'FaseTermal':phase_thermal,'GDD_hari':gday,'GDD_kumul':gcum,'s':s,'ds':ds,'Tmax':d.tmax,'Tmin':d.tmin,'Suhu':d.suhu,'RH':d.rh,'CH':d.ch,'Radiasi':d.Rs,'Angin':d.angin,'Kc':kc,**a})
    for c in ['tmax','tmin','suhu','rh','Rs','angin','CH']:
        out[c + '_diimputasi'] = d[c + '_diimputasi'].to_numpy()
    for c in ['Daun','Batang','Akar','Umbi','Total']: out['Prod'+c+'_tonBK_ha']=.01*out[c]
    out['ProdUmbiBasah_ton_ha']=out.ProdUmbi_tonBK_ha/(1-p['KA_umbi']/100); out['IndeksPanen']=np.where(out.Total>0,out.Umbi/out.Total,np.nan)
    if not np.isfinite(out.LAI).all() or (out.LAI<0).any() or (out.WDF < -1e-10).any() or (out.WDF>1+1e-10).any() or out.ResiduAir_mm.abs().max()>1e-6 or out.ResiduBiomassa_gm2.abs().max()>1e-6:
        raise ValueError('Pemeriksaan hasil gagal: neraca air/biomassa tidak tertutup. Periksa parameter.')
    out['WUE_gL']=np.nan
    out.loc[1:,'WUE_gL']=np.where(out.ETa.iloc[1:].to_numpy()>.01,np.diff(out.Total)/out.ETa.iloc[1:].to_numpy(),np.nan)
    return out
