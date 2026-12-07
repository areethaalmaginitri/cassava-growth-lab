from __future__ import annotations
from pathlib import Path
import base64
from datetime import timedelta
import copy
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from model import defaults, read_weather, simulate

ROOT = Path(__file__).resolve().parent
WEATHER_FILES = {
    'Tapanuli Utara': ROOT / 'Data_Iklim_Tapanuli_Utara.csv',
    'Banyumas': ROOT / 'Data_Iklim_Banyumas.csv',
}
PHASES = ['1 Inisiasi', '2 Perkembangan', '3 Batang-Daun', '4 Pematangan']
ORGANS = ['Daun', 'Batang', 'Akar', 'Umbi']
SENS_PARAMS = {
    'Kadar air umbi (%)': 'KA_umbi', 'Koefisien pemadaman k': 'k', 'SLA': 'sla', 'RUE': 'rue',
    'Respirasi pertumbuhan kg': 'kg', 'Respirasi pemeliharaan km': 'km', 'Suhu dasar Tb': 'tb',
    'Kapasitas lapang KL': 'KL', 'Titik layu permanen TLP': 'TLP', 'KAT awal': 'KATawal',
    'Kedalaman akar Zr': 'Zr', 'Fraksi limpasan': 'runoff_frac', 'Koefisien intersepsi': 'coef_Ic',
    'Kc (semua fase)': 'kc_fase', 'Ambang GDD (semua fase)': 'gdd_fase',
    'Ambang evaporasi tahap 1 (U)': 'U', 'Koefisien evaporasi tahap 2 (alpha)': 'alpha',
    'Umbi awal': 'wumbi_awal', 'LAI awal': 'LAI_awal', 'Laju gugur daun': 'sen_daun'
}
SENS_OUTPUTS = {
    'Umbi basah (ton/ha)': 'basah', 'Umbi kering (ton BK/ha)': 'kering',
    'Biomassa total (ton BK/ha)': 'total', 'Indeks panen': 'ip',
    'Umur panen (HST)': 'hst', 'LAI maksimum': 'lai'
}

st.set_page_config(page_title='Simulasi Pertumbuhan Singkong', page_icon='🌱', layout='wide', initial_sidebar_state='expanded')
st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;600;700;800&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}.stApp{background:#f5f6ef;color:#20352b}
[data-testid="stSidebar"]{background:#183d30;color:#f4f2e8}[data-testid="stSidebar"] *{color:#f4f2e8}
[data-testid="stSidebar"] input,[data-testid="stSidebar"] [data-baseweb="select"]{color:#20352b}
.hero{background:linear-gradient(115deg,#173d30,#2d6247);padding:28px 34px;border-radius:22px;color:#fff;margin-bottom:20px;box-shadow:0 12px 32px #183d301c}
.hero h1{font-family:Manrope,sans-serif;font-size:2.1rem;font-weight:800;margin:0;color:#fff}.hero p{color:#dbe9d9;margin:7px 0 0;font-size:1rem}
.eyebrow{letter-spacing:.16em;text-transform:uppercase;font-size:.7rem;color:#d4c48d;font-weight:700}
.kpi{background:#fff;border:1px solid #e4e8dc;border-radius:15px;padding:15px 17px;min-height:108px}
.kpi-label{font-size:.75rem;color:#6b7c70;font-weight:650}.kpi-value{font-family:Manrope,sans-serif;font-size:1.55rem;color:#1c4a36;font-weight:800;margin-top:6px}.kpi-sub{font-size:.7rem;color:#849187;margin-top:2px}
.section-title{font-family:Manrope,sans-serif;color:#214d38;font-weight:800;font-size:1.18rem;margin:12px 0 8px}
.note{background:#eaf0e5;border-left:4px solid #78965d;padding:12px 15px;border-radius:9px;color:#425b48;font-size:.88rem}
div[data-testid="stTabs"] button{font-weight:700;color:#244735 !important}
/* Contrast and visual polish overrides */
.stApp, [data-testid="stAppViewContainer"]{background:#f3f5ef !important;color:#20382c !important}
[data-testid="stHeader"]{background:rgba(243,245,239,.96) !important}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#15392d 0%,#214b38 100%) !important}
[data-testid="stSidebar"] *{color:#f5f7ef !important}
[data-testid="stSidebar"] input,[data-testid="stSidebar"] [data-baseweb="select"] *{color:#20382c !important}
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li, label, .stCaption, [data-testid="stCaptionContainer"]{color:#31483a}
[data-testid="stMetric"]{background:#ffffff;border:1px solid #dce5d9;border-radius:14px;padding:14px}
[data-testid="stMetricLabel"] p{color:#52685a !important;font-weight:700}
[data-testid="stMetricValue"]{color:#174b35 !important}
[data-testid="stDataFrame"], [data-testid="stTable"]{background:#ffffff;border:1px solid #dce5d9;border-radius:12px}
[data-testid="stTabs"] button{color:#315440 !important}
[data-testid="stTabs"] button[aria-selected="true"]{color:#145438 !important;border-bottom-color:#c5a45c !important}
.stButton>button,.stDownloadButton>button{background:#1d563d;color:#ffffff;border:1px solid #1d563d;border-radius:10px;font-weight:700}
.stButton>button:hover,.stDownloadButton>button:hover{background:#17442f;color:#ffffff;border-color:#c5a45c}
[data-testid="stAlert"]{border-radius:12px}
.kpi{box-shadow:0 5px 18px rgba(25,60,42,.06);border-color:#dce5d9}
.kpi-label{color:#52685a !important}.kpi-value{color:#174b35 !important}.kpi-sub{color:#66796d !important}
.note{background:#e5eee3;color:#294b36;border-left-color:#b99b5a}
.hero{background:linear-gradient(115deg,#12382b 0%,#286044 62%,#52744c 100%);box-shadow:0 12px 30px rgba(20,56,42,.14)}
/* Make form controls readable in the light main canvas */
.stTextInput input,.stNumberInput input,.stDateInput input,.stTextArea textarea{color:#20382c !important;background:#ffffff !important}
[data-baseweb="select"]>div{background:#ffffff !important;color:#20382c !important}
[data-testid="stExpander"]{border:1px solid #dce5d9;border-radius:12px}

/* Sidebar: unify native Streamlit widgets with the emerald theme */
[data-testid="stSidebar"] [data-testid="stExpander"] {
  background: rgba(255,255,255,.055) !important;
  border: 1px solid rgba(235,242,231,.42) !important;
  border-radius: 13px !important;
  overflow: hidden;
}
[data-testid="stSidebar"] [data-testid="stExpander"] details,
[data-testid="stSidebar"] [data-testid="stExpander"] details > div {
  background: transparent !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary {
  background: #173d30 !important;
  color: #ffffff !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary * {
  color: #ffffff !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="input"] > div,
[data-testid="stSidebar"] [data-testid="stDateInput"] input,
[data-testid="stSidebar"] [data-testid="stNumberInput"] input,
[data-testid="stSidebar"] [data-testid="stTextInput"] input {
  background: #ffffff !important;
  color: #20382c !important;
  border-color: #d5dfd4 !important;
  border-radius: 9px !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] *,
[data-testid="stSidebar"] [data-baseweb="input"] *,
[data-testid="stSidebar"] [data-testid="stDateInput"] *,
[data-testid="stSidebar"] [data-testid="stNumberInput"] * {
  color: #20382c !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {
  background: #f7f8f4 !important;
  border: 1px dashed #b9c9b9 !important;
  border-radius: 10px !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] * {
  color: #294637 !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button {
  background: #ffffff !important;
  color: #1d563d !important;
  border: 1px solid #b9c9b9 !important;
}
[data-testid="stSidebar"] [data-testid="stAlert"] {
  background: rgba(8,39,27,.62) !important;
  border: 1px solid rgba(225,239,222,.14) !important;
}
[data-testid="stSidebar"] [data-testid="stAlert"] * {
  color: #f5f7ef !important;
}
[data-testid="stSidebar"] [data-testid="stSlider"] * {
  color: #f5f7ef !important;
}

</style>''', unsafe_allow_html=True)

# ---------- Helpers ----------
def summary(df):
    z = df.iloc[-1]
    return {
        'basah': float(z.ProdUmbiBasah_ton_ha), 'kering': float(z.ProdUmbi_tonBK_ha),
        'total': float(z.ProdTotal_tonBK_ha), 'ip': float(z.IndeksPanen),
        'hst': float(z.HST), 'lai': float(df.LAI.max()),
        'tanggal': pd.Timestamp(z.Tanggal),
    }

def parse_numbers(raw):
    vals = []
    for token in str(raw).replace(';', ',').replace('\n', ',').split(','):
        try:
            v = float(token.strip().replace(',', '.'))
            if np.isfinite(v): vals.append(v)
        except Exception:
            pass
    return vals

def predict_phases(weather, p, ref_date, n_avg=14):
    plant = pd.Timestamp(p['tgl_tanam']).normalize(); ref = pd.Timestamp(ref_date).normalize()
    if ref < plant: raise ValueError('Tanggal acuan harus sama atau setelah tanggal tanam.')
    if ref > weather.tgl.max(): raise ValueError('Tanggal acuan melewati akhir data iklim. Pilih tanggal yang masih tersedia.')
    n_obs = (ref - plant).days + 1
    dates = pd.date_range(plant, periods=n_obs + 700, freq='D')
    w = weather.set_index('tgl')
    temp = w['tmax'].add(w['tmin']).div(2)
    gmap = (temp - float(p['tb'])).clip(lower=0)
    gg = gmap.reindex(dates).to_numpy(dtype=float, copy=True)
    if n_obs > len(gg): raise ValueError('Periode observasi tidak tersedia.')
    avg_slice = gg[max(0, n_obs - n_avg):n_obs]
    avg = float(np.nanmean(avg_slice)) if np.isfinite(avg_slice).any() else np.nan
    if not np.isfinite(avg) or avg <= 0:
        avg = float(np.nanmean(gmap.to_numpy()))
    if not np.isfinite(avg) or avg <= 0: raise ValueError('GDD harian nol; periksa Tb dan data suhu.')
    actual = np.isfinite(gg)
    source = np.where(np.arange(len(gg)) < n_obs, 'aktual', np.where(actual, 'data iklim setelah tanggal acuan', 'rata-rata'))
    gg[~actual] = avg
    gg[0] = 0
    cumulative = np.cumsum(gg)
    thresholds = np.r_[0, np.cumsum(np.asarray(p['gdd_fase'], dtype=float))]
    phase_now = int(np.searchsorted(thresholds, cumulative[n_obs - 1], side='right'))
    phase_now = min(5, max(1, phase_now))
    starts = []
    for j, threshold in enumerate(thresholds):
        ix = np.flatnonzero(cumulative >= threshold)
        starts.append(int(ix[0]) if len(ix) else None)
    def fmt(ix):
        if ix is None: return '—'
        dt = dates[ix]
        return dt.strftime('%d %b %Y') + (' (est.)' if dt > ref else '')
    rows=[]
    for i, name in enumerate(PHASES):
        begin = starts[i]
        reach = starts[i+1]
        rows.append({'Fase':name,'Ambang GDD':float(p['gdd_fase'][i]),'GDD kumulatif akhir':float(thresholds[i+1]),
          'Mulai':fmt(begin),'Tanggal ambang tercapai':fmt(reach),
          'Status':'Selesai' if i+1 < phase_now else ('Berjalan' if i+1 == phase_now else 'Akan datang'),
          'Sisa GDD':max(0.,float(thresholds[i+1]-cumulative[n_obs-1]))})
    horizon=[]
    for h in [7,14,30]:
        ix=n_obs-1+h
        ph=int(np.searchsorted(thresholds,cumulative[ix],side='right'))
        horizon.append({'Horizon':f'+{h} hari','Tanggal':dates[ix].strftime('%d %b %Y'),
          'GDD kumulatif':float(cumulative[ix]),'Fase':'Siap panen' if ph>=5 else PHASES[max(0,ph-1)],'Sumber suhu':source[ix]})
    phase_label = 'Siap panen' if phase_now >= 5 else PHASES[phase_now-1]
    next_idx = starts[phase_now] if phase_now < 5 else None
    return {'dates':dates,'cum':cumulative,'source':source,'n_obs':n_obs,'phase_now':phase_label,
      'cum_now':float(cumulative[n_obs-1]),'next_date':dates[next_idx] if next_idx is not None else None,
      'days_left':int((dates[next_idx]-ref).days) if next_idx is not None else None,
      'mean_gdd':avg,'n_avg':n_avg,'phase_table':pd.DataFrame(rows),'horizon_table':pd.DataFrame(horizon),
      'n_forecast_data':int(np.sum(source[n_obs:n_obs+30] != 'rata-rata'))}

def parameter_table(p, region):
    rows = [
      ('Wilayah', f'Default parameter terpisah per wilayah. Wilayah awal: Tapanuli Utara.'),
      ('Lat, Alt, tinggi angin', f"Tapanuli Utara: 2,2614° LU dan elevasi 925 m; Banyumas: 7,53° LS dan elevasi 1.550 m. Elevasi merupakan titik tengah rentang yang dicantumkan di app.R; tinggi ukur angin default 2 m. [VERIFIKASI]"),
      ('Tb dan GDD harian', 'Tb = 10°C. GDD harian = maks(0, (Tmax + Tmin)/2 − Tb), tanpa batas atas. Akumulasi dimulai dengan GDD kumulatif hari pertama = 0.'),
      ('Ambang GDD 4 fase', '260, 510, 1.260, dan 850°C.hari (total 2.880°C.hari). Perpindahan fase dan panen ditentukan oleh akumulasi GDD, bukan umur kalender tetap.'),
      ('k, RUE, SLA', 'k = 0,78; RUE = 1,64 g BK/MJ radiasi global; SLA = 242,613 cm²/g.'),
      ('kg dan km', 'kg = 0,11; km = 0,0005. Respirasi pemeliharaan memakai Q10 = 2 dan suhu acuan 20°C.'),
      ('Partisi BK baru per fase', 'Urutan daun/batang/akar/umbi: Fase 1 = 0,45/0,30/0,25/0; Fase 2 = 0,45/0,30/0,20/0,05; Fase 3 = 0,21/0,23/0,06/0,50; Fase 4 = 0,10/0,15/0,05/0,70. Jumlah tiap fase harus 1.'),
      ('Kc per fase', 'Kc init/dev/mid/late = 0,30/0,55/0,80/0,55. Kc berganti mengikuti fase GDD.'),
      ('KL, TLP, KAT awal, runoff, intersepsi, Zr', 'KL = 0,40; TLP = 0,0455; KAT awal = 0,3245; fraksi limpasan = 0,40; koefisien intersepsi = 0,4233; LAI maksimum intersepsi = 3; Zr = 600 mm. KL, TLP, dan KAT awal merupakan asumsi awal di app.R.'),
      ('Evaporasi tanah', 'Model Ritchie dua tahap: U = 8 mm; alpha = 3,5; infiltrasi reset = 5 mm.'),
      ('Kondisi awal', 'LAI = 0,89; daun = 82,73; batang = 520,11; akar = 3,37; umbi = 950,45 g BK/m². LAI awal digunakan pada hari pertama; berikutnya dihitung dari biomassa daun × SLA.'),
      ('Gugur daun (sen_daun)', 'Proporsi biomassa daun setelah alokasi dan respirasi yang gugur setiap hari. Nilai 0 berarti tidak ada gugur daun; appkalib.R membatasi 0 ≤ sen_daun < 1.'),
      ('Kadar air umbi', 'Default 65% bobot segar. Umbi basah = umbi kering / (1 − KA). Tidak memengaruhi dinamika biomassa, hanya konversi produktivitas basah. [VERIFIKASI]'),
      ('Data iklim', 'Data CSV harian 2014–2018 yang disertakan pengguna. Data iklim setelah tanggal tanam dipotong saat ambang total GDD tercapai.'),
    ]
    return pd.DataFrame(rows, columns=['Parameter','Sumber dan status'])

# ---------- Sidebar: region, weather, and all parameters ----------
st.sidebar.markdown('## 🌱 Cassava Growth Lab')
st.sidebar.caption('Simulasi Pertumbuhan Singkong')
region_options = ['Tapanuli Utara', 'Banyumas', 'Lainnya (sesuaikan dengan data dan daerah masing-masing)']
region = st.sidebar.selectbox('Wilayah simulasi', region_options, index=0, key='region_select')

# Region-specific landscape backgrounds. Put the matching image files beside app.py.
BACKGROUND_FILES = {
    'Tapanuli Utara': 'background_tapanuli_hd.jpg',
    'Banyumas': 'background_banyumas_hd.jpg',
}
bg_candidate = ROOT / BACKGROUND_FILES.get(region, '') if region in BACKGROUND_FILES else None
bg_path = bg_candidate if bg_candidate is not None and bg_candidate.exists() else None
if bg_path is not None:
    bg_mime = 'image/png' if bg_path.suffix.lower() == '.png' else ('image/webp' if bg_path.suffix.lower() == '.webp' else 'image/jpeg')
    bg_data = base64.b64encode(bg_path.read_bytes()).decode('ascii')
    bg_url = f'data:{bg_mime};base64,{bg_data}'
    background_layer = f'linear-gradient(115deg, rgba(5,24,19,.82), rgba(9,37,29,.62) 48%, rgba(7,27,22,.78)), url("{bg_url}")'
else:
    background_layer = 'radial-gradient(circle at 78% 18%, rgba(105,145,91,.45), transparent 34%), linear-gradient(135deg,#102b23,#234d3a 52%,#132e26)'

st.markdown(f'''<style>
/* Full-screen landscape + dark veil for readable white typography */
.stApp {{ background: {background_layer} center center / cover fixed no-repeat !important; color:#fff !important; }}
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stMainBlockContainer"] {{ background:transparent !important; }}
[data-testid="stHeader"] {{ background:rgba(8,27,22,.28) !important; }}
[data-testid="stSidebar"] {{ background:rgba(8,30,24,.66) !important; backdrop-filter:blur(18px); border-right:1px solid rgba(255,255,255,.18); }}
[data-testid="stSidebar"] * {{ color:#fff !important; }}
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="input"] > div,
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea {{ background:rgba(255,255,255,.13) !important; color:#fff !important; border:1px solid rgba(255,255,255,.25) !important; }}
[data-testid="stSidebar"] [data-baseweb="select"] svg {{ fill:#fff !important; }}
[data-testid="stSidebar"] [data-testid="stExpander"] {{ background:rgba(255,255,255,.075) !important; border:1px solid rgba(255,255,255,.22) !important; border-radius:16px !important; }}
[data-testid="stSidebar"] [data-testid="stExpander"] details,
[data-testid="stSidebar"] [data-testid="stExpander"] details > div,
[data-testid="stSidebar"] [data-testid="stExpander"] summary {{ background:transparent !important; }}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {{ background:rgba(255,255,255,.10) !important; border:1px dashed rgba(255,255,255,.4) !important; }}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button {{ background:rgba(255,255,255,.18) !important; color:#fff !important; border:1px solid rgba(255,255,255,.3) !important; }}
[data-testid="stSidebar"] [data-testid="stAlert"] {{ background:rgba(255,255,255,.11) !important; border:1px solid rgba(255,255,255,.18) !important; }}
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li, label, .stCaption,
[data-testid="stCaptionContainer"], [data-testid="stMetricLabel"] p {{ color:#fff !important; }}
.hero {{ background:rgba(255,255,255,.13) !important; border:1px solid rgba(255,255,255,.25) !important; backdrop-filter:blur(18px); box-shadow:0 14px 42px rgba(0,0,0,.20) !important; }}
.hero h1,.hero p,.hero .eyebrow {{ color:#fff !important; }}
.kpi, [data-testid="stMetric"], [data-testid="stExpander"],
[data-testid="stDataFrame"], [data-testid="stTable"] {{ background:rgba(255,255,255,.14) !important; border:1px solid rgba(255,255,255,.23) !important; border-radius:16px !important; backdrop-filter:blur(16px); box-shadow:0 8px 28px rgba(0,0,0,.12); }}
.kpi-label,.kpi-value,.kpi-sub {{ color:#fff !important; }}
.kpi-value {{ text-shadow:0 2px 10px rgba(0,0,0,.18); }}
.section-title {{ color:#fff !important; text-shadow:0 2px 10px rgba(0,0,0,.28); }}
.note {{ background:rgba(255,255,255,.14) !important; color:#fff !important; border-left:4px solid #d7c27d !important; backdrop-filter:blur(14px); }}
[data-testid="stTabs"] {{ background:rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.17); border-radius:14px; padding:5px 10px 0; backdrop-filter:blur(14px); }}
[data-testid="stTabs"] button, [data-testid="stTabs"] button p {{ color:#fff !important; }}
[data-testid="stTabs"] button[aria-selected="true"] {{ color:#fff !important; border-bottom-color:#e0c778 !important; }}
.stButton>button,.stDownloadButton>button {{ background:rgba(255,255,255,.17) !important; color:#fff !important; border:1px solid rgba(255,255,255,.35) !important; border-radius:11px !important; }}
.stButton>button:hover,.stDownloadButton>button:hover {{ background:rgba(255,255,255,.27) !important; border-color:#e0c778 !important; }}
.stTextInput input,.stNumberInput input,.stDateInput input,.stTextArea textarea,
[data-baseweb="select"] > div {{ background:rgba(255,255,255,.14) !important; color:#fff !important; border:1px solid rgba(255,255,255,.28) !important; }}
[data-baseweb="select"] *, [data-testid="stDateInput"] *, [data-testid="stNumberInput"] * {{ color:#fff !important; }}
[data-testid="stAlert"] {{ background:rgba(255,255,255,.13) !important; color:#fff !important; border:1px solid rgba(255,255,255,.2) !important; }}
/* Keep Plotly canvases visually transparent over the glass cards */
div[data-testid="stPlotlyChart"] {{ background:rgba(255,255,255,.12) !important; border:1px solid rgba(255,255,255,.20); border-radius:16px; padding:8px; backdrop-filter:blur(12px); }}
div.js-plotly-plot, div.js-plotly-plot .plot-container, div.js-plotly-plot .svg-container,
div.js-plotly-plot .plotly, div.js-plotly-plot .plotly .main-svg {{ background:transparent !important; }}
[data-testid="stMainBlockContainer"] {{ color:#fff !important; }}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] > div {{ color:#fff; }}
[data-testid="stMainBlockContainer"] [data-testid="stDataFrame"],
[data-testid="stMainBlockContainer"] [data-testid="stTable"] {{ background:rgba(255,255,255,.14) !important; }}
[data-testid="stMainBlockContainer"] [data-testid="stExpander"] summary {{ color:#fff !important; }}
[data-testid="stMainBlockContainer"] [data-testid="stExpander"] details {{ background:rgba(255,255,255,.08) !important; }}
[data-testid="stMainBlockContainer"] [data-testid="stExpander"] details * {{ color:#fff; }}

/* Final contrast pass: keep every label readable on the glass background */
.team-tag {{
  display:inline-block; margin-top:14px; padding:7px 12px;
  border:1px solid rgba(255,255,255,.42); border-radius:999px;
  background:rgba(255,255,255,.16); color:#fff !important;
  font-size:.72rem; font-weight:800; letter-spacing:.13em;
}}
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *,
[data-testid="stSidebar"] [data-testid="stExpander"] summary,
[data-testid="stSidebar"] [data-testid="stExpander"] summary * {{
  color:#fff !important; text-shadow:0 1px 3px rgba(0,0,0,.55) !important;
}}
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [data-baseweb="select"] input,
[data-testid="stSidebar"] [data-testid="stNumberInput"] button,
[data-testid="stSidebar"] [data-testid="stDateInput"] button {{
  color:#17392d !important; -webkit-text-fill-color:#17392d !important;
  background:rgba(255,255,255,.94) !important;
}}
[data-testid="stSidebar"] [data-testid="stNumberInput"] input,
[data-testid="stSidebar"] [data-testid="stDateInput"] input {{
  color:#17392d !important; -webkit-text-fill-color:#17392d !important;
  background:rgba(255,255,255,.96) !important;
}}
[data-testid="stSidebar"] [data-testid="stSuccess"],
[data-testid="stSidebar"] [data-testid="stInfo"],
[data-testid="stSidebar"] [data-testid="stWarning"],
[data-testid="stSidebar"] [data-testid="stError"] {{
  background:rgba(4,28,20,.86) !important; color:#fff !important;
  border:1px solid rgba(255,255,255,.3) !important;
}}
[data-testid="stSidebar"] [data-testid="stSuccess"] *,
[data-testid="stSidebar"] [data-testid="stInfo"] *,
[data-testid="stSidebar"] [data-testid="stWarning"] *,
[data-testid="stSidebar"] [data-testid="stError"] * {{
  color:#fff !important;
}}
[data-testid="stMainBlockContainer"] p,
[data-testid="stMainBlockContainer"] li,
[data-testid="stMainBlockContainer"] label,
[data-testid="stMainBlockContainer"] [data-testid="stCaptionContainer"],
[data-testid="stMainBlockContainer"] [data-testid="stWidgetLabel"] * {{
  color:#fff !important; text-shadow:0 1px 3px rgba(0,0,0,.52);
}}
[data-testid="stMainBlockContainer"] [data-testid="stMetricValue"],
[data-testid="stMainBlockContainer"] .kpi-value {{
  color:#fff !important; text-shadow:0 2px 8px rgba(0,0,0,.58) !important;
}}
[data-testid="stMainBlockContainer"] input,
[data-testid="stMainBlockContainer"] textarea,
[data-testid="stMainBlockContainer"] [data-baseweb="select"] input {{
  color:#17392d !important; -webkit-text-fill-color:#17392d !important;
  background:rgba(255,255,255,.96) !important;
}}
/* Sidebar widget contrast refinements: date input, number steppers, uploader help text */
[data-testid="stSidebar"] [data-testid="stDateInput"] input {{
  background:#ffffff !important;
  color:#17392d !important;
  -webkit-text-fill-color:#17392d !important;
  border:1px solid rgba(255,255,255,.75) !important;
}}
[data-testid="stSidebar"] [data-testid="stDateInput"] button,
[data-testid="stSidebar"] [data-testid="stDateInput"] button svg,
[data-testid="stSidebar"] [data-testid="stDateInput"] svg {{
  color:#17392d !important;
  fill:#17392d !important;
  stroke:#17392d !important;
}}
[data-testid="stSidebar"] [data-testid="stNumberInput"] button {{
  background:#173d30 !important;
  border:1px solid rgba(255,255,255,.28) !important;
}}
[data-testid="stSidebar"] [data-testid="stNumberInput"] button *,
[data-testid="stSidebar"] [data-testid="stNumberInput"] button svg {{
  color:#ffffff !important;
  fill:#ffffff !important;
  stroke:#ffffff !important;
}}
[data-testid="stSidebar"] [data-testid="stFileUploader"] small,
[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [data-testid="stFileUploader"] p {{
  color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important;
  opacity:1 !important;
}}
/* File uploader: make the file-size and accepted-format hint white */
[data-testid="stSidebar"] [data-testid="stFileUploader"] small,
[data-testid="stSidebar"] [data-testid="stFileUploader"] small *,
[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stCaptionContainer"] *,
[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stMarkdownContainer"] * {{
  color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important;
  opacity:1 !important;
}}

/* Date picker: white date field, black calendar button, white calendar icon */
[data-testid="stSidebar"] [data-testid="stDateInput"] input {{
  background:#ffffff !important;
  color:#17392d !important;
  -webkit-text-fill-color:#17392d !important;
}}
[data-testid="stSidebar"] [data-testid="stDateInput"] button {{
  background:#000000 !important;
  border:1px solid #000000 !important;
}}
[data-testid="stSidebar"] [data-testid="stDateInput"] button svg,
[data-testid="stSidebar"] [data-testid="stDateInput"] button svg *,
[data-testid="stSidebar"] [data-testid="stDateInput"] button path {{
  color:#ffffff !important;
  fill:#ffffff !important;
  stroke:#ffffff !important;
}}

/* Pop-up menus opened by selectboxes */
[data-baseweb="popover"] *, [role="listbox"] *, [role="option"] {{
  color:#17392d !important; background-color:#fff !important;
}}

/* === FINAL FIX: uploader hint and sidebar date picker === */
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"],
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"] *,
[data-testid="stSidebar"] [data-testid="stFileUploader"] small,
[data-testid="stSidebar"] [data-testid="stFileUploader"] small *,
[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stCaptionContainer"] *,
[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stMarkdownContainer"] * {{
  color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important;
  opacity:1 !important;
}}

/* Force the complete date field and its wrapper to white */
[data-testid="stSidebar"] [data-testid="stDateInput"] [data-baseweb="input"],
[data-testid="stSidebar"] [data-testid="stDateInput"] [data-baseweb="input"] > div,
[data-testid="stSidebar"] [data-testid="stDateInput"] input {{
  background:#ffffff !important;
  background-color:#ffffff !important;
  color:#17392d !important;
  -webkit-text-fill-color:#17392d !important;
  border-color:#d5dfd4 !important;
}}

/* Black calendar button */
[data-testid="stSidebar"] [data-testid="stDateInput"] button,
[data-testid="stSidebar"] [data-testid="stDateInput"] [role="button"] {{
  background:#000000 !important;
  background-color:#000000 !important;
  border-color:#000000 !important;
  color:#ffffff !important;
}}

/* White calendar symbol */
[data-testid="stSidebar"] [data-testid="stDateInput"] button svg,
[data-testid="stSidebar"] [data-testid="stDateInput"] button svg *,
[data-testid="stSidebar"] [data-testid="stDateInput"] [role="button"] svg,
[data-testid="stSidebar"] [data-testid="stDateInput"] [role="button"] svg *,
[data-testid="stSidebar"] [data-testid="stDateInput"] button path {{
  color:#ffffff !important;
  fill:#ffffff !important;
  stroke:#ffffff !important;
}}

/* === DATE INPUT OVERRIDE: enforce requested colors in Streamlit sidebar === */
[data-testid="stSidebar"] div[data-testid="stDateInput"] div[data-baseweb="input"],
[data-testid="stSidebar"] div[data-testid="stDateInput"] div[data-baseweb="input"] > div,
[data-testid="stSidebar"] div[data-testid="stDateInput"] div[data-baseweb="input"] input,
[data-testid="stSidebar"] div[data-testid="stDateInput"] input {{
  background: #ffffff !important;
  background-color: #ffffff !important;
  color: #17392d !important;
  -webkit-text-fill-color: #17392d !important;
  opacity: 1 !important;
}}
[data-testid="stSidebar"] div[data-testid="stDateInput"] button,
[data-testid="stSidebar"] div[data-testid="stDateInput"] [role="button"] {{
  background: #000000 !important;
  background-color: #000000 !important;
  color: #ffffff !important;
  border: 1px solid #000000 !important;
  box-shadow: none !important;
}}
[data-testid="stSidebar"] div[data-testid="stDateInput"] button svg,
[data-testid="stSidebar"] div[data-testid="stDateInput"] button svg *,
[data-testid="stSidebar"] div[data-testid="stDateInput"] [role="button"] svg,
[data-testid="stSidebar"] div[data-testid="stDateInput"] [role="button"] svg *,
[data-testid="stSidebar"] div[data-testid="stDateInput"] button path {{
  color: #ffffff !important;
  fill: #ffffff !important;
  stroke: #ffffff !important;
}}

</style>''', unsafe_allow_html=True)
# Untuk wilayah khusus, gunakan setelan awal Banyumas sebagai titik awal yang dapat diedit.
p0 = defaults(region if region in ('Tapanuli Utara', 'Banyumas') else 'Banyumas')
with st.sidebar.expander('Data iklim', expanded=True) as data_panel:
    default_weather = WEATHER_FILES.get(region)
    if default_weather is not None:
        data_panel.caption(f"Data bawaan: {default_weather.name}")
        upload_label = 'Ganti dengan CSV / Excel lain (opsional)'
        upload_help = 'Unggah data iklim untuk wilayah pilihan jika ingin mengganti data bawaan.'
    else:
        data_panel.caption('Wilayah khusus: unggah data iklim harian untuk daerah yang kamu pilih.')
        upload_label = 'Unggah data iklim wilayah lainnya (wajib)'
        upload_help = 'Gunakan data harian dengan kolom tanggal, suhu maksimum/minimum, curah hujan, radiasi, kelembapan, dan angin sesuai format model.'
    upload = data_panel.file_uploader(upload_label, type=['csv','xlsx','xls'], key='weather_upload', help=upload_help)
    try:
        if upload is not None:
            weather = read_weather(upload)
            weather_source = upload.name
        elif default_weather is not None:
            weather = read_weather(default_weather)
            weather_source = default_weather.name
        else:
            weather = None
            weather_source = 'Belum diunggah'
        if weather is not None:
            data_panel.success(f'{len(weather):,} hari · {weather.tgl.min():%d %b %Y} – {weather.tgl.max():%d %b %Y}')
        else:
            data_panel.warning('Unggah data iklim untuk mengaktifkan simulasi wilayah lainnya.')
    except Exception as exc:
        weather = None; weather_source = '—'; data_panel.error(f'Data iklim tidak dapat dibaca: {exc}')

# Namespaced widget keys allow region defaults to load independently.
def num(key, label, step=1., min_value=None, max_value=None, fmt='%.4f', container=None):
    val=float(p0[key])
    kwargs={'label':label,'value':val,'step':float(step),'format':fmt,'key':f'{region}_{key}'}
    if min_value is not None: kwargs['min_value']=float(min_value)
    if max_value is not None: kwargs['max_value']=float(max_value)
    target = container if container is not None else st.sidebar
    return target.number_input(**kwargs)

with st.sidebar.expander('Kalender & lokasi', expanded=True) as calendar_panel:
    default_plant = pd.Timestamp(p0['tgl_tanam']).date()
    p0['tgl_tanam'] = calendar_panel.date_input('Tanggal tanam', value=default_plant, key=f'{region}_tgl_tanam')
    p0['Lat'] = num('Lat','Lintang (°)',.1,-90,90,'%.4f',calendar_panel)
    p0['Alt'] = num('Alt','Elevasi (m)',10,-400,4999,'%.1f',calendar_panel)
    p0['tinggi_angin'] = num('tinggi_angin','Tinggi ukur angin (m)',.1,.21,24.9,'%.2f',calendar_panel)

with st.sidebar.expander('Fenologi & perkembangan · GDD', expanded=False) as phenology_panel:
    p0['tb'] = num('tb','Suhu dasar Tb (°C)',.5,-10,35,'%.2f',phenology_panel)
    cols=phenology_panel.columns(2)
    p0['gdd_fase']=[cols[i%2].number_input(f'Ambang GDD fase {i+1}',min_value=1.,value=float(v),step=10.,key=f'{region}_gdd_{i}') for i,v in enumerate(p0['gdd_fase'])]

with st.sidebar.expander('Pertumbuhan & respirasi', expanded=False) as growth_panel:
    for key,label,step,mn in [('k','Koefisien pemadaman k',.01,.0001),('sla','SLA (cm²/g)',1,.0001),('rue','RUE (g BK/MJ)',.05,.0001),('kg','Respirasi pertumbuhan kg',.01,0),('km','Respirasi pemeliharaan km',.0001,0)]:
        p0[key]=num(key,label,step,mn,None,'%.5f' if step<.001 else '%.4f',growth_panel)

with st.sidebar.expander('Kondisi awal tanaman', expanded=False) as initial_panel:
    for key,label,step,mn in [('LAI_awal','LAI awal',.01,.0001),('wdaun_awal','Daun awal (g BK/m²)',1,.0001),('wbatang_awal','Batang awal (g BK/m²)',1,0),('wakar_awal','Akar awal (g BK/m²)',.5,0),('wumbi_awal','Umbi awal (g BK/m²)',1,0)]:
        p0[key]=num(key,label,step,mn,None,'%.4f',initial_panel)

with st.sidebar.expander('Alokasi biomassa per fase', expanded=False) as partition_panel:
    partition_panel.caption('Urutan kolom: daun, batang, akar, umbi. Jumlah setiap baris wajib = 1.')
    part=[]
    for i,row in enumerate(np.asarray(p0['partisi'])):
        partition_panel.markdown(f'**Fase {i+1}**')
        cs=partition_panel.columns(4)
        part.append([cs[j].number_input(['Daun','Batang','Akar','Umbi'][j],min_value=0.,max_value=1.,value=float(row[j]),step=.05,key=f'{region}_part_{i}_{j}') for j in range(4)])
    p0['partisi']=np.asarray(part,dtype=float)
    if partition_panel.button('Normalkan partisi tiap fase',use_container_width=True):
        for i,row in enumerate(p0['partisi']):
            total=row.sum()
            if total>0:
                for j,v in enumerate(row): st.session_state[f'{region}_part_{i}_{j}']=float(v/total)
        st.rerun()

with st.sidebar.expander('Neraca air & evapotranspirasi', expanded=False) as water_panel:
    for key,label,step,mn,mx in [
      ('KATawal','KAT awal (m³/m³)',.005,0,1),('KL','Kapasitas lapang KL',.005,0,1),('TLP','Titik layu permanen TLP',.005,0,1),
      ('Zr','Kedalaman akar Zr (mm)',10,.1,None),('runoff_frac','Fraksi limpasan',.01,0,.9999),('coef_Ic','Koefisien intersepsi',.01,0,None),
      ('LAI_maks_Ic','LAI maksimum intersepsi',.1,.0001,None),('U','Ambang evaporasi tahap 1 U (mm)',.5,.0001,None),
      ('alpha','Koefisien evaporasi tahap 2 alpha',.1,.0001,None),('reset_hujan','Infiltrasi reset evaporasi (mm)',.5,.0001,None)]:
        p0[key]=num(key,label,step,mn,mx,'%.5f',water_panel)
    water_panel.markdown('**Koefisien tanaman (Kc) FAO-56 per fase**')
    kc_cols=water_panel.columns(2)
    p0['kc_fase']=[kc_cols[i%2].number_input(['Kc init','Kc dev','Kc mid','Kc late'][i],min_value=.0001,value=float(v),step=.05,key=f'{region}_kc_{i}') for i,v in enumerate(p0['kc_fase'])]

with st.sidebar.expander('Gugur daun & produktivitas umbi', expanded=False) as yield_panel:
    yield_panel.caption('Gugur daun mengurangi biomassa daun hidup setelah alokasi pertumbuhan dan respirasi. Nilai 0 menonaktifkan proses gugur daun.')
    p0['sen_daun']=num('sen_daun','Laju gugur daun (per hari)',.001,0,.999,'%.4f',yield_panel)
    yield_panel.caption('Kadar air digunakan untuk mengonversi bobot umbi kering menjadi bobot umbi basah.')
    p0['KA_umbi']=num('KA_umbi','Kadar air umbi (%)',1,.01,94.99,'%.4f',yield_panel)

st.markdown('''<div class="hero"><div class="eyebrow">Applied agrometeorology · Crop modelling</div><h1>Simulasi Pertumbuhan Singkong</h1><p>Simulasi fenologi, pertumbuhan biomassa, neraca air, dan produktivitas singkong berdasarkan data iklim harian.</p><div class="team-tag">KELOMPOK 2 · MSP 2026</div></div>''',unsafe_allow_html=True)
if weather is None:
    st.error('Perbaiki file data iklim sebelum menjalankan simulasi.'); st.stop()

# Run every rerun so parameter edits are immediately reflected; expensive analyses are button-triggered.
try:
    result = simulate(p0, weather)
    st.session_state['latest_result'] = result
    st.session_state['latest_params'] = copy.deepcopy(p0)
except Exception as exc:
    st.error(f'Simulasi tidak dapat dijalankan: {exc}')
    st.info('Periksa tanggal tanam, kelengkapan data hingga panen, rentang parameter, dan jumlah partisi setiap fase.')
    st.stop()

res=result; final=res.iloc[-1]; summ=summary(res)

# ---------- Overview KPIs ----------
metrics=[
 ('UMBI BASAH',f"{summ['basah']:.2f}",'ton/ha · bobot segar'),
 ('UMBI KERING',f"{summ['kering']:.2f}",'ton BK/ha'),
 ('UMUR PANEN',f"{int(summ['hst'])}",'hari setelah tanam'),
 ('TANGGAL PANEN',summ['tanggal'].strftime('%d %b %Y'),'saat GDD total tercapai'),
 ('BIOMASSA TOTAL',f"{summ['total']:.2f}",'ton BK/ha'),
 ('INDEKS PANEN',f"{summ['ip']:.3f}",'proporsi biomassa umbi'),
 ('LAI MAKSIMUM',f"{summ['lai']:.2f}",'leaf area index'),
]
for start in [0,4]:
    cc=st.columns(4)
    for col,item in zip(cc,metrics[start:start+4]):
        col.markdown(f'<div class="kpi"><div class="kpi-label">{item[0]}</div><div class="kpi-value">{item[1]}</div><div class="kpi-sub">{item[2]}</div></div>',unsafe_allow_html=True)
st.caption(f"Wilayah: {region} · Data: {weather_source} · Periode simulasi: {res.Tanggal.min():%d %b %Y}–{res.Tanggal.max():%d %b %Y} · {len(res):,} hari")

# ---------- Main navigation ----------
tabs=st.tabs(['Ringkasan','Fenologi & prediksi fase','Pertumbuhan','Neraca air','Produktivitas','Bandingkan skenario','Analisis sensitivitas','Data harian','Catatan parameter'])
with tabs[0]:
    st.markdown('<div class="section-title">Lintasan simulasi tanaman</div>',unsafe_allow_html=True)
    st.plotly_chart(px.area(res,x='Tanggal',y='GDD_kumul',color='Fase',title='Akumulasi GDD dan fase tanaman'), use_container_width=True, key="cassava_plot_01")
    a,b=st.columns(2)
    a.plotly_chart(px.line(res,x='Tanggal',y=['Daun','Batang','Akar','Umbi'],title='Biomassa organ (g BK/m²)'), use_container_width=True, key="cassava_plot_02")
    b.plotly_chart(px.line(res,x='Tanggal',y='KAT',title='Kadar air tanah (m³/m³)'), use_container_width=True, key="cassava_plot_03")
    st.markdown('<div class="note">Hasil merupakan keluaran simulasi, bukan pengukuran lapangan. Produktivitas perlu ditafsirkan dengan memperhatikan asumsi parameter dan validasi terhadap observasi.</div>',unsafe_allow_html=True)

with tabs[1]:
    st.markdown('<div class="section-title">Perkembangan termal tanaman</div>',unsafe_allow_html=True)
    c1,c2=st.columns(2)
    c1.plotly_chart(px.line(res,x='Tanggal',y='GDD_hari',title='GDD harian (°C.hari)'), use_container_width=True, key="cassava_plot_04")
    c2.plotly_chart(px.line(res,x='Tanggal',y='GDD_kumul',title='GDD kumulatif (°C.hari)'), use_container_width=True, key="cassava_plot_05")
    c1,c2=st.columns(2)
    c1.plotly_chart(px.line(res,x='Tanggal',y=['Tmax','Tmin','Suhu'],title='Suhu maksimum, minimum, dan rata-rata (°C)'), use_container_width=True, key="cassava_plot_06")
    c2.plotly_chart(px.line(res,x='Tanggal',y='Kc',title='Perubahan Kc mengikuti fase GDD'), use_container_width=True, key="cassava_plot_07")
    st.dataframe(res.groupby(['Fase','FaseNo'],as_index=False).agg(Hari=('HST','count'),Tanggal_mulai=('Tanggal','min'),Tanggal_akhir=('Tanggal','max'),GDD_akhir=('GDD_kumul','max')),use_container_width=True,hide_index=True)
    st.metric('Total GDD saat panen',f"{final.GDD_kumul:.1f} °C.hari")
    st.divider(); st.markdown('#### Prediksi transisi fase')
    default_ref=min(pd.Timestamp(p0['tgl_tanam'])+pd.Timedelta(days=60),weather.tgl.max()).date()
    ref=st.date_input('Tanggal acuan prediksi',value=default_ref,key='prediction_reference')
    n_avg=st.number_input('Rata-rata GDD jika data iklim setelah tanggal acuan habis (hari)',min_value=3,max_value=60,value=14,key='prediction_average')
    try:
        pred=predict_phases(weather,p0,ref,int(n_avg))
        c1,c2,c3=st.columns(3)
        c1.metric('Fase pada tanggal acuan',pred['phase_now'])
        c2.metric('GDD kumulatif',f"{pred['cum_now']:.1f} °C.hari")
        c3.metric('Rata-rata GDD harian',f"{pred['mean_gdd']:.2f} °C.hari/hari")
        if pred['next_date'] is not None:
            c1,c2=st.columns(2); c1.metric('Estimasi transisi berikutnya',pred['next_date'].strftime('%d %b %Y')); c2.metric('Perkiraan waktu',f"{pred['days_left']} hari lagi")
        else: st.success('Ambang GDD total telah tercapai pada tanggal acuan.')
        fig=go.Figure(); ix=pred['n_obs']; end=min(len(pred['dates']),ix+31)
        fig.add_trace(go.Scatter(x=pred['dates'][:ix],y=pred['cum'][:ix],name='Aktual',mode='lines',line=dict(width=3)))
        fig.add_trace(go.Scatter(x=pred['dates'][ix-1:end],y=pred['cum'][ix-1:end],name='Prakiraan/ekstrapolasi',mode='lines',line=dict(width=3,dash='dash')))
        for v in np.cumsum(p0['gdd_fase']): fig.add_hline(y=float(v),line_dash='dot',line_color='#b99b5a')
        fig.add_vline(x=pd.Timestamp(ref),line_dash='dash',line_color='#557da0')
        fig.update_layout(title='GDD aktual dan proyeksi',xaxis_title='Tanggal',yaxis_title='GDD kumulatif (°C.hari)')
        st.plotly_chart(fig, use_container_width=True, key="cassava_plot_08")
        st.markdown('**Status setiap fase**'); st.dataframe(pred['phase_table'],use_container_width=True,hide_index=True)
        st.markdown('**Perkiraan 7, 14, dan 30 hari ke depan**'); st.dataframe(pred['horizon_table'],use_container_width=True,hide_index=True)
        st.caption(f"Dari 30 hari ke depan, {pred['n_forecast_data']} hari menggunakan data iklim yang tersedia setelah tanggal acuan; sisanya menggunakan rerata GDD {int(n_avg)} hari terakhir. Data setelah tanggal acuan pada file historis bukan prakiraan cuaca operasional.")
    except Exception as exc: st.warning(f'Prediksi fase belum dapat dihitung: {exc}')

with tabs[2]:
    st.markdown('<div class="section-title">Pertumbuhan dan akumulasi biomassa</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    a.plotly_chart(px.area(res,x='Tanggal',y=ORGANS,title='Biomassa organ (g BK/m²)'), use_container_width=True, key="cassava_plot_09")
    b.plotly_chart(px.line(res,x='Tanggal',y='LAI',title='Leaf Area Index (LAI)'), use_container_width=True, key="cassava_plot_10")
    a,b=st.columns(2)
    a.plotly_chart(px.line(res,x='Tanggal',y=['Bp','Ba','Rg','Rm'],title='Produksi potensial, aktual, dan respirasi (g BK/m²/hari)'), use_container_width=True, key="cassava_plot_11")
    part_df=pd.DataFrame(p0['partisi'],columns=ORGANS,index=PHASES).reset_index(names='Fase').melt(id_vars='Fase',var_name='Organ',value_name='Proporsi')
    b.plotly_chart(px.bar(part_df,x='Fase',y='Proporsi',color='Organ',barmode='stack',title='Partisi biomassa baru per fase'), use_container_width=True, key="cassava_plot_12")
    st.caption('Bp = biomassa potensial; Ba = biomassa aktual setelah faktor cekaman air (WDF); Rg = respirasi pertumbuhan; Rm = respirasi pemeliharaan.')

with tabs[3]:
    st.markdown('<div class="section-title">Dinamika air tanah dan evapotranspirasi</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    a.plotly_chart(px.line(res,x='Tanggal',y='KAT',title='Kadar air tanah (m³/m³)'), use_container_width=True, key="cassava_plot_13")
    b.plotly_chart(px.line(res,x='Tanggal',y=['ETc','Em','Ea','Tm','Ta','ETa'],title='Komponen evapotranspirasi (mm/hari)'), use_container_width=True, key="cassava_plot_14")
    a,b=st.columns(2)
    a.plotly_chart(px.bar(res,x='Tanggal',y=['CH','Intersepsi','Runoff','Infiltrasi','Perkolasi'],title='Hujan dan komponen aliran air (mm/hari)'), use_container_width=True, key="cassava_plot_15")
    b.plotly_chart(px.line(res,x='Tanggal',y='WDF',title='Water deficit factor (WDF)'), use_container_width=True, key="cassava_plot_16")
    st.metric('Residu maksimum neraca air',f"{res.ResiduAir_mm.abs().max():.3g} mm")
    st.caption('Simpanan air tanah dihitung dari KAT awal dan kedalaman akar. WDF membatasi transpirasi aktual dan biomassa aktual.')

with tabs[4]:
    st.markdown('<div class="section-title">Produktivitas dan efisiensi penggunaan air</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    a.plotly_chart(px.line(res,x='Tanggal',y=['ProdDaun_tonBK_ha','ProdBatang_tonBK_ha','ProdAkar_tonBK_ha','ProdUmbi_tonBK_ha'],title='Produktivitas organ (ton BK/ha)'), use_container_width=True, key="cassava_plot_17")
    b.plotly_chart(px.line(res,x='Tanggal',y='ProdUmbiBasah_ton_ha',title='Produktivitas umbi basah (ton/ha)'), use_container_width=True, key="cassava_plot_18")
    a,b=st.columns(2)
    a.plotly_chart(px.line(res,x='Tanggal',y='IndeksPanen',title='Perkembangan indeks panen'), use_container_width=True, key="cassava_plot_19")
    b.plotly_chart(px.line(res,x='Tanggal',y='WUE_gL',title='Water use efficiency (g BK/L air)'), use_container_width=True, key="cassava_plot_20")
    st.caption('Umbi basah dihitung dari bobot kering dan kadar air umbi yang diasumsikan. WUE harian = kenaikan biomassa total / ETa harian.')

with tabs[5]:
    st.markdown('<div class="section-title">Bandingkan hasil antar skenario</div>',unsafe_allow_html=True)
    sc1,sc2=st.columns([3,1])
    scenario_name=sc1.text_input('Nama skenario saat ini',value=f'{region} · skenario {len(st.session_state.get("scenarios",[]))+1}',key='scenario_name')
    if sc2.button('Simpan skenario saat ini',type='primary',use_container_width=True):
        st.session_state.setdefault('scenarios',[]).append({'name':scenario_name.strip() or f'Skenario {len(st.session_state.get("scenarios",[]))+1}','region':region,'params':copy.deepcopy(p0),'df':res.copy()})
        st.success('Skenario berhasil disimpan di sesi aplikasi ini.')
    scenarios=st.session_state.get('scenarios',[])
    if scenarios:
        options=[f"{i+1}. {s['name']} ({s['region']})" for i,s in enumerate(scenarios)]
        remove=st.multiselect('Pilih skenario yang akan dihapus',options,key='remove_scenarios')
        c1,c2=st.columns(2)
        if c1.button('Hapus skenario terpilih'):
            st.session_state['scenarios']=[s for i,s in enumerate(scenarios) if options[i] not in remove]; st.rerun()
        if c2.button('Hapus semua skenario'):
            st.session_state['scenarios']=[]; st.rerun()
        compare=[{'Nama':'Saat ini','df':res,'region':region}]+scenarios
        lines=[]
        for s in compare:
            d=s['df'].copy(); d['Skenario']=s['Nama'] if 'Nama' in s else s['name']; lines.append(d[['Tanggal','ProdTotal_tonBK_ha','ProdUmbi_tonBK_ha','ProdUmbiBasah_ton_ha','Skenario']])
        long=pd.concat(lines,ignore_index=True)
        st.plotly_chart(px.line(long,x='Tanggal',y='ProdTotal_tonBK_ha',color='Skenario',title='Perbandingan biomassa total (ton BK/ha)'), use_container_width=True, key="cassava_plot_21")
        rows=[]
        for s in compare:
            d=s['df']; z=summary(d); rows.append({'Skenario':s.get('Nama',s.get('name')),'Wilayah':s['region'],'HST panen':int(z['hst']),'Tanggal panen':z['tanggal'].strftime('%d-%m-%Y'),'Umbi kering (ton BK/ha)':z['kering'],'Umbi basah (ton/ha)':z['basah'],'Biomassa total (ton BK/ha)':z['total'],'Indeks panen':z['ip'],'LAI maksimum':z['lai']})
        st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
        st.download_button('Unduh ringkasan skenario (CSV)',pd.DataFrame(rows).to_csv(index=False).encode('utf-8-sig'),'perbandingan_skenario.csv','text/csv')
    else: st.info('Belum ada skenario tersimpan. Ubah parameter di panel kiri, lalu simpan hasil untuk membandingkannya dengan skenario lain.')

with tabs[6]:
    st.markdown('<div class="section-title">Uji sensitivitas parameter model</div>',unsafe_allow_html=True)
    st.write('Metode *one-at-a-time*: satu parameter diubah per simulasi, sedangkan parameter lain dipertahankan. Analisis ini menguji kestabilan model, bukan mencari parameter yang paling cocok dengan data observasi.')
    obs_text=st.text_input('Produktivitas observasi (ton umbi basah/ha), opsional; pisahkan dengan koma',value='',key='obs_bps')
    obs=np.asarray([v for v in parse_numbers(obs_text) if v>0],dtype=float)
    sub1,sub2=st.columns([2,1])
    chosen_labels=sub1.multiselect('Parameter yang diuji',list(SENS_PARAMS),default=['Kadar air umbi (%)','Koefisien pemadaman k','SLA','RUE','Respirasi pertumbuhan kg','Respirasi pemeliharaan km','Kapasitas lapang KL','Titik layu permanen TLP','Kc (semua fase)','Ambang GDD (semua fase)'])
    variations=sub2.text_input('Perubahan relatif (%)',value='-20, -10, 10, 20')
    output_label=st.selectbox('Keluaran yang dianalisis',list(SENS_OUTPUTS),index=0)
    if st.button('Jalankan analisis sensitivitas',type='primary'):
        try:
            vr=sorted(set(v for v in parse_numbers(variations) if -100 < v < 500 and v!=0))
            if not chosen_labels or not vr: raise ValueError('Pilih minimal satu parameter dan isi perubahan relatif yang valid.')
            base=summary(res); y0=base[SENS_OUTPUTS[output_label]]; rows=[]
            bar=st.progress(0); total=len(chosen_labels)*len(vr); count=0
            for label in chosen_labels:
                key=SENS_PARAMS[label]
                for v in vr:
                    pp=copy.deepcopy(p0); original=np.asarray(pp[key],dtype=float) if isinstance(pp[key],(list,np.ndarray)) else pp[key]
                    pp[key]=original*(1+v/100)
                    try:
                        rr=simulate(pp,weather); ss=summary(rr); val=ss[SENS_OUTPUTS[output_label]]; err=''
                    except Exception as ex: ss={k:np.nan for k in ['basah','kering','total','ip','hst','lai']}; val=np.nan; err=str(ex)
                    rows.append({'Parameter':label,'kode':key,'Perubahan (%)':v,'Nilai parameter':str(pp[key]),'basah':ss['basah'],'kering':ss['kering'],'total':ss['total'],'ip':ss['ip'],'hst':ss['hst'],'lai':ss['lai'],'Keluaran':val,'Error':err})
                    count+=1; bar.progress(count/total)
            runs=pd.DataFrame(rows); runs['Perubahan keluaran (%)']=100*(runs['Keluaran']-y0)/y0
            runs['Indeks sensitivitas']=runs['Perubahan keluaran (%)']/runs['Perubahan (%)']
            if len(obs):
                runs['RMSE']=runs.basah.apply(lambda x:np.sqrt(np.mean((x-obs)**2)) if np.isfinite(x) else np.nan)
                runs['MAE']=runs.basah.apply(lambda x:np.mean(np.abs(x-obs)) if np.isfinite(x) else np.nan)
                runs['MAPE (%)']=runs.basah.apply(lambda x:100*np.mean(np.abs(x-obs)/obs) if np.isfinite(x) else np.nan)
            st.session_state['sensitivity_runs']=runs; st.session_state['sensitivity_base']=base; st.session_state['sensitivity_obs']=obs
        except Exception as exc: st.error(str(exc))
    runs=st.session_state.get('sensitivity_runs')
    if runs is not None:
        key=SENS_OUTPUTS[output_label]; y0=st.session_state['sensitivity_base'][key]
        # Summarize lower and upper perturbations, matching the R app's min/max variation approach.
        vlo=min(runs['Perubahan (%)']); vhi=max(runs['Perubahan (%)']); summary_rows=[]
        for label,group in runs.groupby('Parameter',sort=False):
            lo=group[group['Perubahan (%)']==vlo].iloc[0]; hi=group[group['Perubahan (%)']==vhi].iloc[0]
            si=float(np.nanmean(np.abs(group['Indeks sensitivitas']))) if group['Indeks sensitivitas'].notna().any() else np.nan
            swing=float(np.nanmax(np.abs(group['Perubahan keluaran (%)']))) if group['Perubahan keluaran (%)'].notna().any() else np.nan
            summary_rows.append({'Parameter':label,f'Keluaran pada {vlo:+g}%':lo['Keluaran'],f'Keluaran pada {vhi:+g}%':hi['Keluaran'],'Perubahan keluaran maks (%)':swing,'Indeks sensitivitas':si,'Run gagal':int(group.Keluaran.isna().sum()),'Kategori':'Tinggi' if si>=1 else ('Sedang' if si>=.2 else 'Rendah') if np.isfinite(si) else '-'})
        rank=pd.DataFrame(summary_rows).sort_values('Indeks sensitivitas',ascending=False,na_position='last')
        a,b=st.columns(2)
        a.plotly_chart(px.bar(rank.sort_values('Indeks sensitivitas'),x='Indeks sensitivitas',y='Parameter',orientation='h',title='Peringkat indeks sensitivitas'), use_container_width=True, key="cassava_plot_22")
        spider=px.line(runs,x='Perubahan (%)',y='Perubahan keluaran (%)',color='Parameter',markers=True,title='Respons keluaran terhadap perubahan parameter')
        spider.add_hline(y=0,line_dash='dot'); b.plotly_chart(spider, use_container_width=True, key="cassava_plot_23")
        st.markdown('**Peringkat sensitivitas parameter**'); st.dataframe(rank,use_container_width=True,hide_index=True)
        st.markdown('**Seluruh simulasi sensitivitas**'); st.dataframe(runs.drop(columns=['kode','Error']),use_container_width=True,hide_index=True)
        st.download_button('Unduh seluruh run sensitivitas (CSV)',runs.to_csv(index=False).encode('utf-8-sig'),'analisis_sensitivitas_singkong.csv','text/csv')
        if len(obs):
            st.caption(f"Observasi yang dimasukkan: {len(obs)} nilai. RMSE dasar = {np.sqrt(np.mean((st.session_state['sensitivity_base']['basah']-obs)**2)):.3f} ton/ha. MAE dan MAPE tersedia pada tabel run.")
        st.caption('Indeks sensitivitas = rerata nilai absolut (perubahan keluaran % / perubahan parameter %). Kategori tinggi ≥1, sedang 0,2–1, rendah <0,2 hanya panduan. Metode ini tidak menangkap interaksi antarparameter.')
    st.divider(); st.markdown('#### Contoh sensitivitas kadar air umbi')
    ka_raw=st.text_input('Skenario kadar air umbi segar (%)',value='60, 65, 70, 75',key='moisture_scenarios')
    ka_values=sorted(set(v for v in parse_numbers(ka_raw) if 0<v<95))
    if ka_values:
        ka_values=sorted(set(ka_values+[float(p0['KA_umbi'])])); dry=summ['kering']; wet=np.asarray([dry/(1-v/100) for v in ka_values]); base_wet=dry/(1-float(p0['KA_umbi'])/100)
        moisture=pd.DataFrame({'Kadar air umbi (%)':ka_values,'Peran':['Dasar' if np.isclose(v,p0['KA_umbi']) else '' for v in ka_values],'Umbi kering (ton BK/ha)':dry,'Umbi basah (ton/ha)':wet,'Selisih vs dasar (%)':100*(wet-base_wet)/base_wet})
        if len(obs):
            moisture['Bias']=[np.mean(v-obs) for v in wet]
            moisture['RMSE']=[np.sqrt(np.mean((v-obs)**2)) for v in wet]
            moisture['MAE']=[np.mean(np.abs(v-obs)) for v in wet]
            moisture['MAPE (%)']=[100*np.mean(np.abs(v-obs)/obs) for v in wet]
        a,b=st.columns(2); a.plotly_chart(px.bar(moisture,x='Kadar air umbi (%)',y='Umbi basah (ton/ha)',color='Peran',title='Umbi basah menurut kadar air'), use_container_width=True, key="cassava_plot_24"); b.dataframe(moisture,use_container_width=True,hide_index=True)
        st.caption('Kadar air hanya mengubah konversi bobot kering menjadi bobot basah; tidak mengubah dinamika biomassa. Nilai kadar air yang menghasilkan galat terkecil terhadap observasi bukan bukti bahwa nilai tersebut merupakan kadar air aktual umbi.')
    else: st.info('Masukkan kadar air antara 0 dan 95%.')

with tabs[7]:
    st.markdown('<div class="section-title">Tabel keluaran harian</div>',unsafe_allow_html=True)
    step=st.number_input('Tampilkan setiap N hari',min_value=1,max_value=100,value=1,key='daily_step')
    selected=res.iloc[::int(step)].copy()
    st.dataframe(selected,use_container_width=True,height=480,hide_index=True)
    st.download_button('Unduh hasil simulasi harian (CSV)',res.to_csv(index=False).encode('utf-8-sig'),'hasil_harian_singkong.csv','text/csv')
    flat=[]
    for key,value in p0.items():
        if isinstance(value,(list,np.ndarray)):
            arr=np.asarray(value)
            if arr.ndim==2:
                for i,row in enumerate(arr):
                    for j,v in enumerate(row): flat.append({'parameter':f'{key}_fase{i+1}_{ORGANS[j].lower()}','nilai':v})
            else:
                for i,v in enumerate(arr): flat.append({'parameter':f'{key}_{i+1}','nilai':v})
        else: flat.append({'parameter':key,'nilai':str(value)})
    st.download_button('Unduh parameter simulasi (CSV)',pd.DataFrame(flat).to_csv(index=False).encode('utf-8-sig'),'parameter_simulasi.csv','text/csv')
    imput_cols=[c for c in res.columns if c.endswith('_diimputasi')]
    n_imputed=int(res[imput_cols].sum().sum()) if imput_cols else 0
    st.caption(f'Jumlah nilai yang diimputasi pada periode simulasi: {n_imputed}. Nilai suhu/RH/radiasi/angin kosong diisi rerata kolom; curah hujan kosong diisi nol, mengikuti app.R.')

with tabs[8]:
    st.markdown('<div class="section-title">Dokumentasi parameter dan asumsi model</div>',unsafe_allow_html=True)
    st.dataframe(parameter_table(p0,region),use_container_width=True,hide_index=True)
    st.markdown('#### Persamaan utama yang digunakan')
    st.latex(r'GDD_{hari}=\max\left(0,\frac{T_{max}+T_{min}}{2}-T_b\right)')
    st.latex(r'Q_{int}=R_s\left(1-e^{-k\,LAI}\right),\qquad B_p=RUE\times Q_{int},\qquad B_a=B_p\times WDF')
    st.latex(r'WDF=\frac{T_a}{T_m}\quad (T_m>0)')
    st.latex(r'Y_{umbi,basah}=\frac{Y_{umbi,kering}}{1-KA_{umbi}/100}')

st.divider()
st.caption('Cassava Growth Lab · Port Python dari model pada app.R · Simpan hasil skenario hanya berlaku selama sesi aplikasi berjalan.')

with st.expander('📚 Daftar pustaka · Rekap sementara', expanded=False):
    provisional_refs = [
        'Ajr dan Dwirani (2019)',
        'Akinbile et al. (2019)',
        'Azhar dan Mahmudy (2018)',
        'Burns et al. (2010)',
        'Carluccio et al. (2022)',
        'Costa et al. (2021)',
        'Darliandri et al. (2025)',
        'De Souza et al. (2017)',
        'Hardiani et al. (2024)',
        'Howeler et al. (2020)',
        'Jannah dan Sudarti (2021)',
        'Li et al. (2017)',
        'Li et al. (2025)',
        'Pushpalatha dan Gangadharan (2020)',
        'Rankine et al. (2021)',
        'Rattalino Edreira et al. (2020)',
        'Santana et al. (2017)',
        'Sianturi dan Simbolon (2021)',
    ]
    st.markdown('\n'.join(f'- {item}' for item in provisional_refs))
