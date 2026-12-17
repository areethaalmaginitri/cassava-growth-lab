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
    'Tapanuli Utara': ROOT / 'Data_Iklim_Tapanuli_Utara_2009-2018.csv',
    'Banyumas': ROOT / 'Data_Iklim_Banyumas_2009-2018.csv',
}
PRODUCTIVITY_FILE = ROOT / 'Produktivitas_Singkong.xlsx'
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

/* Responsive layout safeguards: prevent tab labels and chart columns from overlapping. */
[data-testid="stTabs"] [role="tablist"] {display:flex !important; flex-wrap:wrap !important; gap:4px 7px !important; overflow:visible !important; white-space:normal !important;}
[data-testid="stTabs"] button[role="tab"] {flex:0 1 auto !important; min-width:max-content !important; max-width:100% !important; white-space:normal !important; height:auto !important; min-height:38px !important; line-height:1.25 !important; padding:8px 10px !important; font-size:.82rem !important;}
[data-testid="stHorizontalBlock"] {align-items:stretch !important; gap:1rem !important;}
[data-testid="stColumn"] {min-width:0 !important;}
div[data-testid="stPlotlyChart"], div[data-testid="stDataFrame"] {min-width:0 !important; max-width:100% !important;}
[data-testid="stMainBlockContainer"] {overflow-x:hidden !important;}
@media(max-width:800px){[data-testid="stTabs"] button[role="tab"]{font-size:.76rem !important;padding:7px 8px !important;} }
</style>''', unsafe_allow_html=True)

# ---------- Halaman pembuka ----------
if not st.session_state.get('intro_completed', False):
    st.markdown("""
    <style>
    .stApp, [data-testid="stAppViewContainer"] {
      background: radial-gradient(circle at 80% 8%, #dcebc9 0, transparent 30%),
                  linear-gradient(135deg,#0e3024,#1c4b35 58%,#10291f) !important;
    }
    [data-testid="stMainBlockContainer"] {max-width: 1180px; padding-top: 3vh; padding-bottom: 4vh;}
    .intro-hero {
      position:relative; overflow:hidden; border-radius:28px; padding:40px 42px 34px;
      min-height:350px; display:flex; flex-direction:column; justify-content:center;
      color:#fff; background:linear-gradient(108deg,rgba(8,37,26,.99) 0%,rgba(16,62,41,.96) 47%,rgba(21,69,44,.48) 100%);
      border:1px solid rgba(255,255,255,.22); box-shadow:0 24px 64px rgba(0,0,0,.27);
    }
    .intro-hero:before {content:"FIELD NOTES  /  CASSAVA MODEL";position:absolute;right:28px;top:22px;color:rgba(245,239,207,.72);font-size:.62rem;font-weight:800;letter-spacing:.18em;z-index:2;}
    .intro-hero:after {content:"";position:absolute;inset:0;background:radial-gradient(circle at 78% 12%,rgba(222,201,126,.24),transparent 32%);pointer-events:none;}
    .intro-kicker {letter-spacing:.18em;text-transform:uppercase;font-size:.72rem;font-weight:800;color:#e6d59b;}
    .intro-title {font-family:Manrope,sans-serif;font-size:clamp(2.0rem,4.2vw,3.45rem);line-height:1.08;font-weight:850;color:#fff;margin:.55rem 0 .8rem;max-width:53%;position:relative;z-index:2;text-shadow:0 3px 18px rgba(0,0,0,.18);}
    .intro-sub {font-size:.98rem;line-height:1.65;color:#f4f7ef !important;max-width:52%;position:relative;z-index:2;}
    .intro-sub,.intro-sub * {color:#f4f7ef !important;}
    .intro-visual {position:absolute;right:0;bottom:0;width:46%;height:100%;opacity:.88;pointer-events:none;z-index:1;filter:drop-shadow(0 12px 18px rgba(0,0,0,.12));}
    .intro-pillrow {display:flex;gap:10px;flex-wrap:wrap;margin-top:22px;position:relative;z-index:2;}
    .intro-pill {padding:8px 13px;border-radius:999px;background:rgba(245,248,230,.13);border:1px solid rgba(255,255,255,.24);font-size:.78rem;font-weight:700;color:#fff;}
    .intro-grid {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-top:16px;}
    .intro-card {background:rgba(255,255,255,.095);border:1px solid rgba(255,255,255,.18);border-radius:17px;padding:18px 19px;height:100%;backdrop-filter:blur(10px);}
    .intro-card h4 {color:#f1dfa6;margin:0 0 8px;font-size:1rem;}
    .intro-card p {color:#f2f5ed;margin:0;line-height:1.58;font-size:.9rem;}
    .intro-footer {color:#dce8d9;font-size:.82rem;text-align:center;margin-top:18px;}
    .intro-section-kicker {color:#e4d39a;text-transform:uppercase;letter-spacing:.15em;font-size:.68rem;font-weight:800;margin:28px 0 7px;}
    .intro-section-title {color:#fff;font-family:Manrope,sans-serif;font-size:1.45rem;font-weight:800;margin:0 0 12px;}
    .intro-process {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-top:12px;}
    .intro-step {position:relative;background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.17);border-radius:16px;padding:17px 16px;min-height:142px;}
    .intro-step-no {display:inline-flex;align-items:center;justify-content:center;width:29px;height:29px;border-radius:50%;background:#d9c27d;color:#183d30;font-weight:900;font-size:.8rem;margin-bottom:10px;}
    .intro-step h4 {color:#f2dfa5;font-size:.94rem;margin:0 0 6px;}
    .intro-step p {color:#e7eee4;font-size:.82rem;line-height:1.5;margin:0;}
    .intro-facts {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:16px;}
    .intro-fact {background:linear-gradient(135deg,rgba(221,207,150,.18),rgba(255,255,255,.07));border:1px solid rgba(232,222,181,.25);border-radius:15px;padding:14px 16px;text-align:center;}
    .intro-fact strong {display:block;color:#f3dfa1;font-family:Manrope,sans-serif;font-size:1.45rem;font-weight:850;}
    .intro-fact span {color:#e6eee2;font-size:.78rem;}
    .intro-quote {margin-top:16px;padding:17px 20px;border-left:4px solid #d8bf75;border-radius:0 14px 14px 0;background:rgba(255,255,255,.075);color:#edf2e8;font-size:.91rem;line-height:1.6;}
    .research-kicker {color:#e4d39a;text-transform:uppercase;letter-spacing:.15em;font-size:.68rem;font-weight:800;margin:30px 0 7px;}
    .research-title {color:#fff;font-family:Manrope,sans-serif;font-size:1.45rem;font-weight:800;margin:0 0 12px;}
    .research-grid {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:13px;margin-top:12px;}
    .research-card {background:linear-gradient(145deg,rgba(255,255,255,.105),rgba(255,255,255,.055));border:1px solid rgba(255,255,255,.18);border-radius:17px;padding:19px 20px;min-height:150px;}
    .research-card .tag {display:inline-block;color:#f0dfa6;font-size:.68rem;font-weight:800;letter-spacing:.12em;text-transform:uppercase;margin-bottom:8px;}
    .research-card h4 {color:#fff;font-size:1rem;margin:0 0 7px;}
    .research-card p {color:#e6eee4;font-size:.86rem;line-height:1.6;margin:0;}
    .research-callout {margin-top:14px;padding:14px 17px;border:1px solid rgba(223,207,151,.27);background:rgba(15,44,31,.55);border-radius:14px;color:#e7eee4;font-size:.82rem;line-height:1.55;}
    .research-callout b {color:#f0dfa6;}
    div[data-testid="stButton"] button[kind="primary"], div[data-testid="stButton"] button[kind="primary"] * {color:#fff !important;}
    @media(max-width:800px){.intro-visual{opacity:.18;width:82%;}.intro-title,.intro-sub{max-width:100%;}.intro-grid,.intro-process,.research-grid{grid-template-columns:1fr 1fr;}.intro-facts{grid-template-columns:1fr 1fr 1fr;}.intro-hero{padding:30px 25px;min-height:320px;}}
    @media(max-width:520px){.intro-grid,.intro-process,.research-grid{grid-template-columns:1fr;}.intro-facts{grid-template-columns:1fr;}.intro-hero{padding:27px 19px;min-height:360px;}.intro-title{font-size:2rem;}.intro-visual{width:100%;opacity:.13;}.intro-hero:before{right:17px;top:15px;font-size:.52rem;}}
    </style>
    <section class="intro-hero">
      <div class="intro-kicker">Applied agrometeorology · Crop modelling · MSP 2026</div>
      <div class="intro-title">Cassava Growth Lab</div>
      <p class="intro-sub"><b>Simulasi Pertumbuhan Tanaman Singkong (<i>Manihot esculenta</i>)</b><br>
      Dashboard interaktif dari proyek PBL Model Simulasi Pertanian Kelompok 2. Model menghubungkan kondisi meteorologi dengan perkembangan termal (GDD), pembentukan biomassa, dinamika air tanah, dan produktivitas umbi. Data iklim mencakup 2009–2018; analisis simulasi utama berfokus pada 2016–2018.</p>
      <div class="intro-pillrow">
        <span class="intro-pill">🌱 Model pertumbuhan</span>
        <span class="intro-pill">☀️ Respons iklim</span>
        <span class="intro-pill">📊 Analisis produktivitas</span>
      </div>
      <svg class="intro-visual" viewBox="0 0 620 390" preserveAspectRatio="xMidYMid slice" aria-label="Ilustrasi lahan singkong hijau">
        <defs>
          <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b9d7b0" stop-opacity=".15"/><stop offset="1" stop-color="#e4c879" stop-opacity=".22"/></linearGradient>
          <linearGradient id="soil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9b713f"/><stop offset="1" stop-color="#4b3925"/></linearGradient>
        </defs>
        <rect width="620" height="390" fill="url(#sky)"/>
        <path d="M0 220 Q130 145 260 210 T620 180 L620 390 L0 390Z" fill="#527d45" opacity=".55"/>
        <path d="M0 255 Q150 190 300 245 T620 220 L620 390 L0 390Z" fill="#315e39" opacity=".8"/>
        <path d="M0 300 Q160 250 310 292 T620 275 L620 390 L0 390Z" fill="url(#soil)"/>
        <g opacity=".92" stroke="#173d2b" stroke-width="5" stroke-linecap="round" fill="none">
          <path d="M430 300 Q430 230 438 160"/><path d="M525 315 Q520 260 515 205"/><path d="M330 310 Q335 265 340 225"/>
        </g>
        <g fill="#75a94d" stroke="#315f37" stroke-width="2">
          <path d="M438 166 Q360 90 330 120 Q355 174 438 166Z"/><path d="M438 166 Q390 65 420 42 Q459 91 438 166Z"/>
          <path d="M438 166 Q488 72 520 94 Q505 148 438 166Z"/><path d="M438 166 Q535 133 554 165 Q510 200 438 166Z"/>
          <path d="M438 166 Q410 210 376 205 Q381 169 438 166Z"/>
          <path d="M515 210 Q455 150 440 176 Q462 222 515 210Z"/><path d="M515 210 Q505 133 535 125 Q557 169 515 210Z"/>
          <path d="M515 210 Q578 164 597 194 Q565 227 515 210Z"/>
          <path d="M340 225 Q290 173 270 194 Q289 238 340 225Z"/><path d="M340 225 Q330 166 354 154 Q377 190 340 225Z"/>
          <path d="M340 225 Q395 198 408 222 Q378 248 340 225Z"/>
        </g>
        <g stroke="#d7b875" stroke-width="5" fill="none" stroke-linecap="round" opacity=".95">
          <path d="M430 299 Q405 330 395 374"/><path d="M432 300 Q450 335 462 378"/><path d="M430 300 Q430 340 430 385"/>
          <path d="M520 315 Q493 346 486 382"/><path d="M520 315 Q543 346 560 383"/>
        </g>
        <g fill="#c69a52" stroke="#704d2c" stroke-width="2"><ellipse cx="400" cy="365" rx="10" ry="24" transform="rotate(18 400 365)"/><ellipse cx="459" cy="365" rx="11" ry="25" transform="rotate(-18 459 365)"/><ellipse cx="430" cy="374" rx="12" ry="26"/></g>
      </svg>
    </section>
    <div class="intro-grid">
      <div class="intro-card"><h4>Wilayah kajian</h4><p><b>Tapanuli Utara, Sumatera Utara</b> dan <b>Banyumas, Jawa Tengah</b> dipilih karena memiliki karakteristik topografi dan meteorologi yang berbeda. Perbedaan suhu, hujan, radiasi, dan kondisi lingkungan dapat memengaruhi respons tanaman.</p></div>
      <div class="intro-card"><h4>Tujuan dan metode</h4><p>Menganalisis serta membandingkan pertumbuhan, perkembangan, neraca air, dan produktivitas singkong. Model terdiri atas submodel pertumbuhan, perkembangan berbasis GDD, dan neraca air; performanya dievaluasi melalui kalibrasi dan validasi.</p></div>
      <div class="intro-card"><h4>Cara menggunakan</h4><p>Pilih wilayah, tanggal tanam, data iklim, dan parameter simulasi pada panel. Jalankan model, lalu jelajahi tab hasil. Setiap grafik, indikator, dan tabel dilengkapi penjelasan cara membacanya.</p></div>
    </div>
    <div class="intro-section-kicker">Dari data cuaca menjadi gambaran hasil tanaman</div>
    <div class="intro-section-title">Bagaimana model bekerja?</div>
    <div class="intro-process">
      <div class="intro-step"><span class="intro-step-no">01</span><h4>Input meteorologi</h4><p>Suhu, curah hujan, radiasi, kelembapan, dan angin menjadi masukan harian model.</p></div>
      <div class="intro-step"><span class="intro-step-no">02</span><h4>Perkembangan GDD</h4><p>Akumulasi panas efektif digunakan untuk menggambarkan perkembangan fase tanaman.</p></div>
      <div class="intro-step"><span class="intro-step-no">03</span><h4>Pertumbuhan & air</h4><p>Model menghitung pembentukan biomassa, alokasi organ, serta dinamika air tanah.</p></div>
      <div class="intro-step"><span class="intro-step-no">04</span><h4>Produktivitas</h4><p>Hasil simulasi merangkum biomassa, perkembangan umbi, dan indikator produktivitas.</p></div>
    </div>
    <div class="intro-facts">
      <div class="intro-fact"><strong>2</strong><span>Wilayah kajian</span></div>
      <div class="intro-fact"><strong>3</strong><span>Komponen utama model</span></div>
      <div class="intro-fact"><strong>2016–2018</strong><span>Periode fokus analisis</span></div>
    </div>
    <div class="intro-quote"><b>Mengapa pemodelan singkong?</b><br>Perubahan kondisi meteorologi dapat memengaruhi proses fisiologis tanaman, ketersediaan air, pembentukan biomassa, hingga perkembangan umbi. Simulasi membantu menelusuri hubungan tersebut secara terintegrasi dan membandingkan respons tanaman pada dua wilayah kajian.</div>
    <div class="research-kicker">Gambaran penelitian</div>
    <div class="research-title">Dari pertanyaan ilmiah menuju simulasi tanaman</div>
    <div class="research-grid">
      <article class="research-card"><span class="tag">01 · Pertanyaan penelitian</span><h4>Bagaimana iklim membentuk respons tanaman?</h4><p>Bagaimana variasi suhu, curah hujan, dan radiasi berkaitan dengan perkembangan fase, pembentukan biomassa, ketersediaan air, serta hasil umbi singkong pada dua wilayah kajian?</p></article>
      <article class="research-card"><span class="tag">02 · Tujuan penelitian</span><h4>Membandingkan dinamika pertumbuhan</h4><p>Model digunakan untuk mengeksplorasi dan membandingkan pertumbuhan serta produktivitas singkong di Tapanuli Utara dan Banyumas melalui komponen perkembangan termal, pertumbuhan tanaman, dan neraca air.</p></article>
      <article class="research-card"><span class="tag">03 · Ruang lingkup</span><h4>Data, wilayah, dan periode</h4><p>Kajian menggunakan data iklim harian untuk dua wilayah. Data iklim tersedia pada periode 2009–2018, sedangkan simulasi utama diarahkan pada periode 2016–2018 sesuai cakupan analisis laporan.</p></article>
      <article class="research-card"><span class="tag">04 · Evaluasi model</span><h4>Kalibrasi dan validasi</h4><p>Kinerja model dievaluasi dengan membandingkan keluaran simulasi terhadap data produktivitas yang tersedia. Hasil evaluasi membantu melihat kesesuaian model dan bagian yang masih memiliki keterbatasan.</p></article>
    </div>
    <div class="research-callout"><b>Catatan interpretasi:</b> nilai yang ditampilkan merupakan keluaran simulasi berdasarkan data masukan dan parameter yang dipilih. Hasilnya perlu dibaca sesuai asumsi serta keterbatasan model, dan tidak otomatis menggantikan pengukuran langsung di lapangan.</div>
    <div class="intro-footer">Kelompok 2 · Model Simulasi Pertanian 2026 · Departemen Geofisika dan Meteorologi, IPB University<br>Fokus simulasi 2016–2018 · Kalibrasi dan validasi mengikuti ketersediaan data pada laporan</div>
    """, unsafe_allow_html=True)
    st.write("")
    left,mid,right = st.columns([1,2,1])
    with mid:
        if st.button('🌱  Mulai Simulasi', type='primary', use_container_width=True, key='enter_dashboard'):
            st.session_state['intro_completed'] = True
            st.rerun()
    st.stop()

# Tombol navigasi untuk kembali ke halaman pembuka tanpa membuat deployment baru.
nav_left, nav_right = st.columns([5, 1])
with nav_right:
    if st.button('← Halaman awal', key='back_to_intro', use_container_width=True):
        st.session_state['intro_completed'] = False
        st.rerun()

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
      ('Lat, Alt, tinggi angin', f"Tapanuli Utara: 2,2614° LU dan elevasi 925 m; Banyumas: 7,53° LS dan elevasi 100 m. Tinggi ukur angin default 2 m; sesuaikan dengan metadata data cuaca."),
      ('Tb dan GDD harian', 'Tb = 10°C. GDD harian = maks(0, (Tmax + Tmin)/2 − Tb), tanpa batas atas. Akumulasi dimulai dengan GDD kumulatif hari pertama = 0.'),
      ('Ambang GDD 4 fase', '260, 510, 1.260, dan 850°C.hari (total 2.880°C.hari). Perpindahan fase dan panen ditentukan oleh akumulasi GDD, bukan umur kalender tetap.'),
      ('k, RUE, SLA', 'k = 0,78; RUE = 0,82 g BK/MJ radiasi global (setara 1,64 g/MJ PAR dengan asumsi PAR 50% radiasi global); SLA = 242,613 cm²/g.'),
      ('kg dan km', 'kg = 0,11; km = 0,005. Respirasi pemeliharaan memakai Q10 = 2 dan suhu acuan 20°C.'),
      ('Partisi BK baru per fase', 'Urutan daun/batang/akar/umbi: Fase 1 = 0,45/0,30/0,25/0; Fase 2 = 0,45/0,30/0,20/0,05; Fase 3 = 0,21/0,23/0,06/0,50; Fase 4 = 0,10/0,15/0,05/0,70. Jumlah tiap fase harus 1.'),
      ('Kc per fase', 'Kc init/dev/mid/late = 0,30/0,55/0,80/0,55. Kc berganti mengikuti fase GDD.'),
      ('KL, TLP, KAT awal, runoff, intersepsi, Zr', 'KL = 0,40; TLP = 0,0455; KAT awal = 0,3245; fraksi limpasan = 0,40; koefisien intersepsi = 0,4233; LAI maksimum intersepsi = 3; Zr = 600 mm. KL, TLP, dan KAT awal merupakan asumsi awal di app.R.'),
      ('Evaporasi tanah', 'Model Ritchie dua tahap: U = 8 mm; alpha = 3,5; infiltrasi reset = 5 mm.'),
      ('Kondisi awal', 'Kondisi stek saat tanam: LAI = 0,073; daun = 3; batang = 30; akar = 1; umbi = 0 g BK/m². LAI awal digunakan pada hari pertama; berikutnya dihitung dari biomassa daun × SLA.'),
      ('Gugur daun (sen_daun)', 'Proporsi biomassa daun setelah alokasi dan respirasi yang gugur setiap hari. Nilai 0 berarti tidak ada gugur daun; appkalib.R membatasi 0 ≤ sen_daun < 1.'),
      ('Kadar air umbi', 'Default 65% bobot segar. Umbi basah = umbi kering / (1 − KA). Tidak memengaruhi dinamika biomassa, hanya konversi produktivitas basah. [VERIFIKASI]'),
      ('Data iklim', 'Data iklim harian yang diunggah atau disediakan untuk wilayah. Data setelah tanggal tanam dipotong saat ambang total GDD tercapai; data cuaca kosong diimputasi menggunakan rerata kolom, sedangkan CH kosong diisi nol.'),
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
    # Tanggal awal setiap wilayah adalah 1 Januari 2016. Nilai session_state
    # menjaga pilihan pengguna setelah tanggal diubah selama sesi aplikasi.
    plant_date_key = f'{region}_tgl_tanam'
    if plant_date_key not in st.session_state:
        st.session_state[plant_date_key] = pd.Timestamp('2016-01-01').date()
    p0['tgl_tanam'] = calendar_panel.date_input(
        'Tanggal tanam',
        key=plant_date_key,
        help='Tanggal awal otomatis 1 Januari 2016. Kamu tetap bisa mengubahnya sesuai kebutuhan simulasi.'
    )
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

with st.expander('📖 Konteks penelitian dari laporan PBL', expanded=False):
    st.markdown("""
    **Latar belakang.** Singkong merupakan komoditas pangan tropis yang pertumbuhan dan hasil umbinya dipengaruhi oleh interaksi kondisi meteorologi, air tanah, karakteristik tanah, dan proses fisiologis tanaman. Model simulasi digunakan untuk menggambarkan hubungan tersebut secara terintegrasi.

    **Tujuan.** (1) Mengidentifikasi karakteristik meteorologi Banyumas dan Tapanuli Utara; (2) menganalisis perkembangan, pertumbuhan, neraca air, dan produktivitas singkong; serta (3) membandingkan respons simulasi kedua wilayah.

    **Data dan cakupan waktu.** Laporan menggunakan data meteorologi harian NASA POWER untuk 2009–2018. Analisis simulasi utama membahas 2016–2018, sedangkan data produktivitas BPS digunakan untuk kalibrasi dan validasi pada tahun yang tersedia.

    **Struktur model.** Submodel pertumbuhan menghitung intersepsi radiasi, fotosintesis, respirasi, dan alokasi biomassa ke daun, batang, akar, serta umbi. Submodel perkembangan menggunakan akumulasi growing degree days (GDD) untuk menentukan fase tanaman. Submodel neraca air menghitung pemasukan, simpanan, dan kehilangan air tanah melalui hujan, intersepsi, limpasan, perkolasi, evaporasi, dan transpirasi.

    **Catatan interpretasi.** Semua keluaran dashboard merupakan hasil simulasi berbasis parameter dan data masukan, bukan pengukuran langsung di lapangan. Perbedaan hasil antarlokasi tidak boleh dianggap hanya disebabkan iklim apabila faktor varietas, kesuburan tanah, hama, dan pengelolaan belum direpresentasikan secara eksplisit.
    """)


with st.expander("ℹ️ Penjelasan indikator ringkasan", expanded=False):
    st.markdown("""
    - **Umbi basah (ton/ha):** bobot umbi segar per hektar, termasuk kandungan air sesuai nilai kadar air umbi yang dipilih.
    - **Umbi kering (ton BK/ha):** bobot umbi setelah dinyatakan sebagai bahan kering; lebih tepat untuk membandingkan akumulasi bahan kering.
    - **Umur panen (HST):** jumlah hari setelah tanam hingga model mencapai ambang GDD total.
    - **Tanggal panen:** tanggal ketika ambang GDD total tercapai pada simulasi.
    - **Biomassa total (ton BK/ha):** akumulasi bahan kering seluruh organ tanaman pada akhir simulasi.
    - **Indeks panen:** proporsi biomassa total yang dialokasikan ke umbi.
    - **LAI maksimum:** nilai tertinggi indeks luas daun selama simulasi; menggambarkan perkembangan kanopi, bukan hasil panen secara langsung.
    """)


# ---------- Main navigation ----------
tabs=st.tabs(['Ringkasan','Fenologi & prediksi fase','Pertumbuhan','Neraca air','Produktivitas','Bandingkan skenario','Analisis sensitivitas','Data harian','Catatan parameter','Kalibrasi dan Validasi'])
with tabs[0]:
    with st.expander("ℹ️ Cara membaca hasil ringkasan", expanded=True):
        st.markdown("Grafik GDD menunjukkan akumulasi panas yang digunakan model untuk menentukan perpindahan fase. Grafik biomassa memperlihatkan perubahan bahan kering daun, batang, akar, dan umbi sepanjang waktu. Grafik KAT menunjukkan dinamika kadar air tanah; perubahan nilainya perlu dibaca bersama curah hujan, evapotranspirasi, dan WDF.")

    st.markdown('<div class="section-title">Lintasan simulasi tanaman</div>',unsafe_allow_html=True)
    st.plotly_chart(px.area(res,x='Tanggal',y='GDD_kumul',color='Fase',title='Akumulasi GDD dan fase tanaman'), use_container_width=True, key="cassava_plot_01")
    a,b=st.columns(2)
    a.plotly_chart(px.line(res,x='Tanggal',y=['Daun','Batang','Akar','Umbi'],title='Biomassa organ (g BK/m²)'), use_container_width=True, key="cassava_plot_02")
    b.plotly_chart(px.line(res,x='Tanggal',y='KAT',title='Kadar air tanah (m³/m³)'), use_container_width=True, key="cassava_plot_03")
    st.markdown('<div class="note">Hasil merupakan keluaran simulasi, bukan pengukuran lapangan. Produktivitas perlu ditafsirkan dengan memperhatikan asumsi parameter dan validasi terhadap observasi.</div>',unsafe_allow_html=True)

with tabs[1]:
    with st.expander("ℹ️ Cara membaca fenologi dan prediksi fase", expanded=True):
        st.markdown("**GDD harian** adalah tambahan panas efektif setiap hari, sedangkan **GDD kumulatif** merupakan akumulasinya sejak tanam. Garis suhu membandingkan Tmax, Tmin, dan suhu rata-rata; grafik Kc menunjukkan koefisien tanaman yang berubah mengikuti fase. Tabel fase merangkum waktu dan status fase. Proyeksi setelah tanggal acuan memakai data iklim historis yang masih tersedia, lalu rerata GDD beberapa hari terakhir bila data habis—bukan prakiraan cuaca operasional.")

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
    with st.expander("ℹ️ Cara membaca pertumbuhan dan biomassa", expanded=True):
        st.markdown("Grafik biomassa organ menunjukkan akumulasi bahan kering pada daun, batang, akar, dan umbi. **LAI** menggambarkan luas daun relatif terhadap luas tanah. **Bp** adalah biomassa potensial, **Ba** biomassa aktual setelah faktor cekaman air (WDF), sedangkan **Rg** dan **Rm** menunjukkan respirasi pertumbuhan dan pemeliharaan. Diagram partisi memperlihatkan proporsi biomassa baru yang dialokasikan ke tiap organ pada setiap fase; jumlah proporsi per fase seharusnya 1.")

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
    with st.expander("ℹ️ Cara membaca neraca air", expanded=True):
        st.markdown("**KAT** menggambarkan kadar air tanah. **ETc** adalah evapotranspirasi tanaman acuan-terkoreksi Kc, sedangkan komponen evaporasi dan transpirasi memperlihatkan bagian kehilangan air dari tanah dan tanaman. Grafik hujan dan aliran menunjukkan pembagian curah hujan menjadi intersepsi, limpasan, infiltrasi, dan perkolasi. **WDF** merupakan faktor pembatas akibat kekurangan air: nilai yang lebih rendah menunjukkan cekaman air lebih kuat. Residu neraca air idealnya mendekati nol.")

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
    with st.expander("ℹ️ Cara membaca produktivitas", expanded=True):
        st.markdown("Grafik produktivitas organ menunjukkan akumulasi hasil bahan kering daun, batang, akar, dan umbi. Umbi basah dikonversi dari umbi kering menggunakan kadar air umbi yang dipilih. Indeks panen menunjukkan proporsi biomassa yang berada pada umbi. **WUE** (water use efficiency) membandingkan pertambahan biomassa dengan air yang digunakan melalui ETa; interpretasikan bersama kondisi air dan periode simulasi.")

    st.markdown('<div class="section-title">Produktivitas dan efisiensi penggunaan air</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    a.plotly_chart(px.line(res,x='Tanggal',y=['ProdDaun_tonBK_ha','ProdBatang_tonBK_ha','ProdAkar_tonBK_ha','ProdUmbi_tonBK_ha'],title='Produktivitas organ (ton BK/ha)'), use_container_width=True, key="cassava_plot_17")
    b.plotly_chart(px.line(res,x='Tanggal',y='ProdUmbiBasah_ton_ha',title='Produktivitas umbi basah (ton/ha)'), use_container_width=True, key="cassava_plot_18")
    a,b=st.columns(2)
    a.plotly_chart(px.line(res,x='Tanggal',y='IndeksPanen',title='Perkembangan indeks panen'), use_container_width=True, key="cassava_plot_19")
    b.plotly_chart(px.line(res,x='Tanggal',y='WUE_gL',title='Water use efficiency (g BK/L air)'), use_container_width=True, key="cassava_plot_20")
    st.caption('Umbi basah dihitung dari bobot kering dan kadar air umbi yang diasumsikan. WUE harian = kenaikan biomassa total / ETa harian.')

with tabs[5]:
    with st.expander("ℹ️ Cara membaca perbandingan skenario", expanded=True):
        st.markdown("Skenario menyimpan kombinasi parameter dan hasil simulasi pada sesi aplikasi saat ini. Grafik membandingkan lintasan biomassa total antarskenario, sedangkan tabel merangkum umur/tanggal panen, hasil umbi basah-kering, biomassa total, indeks panen, dan LAI maksimum. Perbandingan lebih adil jika sumber data iklim, tanggal tanam, serta asumsi wilayah dibuat setara. Skenario tersimpan hanya selama sesi aplikasi berlangsung.")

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
    with st.expander("ℹ️ Cara membaca analisis sensitivitas", expanded=True):
        st.markdown("Metode **one-at-a-time** mengubah satu parameter sementara parameter lain dipertahankan. Grafik peringkat menunjukkan parameter dengan indeks sensitivitas terbesar untuk keluaran yang dipilih; grafik respons menunjukkan arah dan besarnya perubahan keluaran. Indeks absolut sekitar 1 berarti perubahan keluaran persentasenya sebanding dengan perubahan parameter; nilai lebih kecil menunjukkan respons relatif lebih lemah. Kategori tinggi/sedang/rendah hanya panduan, dan metode ini tidak menangkap interaksi antarparameter.")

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
    with st.expander("ℹ️ Cara membaca tabel data harian", expanded=True):
        st.markdown("Setiap baris mewakili satu hari simulasi. Kolom tanggal dan HST menunjukkan waktu, kolom iklim menggambarkan kondisi masukan, sedangkan kolom GDD, biomassa, KAT, evapotranspirasi, dan produktivitas merupakan keluaran proses model. Pengaturan **setiap N hari** hanya mengatur baris yang ditampilkan; file CSV unduhan tetap berisi seluruh hasil harian. Jumlah nilai diimputasi memberi informasi berapa nilai masukan yang diisi karena data kosong.")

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
    with st.expander("ℹ️ Cara membaca dokumentasi parameter dan persamaan", expanded=True):
        st.markdown("Tabel memuat nilai awal, satuan, dan status/asumsi parameter yang dipakai model. Persamaan GDD menentukan akumulasi panas; persamaan intersepsi dan RUE menghubungkan radiasi yang diserap dengan biomassa potensial; WDF menurunkan biomassa potensial saat terjadi cekaman air; persamaan terakhir mengonversi bobot umbi kering menjadi bobot basah berdasarkan kadar air. Nilai parameter pada sidebar dapat mengubah hasil simulasi.")

    st.markdown('<div class="section-title">Dokumentasi parameter dan asumsi model</div>',unsafe_allow_html=True)
    st.dataframe(parameter_table(p0,region),use_container_width=True,hide_index=True)
    st.markdown('#### Persamaan utama yang digunakan')
    st.latex(r'GDD_{hari}=\max\left(0,\frac{T_{max}+T_{min}}{2}-T_b\right)')
    st.latex(r'Q_{int}=R_s\left(1-e^{-k\,LAI}\right),\qquad B_p=RUE\times Q_{int},\qquad B_a=B_p\times WDF')
    st.latex(r'WDF=\frac{T_a}{T_m}\quad (T_m>0)')
    st.latex(r'Y_{umbi,basah}=\frac{Y_{umbi,kering}}{1-KA_{umbi}/100}')

st.divider()
st.caption('Cassava Growth Lab · Port Python dari model pada app.R · Simpan hasil skenario hanya berlaku selama sesi aplikasi berjalan.')

with st.expander('📚 Daftar pustaka · Laporan PBL Kelompok 2', expanded=False):
    st.caption('Daftar pustaka ditranskripsikan dari laporan PBL Kelompok 2, bagian Daftar Pustaka (hlm. 36–42).')
    report_refs = [
        "Afiantoro F, Purwanti NH, Purnamasari I. 2025. Simulasi pola tanam (agroforestri dengan hortikultura) untuk meningkatkan produktivitas lahan dengan sistem permakultur. Hidroponik: Jurnal Ilmu Pertanian dan Teknologi dalam Ilmu Tanaman. 2(3):24–38. doi:10.62951/hidroponik.v2i2.425.",
        "Adiele JG, Schut AGT, van den Beuken RPM, Ezui KS, Pypers P, et al. 2020. Towards closing cassava yield gap in West Africa: Agronomic efficiency and storage root yield responses to NPK fertilizers. Field Crops Research. 253:107820. doi:10.1016/j.fcr.2020.107820.",
        "Allen RG, Pereira LS, Raes D, Smith M. 1998. Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements. Food and Agriculture Organization of the United Nations.",
        "Ajr EQ, Dwirani F. 2019. Menentukan stasiun hujan dan curah hujan dengan metode polygon Thiessen daerah Kabupaten Lebak. Jurnal Lingkungan dan Sumberdaya Alam (JURNALIS). 2(2):139–146.",
        "Alsepan G, Minobe S. 2020. Relations between interannual variability of regional-scale Indonesian precipitation and large-scale climate modes during 1960–2007. Journal of Climate. 33(12):5271–5291. doi:10.1175/JCLI-D-19-0811.1.",
        "Alves AF, de Freitas CPO, Zanon AJ, Streck NA, Cardoso PdS, et al. 2024. Water excess and its effect on cassava growth and yield. Revista Ceres. 71:1–10. doi:10.1590/0034-737X2024710016.",
        "Akinbile CO, Eze RC, Yusuf H, Ewulo BS, Olayanju A. 2019. Effect of some selected soil properties, moisture content, yield and consumptive water use on two cassava (TMS 0581 and TME 419) varieties. Journal of Agricultural Engineering. 50(4):166–172. doi:10.4081/jae.2019.919.",
        "Akinwumiju AS, Adelodun AA, Orimoogunje OI. 2020. Agro-climato-edaphic zonation of Nigeria for a cassava cultivar using GIS-based analysis of data from 1961 to 2017. Scientific Reports. 10:1259. doi:10.1038/s41598-020-58280-4.",
        "Annissa N, Impron. 2017. Model simulasi tanaman untuk menganalisis pengaruh jadwal tanam dan menduga produktivitas tanaman cabai merah di Kota Pagar Alam. Agromet. 31(2):80–88. doi:10.29244/j.agromet.31.2.80-88.",
        "Anwar S, Santosa E, Purwono. 2023. Cassava growth and yield on ultisol of different soil organic carbon content and NPK fertilizer levels. Jurnal Agronomi Indonesia. 51(3):312–323. doi:10.24831/jai.v51i3.47806.",
        "Azhar MI, Mahmudy WF. 2018. Prediksi curah hujan menggunakan metode adaptive neuro fuzzy inference system (ANFIS). Jurnal Pengembangan Teknologi Informasi dan Ilmu Komputer. 2(11):4932–4939.",
        "Badan Pusat Statistik Kabupaten Banyumas. 2025. Kabupaten Banyumas dalam Angka 2025. Purwokerto: BPS Kabupaten Banyumas.",
        "Badan Pusat Statistik Kabupaten Tapanuli Utara. 2025. Statistik Daerah Kabupaten Tapanuli Utara 2025. Tarutung: BPS Kabupaten Tapanuli Utara.",
        "Barros JRAA, Silva EGF, dos Santos CB, Silva JdA, da Silva WO. 2023. Initial establishment of cassava plants with increasing temperature. Revista de Ciencias Agroveterinarias. 22(4):529–536. doi:10.5965/223811712242023529.",
        "Carluccio AV, David LC, Claußen J, Sulley M, Adeoti SR, et al. 2022. Set up from the beginning: The origin and early development of cassava storage roots. Plant, Cell & Environment. 45(6):1779–1795. doi:10.1111/pce.14300.",
        "Chiewchankaset P, Thaiprasit J, Kalapanulak S, Wojciechowski T, Boonjing P, et al. 2022. Effective metabolic carbon utilization and shoot-to-root partitioning modulate distinctive yield in high yielding cassava variety. Frontiers in Plant Science. 13:832304. doi:10.3389/fpls.2022.832304.",
        "Connor DJ. 2019. An experimentally calibrated model of photosynthesis, assimilate partitioning and tuber yield in cassava in response to water supply to assist crop management and improvement. Field Crops Research. 242:107606. doi:10.1016/j.fcr.2019.107606.",
        "Costa AG, Souza LS, Xavier FAS, Cova AMW, Silva EF, Bonfim MR. 2021. Characterization of soils cultivated with cassava under different managements. Revista Brasileira de Engenharia Agrícola e Ambiental. 25(11):764–771. doi:10.1590/1807-1929/agriambi.v25n11p764-771.",
        "Darliandri, Darmadi, Chairunnisak A, Sawab H, Adisalamun, et al. 2025. Estimasi suhu permukaan dan suhu udara di Kota Sabang, Aceh, Indonesia. Jurnal Pengabdian Aceh. 5(2):83–90.",
        "Dinas Komunikasi dan Informatika Kabupaten Banyumas. 2025. Data dan Informasi Kabupaten Banyumas 2025. Volume ke-9. Purwokerto: Diskominfo Kabupaten Banyumas.",
        "De Souza AP, Massenburg LN, Jaiswal D, Cheng S, Shekar R, Long SP. 2017. Rooting for cassava: Insights into photosynthesis and associated physiology as a route to improve yield potential. New Phytologist. 213(1):50–65. doi:10.1111/nph.14250.",
        "Eludire OO, Faloye OT, Alatise M, Ajayi AE, Oguntunde P, et al. 2025. Evaluation of evapotranspiration prediction for cassava crop using artificial neural network models and empirical models over Cross River Basin in Nigeria. Water. 17:87. doi:10.3390/w17010087.",
        "Felber R, Stoeckli S, Calanca P. 2018. Generic calibration of a simple model of diurnal temperature variations for spatial analysis of accumulated degree-days. International Journal of Biometeorology. 62:621–630. doi:10.1007/s00484-017-1471-5.",
        "Figueiredo PG, Bicudo SJ, Chen S, Fernandes AM, Tanamati FY, Djabou-Fondjo ASM. 2017. Effects of tillage options on soil physical properties and cassava-dry-matter partitioning. Field Crops Research. 240:191–198. doi:10.1016/j.fcr.2016.11.012.",
        "Filho JSS, Oliveira ICM, Pastina MM, Campos MS, Oliveira EJ. 2024. Genotype × environment interaction in cassava multi-environment trials via analytic factor. PLoS ONE. 19(12). doi:10.1371/journal.pone.0315370.",
        "Gavasso-Rita YL, Papalexiou SM, Li Y, Elshorbagy A, Li Z, et al. 2023. Crop models and their use in assessing crop production and food security: A review. Food and Energy Security. 13(1):e503. doi:10.1002/fes3.503.",
        "Gijzen H, Veltkamp HJ, Goudriaan J, de Bruijn GH. 1990. Simulation of dry matter production and distribution in cassava (Manihot esculenta Crantz). Netherlands Journal of Agricultural Science. 38:159–173.",
        "Gili OR, Suwarto, Hartono A, Hediyeni Y. 2025. Biomass partitioning of cassava (Manihot esculenta Crantz) at various doses of nitrogen fertilization. Journal of Tropical Crop Science. 12(1):10–17. doi:10.29244/jtcs.12.01.10-17.",
        "Hardiani S, Suwarto, Hapsari DP. 2024. Pertumbuhan varietas ubi kayu (Manihot esculenta Crantz) pada perlakuan irigasi simulasi kondisi bulan kering. Buletin Agrohorti. 12(2):216–226. doi:10.29244/agrob.v12i2.51536.",
        "Hernia R, Wicaksono A, Wibowo A, Damayanti A. 2026. Modelling land use land cover change in Banyumas Regency using remote sensing data for tourism policy evaluation. Jurnal Geografi Lingkungan Tropik. 9(2):3. doi:10.7454/jglitrop.v9i2.204.",
        "Ipadeola OA, Babalola A, Abdullahi KF. 2026. GIS-based multi criteria land suitability assessment for cassava cultivation in Kwara State, Nigeria. Journal of Agriculture and Plant Sciences. 24(1):51–65. doi:10.46763/JAPS2624151i.",
        "Iqbal M, Kamal MR, Mohd Fazly M, Che Man H, Wayayok A. 2020. HYDRUS-1D simulation of soil water dynamics for sweet corn under tropical rainfed condition. Applied Sciences. 10(4):1219. doi:10.3390/app10041219.",
        "Ittipong P, Banterng P, Vorasoot N, Jogloy S, Theerakulpisut P, et al. 2025. Morpho-physiological traits and yield quality for cassava genotypes planted under drought during canopy establishment. PeerJ. 13. doi:10.7717/peerj.20440.",
        "Keramitsoglou I, Sismanidis P, Sykioti O, Pisinaras V, Tsakmakis I, et al. 2023. Sense-GDD: A satellite-derived temperature monitoring service to provide growing degree days. Agriculture. 13(5):1108. doi:10.3390/agriculture13051108.",
        "Kwakye J, Kumi N, Prempeh NA, Mensah C. 2025. Climate variability and agricultural productivity: A time-series regression analysis of cassava, yam, and maize yields in Wenchi, Ghana. European Journal of Sustainable Development Research. 9(4). doi:10.29333/ejosdr/16625.",
        "Lawrence D, Fisher R, Koven C, Oleson K, Swenson S, Vertenstein M. 2018. Technical description of version 5.0 of the Community Land Model (CLM). National Center for Atmospheric Research.",
        "Li S, Cui Y, Zhou Y, Luo Z, Liu J, Zhao M. 2017. The industrial applications of cassava: Current status, opportunities and prospects. Journal of the Science of Food and Agriculture. 97(8):2282–2290. doi:10.1002/jsfa.8287.",
        "Li Y, Li K, Liu X, Zhang Z, Gao Z, et al. 2025. Spatiotemporal evaluation of soil water resources and coupling of crop water demand under dryland conditions. Agriculture. 15(13):1442. doi:10.3390/agriculture15131442.",
        "Mahakosee S, Jogloy S, Vorasoot N, Theerakulpisut P, Banterng P, Kesmala T, Holbrook C, Kvien C. 2019. Seasonal variations in canopy size and yield of Rayong 9 cassava genotype under rainfed and irrigated conditions. Agronomy. 9(7):362. doi:10.3390/agronomy9070362.",
        "Mahakosee S, Jogloy S, Vorasoot N, Theerakulpisut P, Holbrook CC, et al. 2020. Seasonal variations in canopy size, light penetration and photosynthesis of three cassava genotypes with different canopy architectures. Agronomy. 10(10):1554. doi:10.3390/agronomy10101554.",
        "Mahakosee S, Jogloy S, Vorasoot N, Theerakulpisut P, Toomsan B, et al. 2022. Light interception and radiation use efficiency of three cassava genotypes with different plant types and seasonal variations. Agronomy. 12(11):2888. doi:10.3390/agronomy12112888.",
        "Marta AD, Eitzinger J, Kersebaum KC, Todorovic M, Altobelli F. 2018. Assessment and monitoring of crop water use and productivity in response to climate change. The Journal of Agricultural Science. 156(5):575–576. doi:10.1017/S002185961800076X.",
        "Mendoza V, Pazos M, Garduño R. 2021. Thermodynamics of climate change between cloud cover, atmospheric temperature and humidity. Scientific Reports. 11:21244. doi:10.1038/s41598-021-00555-5.",
        "Moreno-Cadena PL, Hoogenboom G, Fisher MJ, Ramirez-Villegas J, Prager SD, et al. 2020. Importance of genetic parameters and uncertainty of Mahinot, a new mechanistic cassava simulation model. European Journal of Agronomy. 115:126031. doi:10.1016/j.eja.2020.126031.",
        "Moreno-Cadena P, Hoogenboom G, Cock JH, Ramirez-Villegas J, Pypers P, et al. 2021. Modeling growth, development and yield of cassava: A review. Field Crops Research. 26:108140.",
        "Moreto VB, Aparecido LEO, Rolim GS, Moraes JRSC. 2018. Agrometeorological models for estimating sweet cassava yield. Pesquisa Agropecuária Tropical. 48(1). doi:10.1590/1983-40632018v4850451.",
        "Nungula EZ, Massawe BJ, Chappa LR, Nhunda DM, Seleiman MF, et al. 2024. Multicriteria land suitability assessment for cassava and bean production using integration of GIS and AHP. Cogent Food & Agriculture. 10(1):2333316. doi:10.1080/23311932.2024.2333316.",
        "Okoma PM, Kayondo SI, Rabbi IY, Moreno-Cadena PL, Hoogenboom G, et al. 2025. Evaluating a cassava crop growth model by optimizing genotype-specific parameters using multienvironment trial breeding data. Frontiers in Plant Science. 16. doi:10.3389/fpls.2025.1535058.",
        "Pane TC, Syaifullah AN, Salsabillah. 2024. Evaluating climate factors affecting cassava production in North Sumatera, Indonesia. IOP Conference Series: Earth and Environmental Science. 1413. doi:10.1088/1755-1315/1431/1/012109.",
        "Paredes P, Urrea RL, Romero AM, Petry M, Cameira MdR, et al. 2025. Estimating the lengths of crop growth stages to define the crop coefficient curves using growing degree days (GDD): Application of the revised FAO56 guidelines. Agricultural Water Management. 319:109758. doi:10.1016/j.agwat.2025.109758.",
        "Pasley H, Brown H, Holzworth D, Whish J, Bell L, et al. 2023. How to build a crop model: A review. Agronomy for Sustainable Development. 43:2. doi:10.1007/s13593-022-00854-9.",
        "Pasquel D, Roux S, Richetti J, Cammarano D, Tisseyre B, et al. 2022. A review of methods to evaluate crop model performance at multiple and changing spatial scales. Precision Agriculture. 23:1489–1513. doi:10.1007/s11119-022-09885-4.",
        "Pereira LS, Allen RG, Paredes P, López-Urrea R, Raes D, Smith M, Kilic A, Salman M. 2025. Crop evapotranspiration: Guidelines for Computing Crop Water Requirements. 2nd edition, revised 2025. Food and Agriculture Organization of the United Nations.",
        "Pereira LFM, Zanetti S, Silva MDA. 2018. Water relations of cassava cultivated under water-deficit levels. Acta Physiologiae Plantarum. 40(13). doi:10.1007/s11738-017-2590-7.",
        "Phanthanong P, Promnikorn K, Kongsil Pasajee, Kraichak E, Jenweerawat S, et al. 2025. Variety-specific responses to climatic and edaphic factors in cassava productivity. Frontiers in Agronomy. 7:1476033. doi:10.3389/fagro.2025.1476033.",
        "Phoncharoen P, Banterng P, Vorasoot N, Jogloy S, Theerakulpisut P, Hoogenboom G. 2019. Growth rates and yields of cassava at different planting dates in a tropical savanna climate. Scientia Agricola. 76(5):376–388. doi:10.1590/1678-992x-2017-0413.",
        "Phuntupan K, Banterng P. 2017. Physiological determinants of storage root yield in three cassava genotypes under different nitrogen supply. The Journal of Agricultural Science. 155(6):978–992. doi:10.1017/S0021859617000053.",
        "Pipatsitee P, Eiumnoh A, Preseartkul P, Taota K, Kongpugdee S, et al. 2018. Application of infrared thermography to assess cassava physiology under water deficit condition. Plant Production Science. 21(4):398–406. doi:10.1080/1343943X.2018.1530943.",
        "Pushpalatha R, Shiny R, Govindan Kutty, Byju G. 2021. Sensitivity analysis of WOFOST for yield simulation of cassava over the major growing areas of India. Indian Journal of Agrometeorology. 23(4):375–380. doi:10.54386/jam.v23i4.140.",
        "Rankine D, Cohen J, Murray F, Moreno-Cadena P, Hoogenboom G, Campbell J, Taylor M, Stephenson T. 2021. Evaluation of DSSAT-MANIHOT-Cassava model to determine potential irrigation benefits for cassava in Jamaica. Agronomy Journal. Published online, 2021.",
        "Rattalino Edreira JI, Mourtzinis S, Azzari G, Andrade JF, Conley SP, Lobell D, Specht JE, Grassini P. 2020. From sunlight to seed: Assessing limits to solar radiation capture and conversion in agro-ecosystems. Agricultural and Forest Meteorology. 280:107775. doi:10.1016/j.agrformet.2019.107775.",
        "Santanoo S, Ittipong P, Vorasoot N, Jogloy S, Vongcharoen K, et al. 2026. Growth, antioxidant, and physiological response associated with tuber yield in cassava under irrigation and late-season drought conditions in a tropical savanna climate. Plants. 15(19). doi:10.3390/plants15193003.",
        "Santanoo S, Vongcharoen K, Banterng P, Vorasoot N, Jogloy S, et al. 2020. Canopy structure and photosynthetic performance of irrigated cassava genotypes growing in different seasons in a tropical savanna climate. Agronomy. 10(12):2018. doi:10.3390/agronomy10122018.",
        "Savva AP, Frenken K. 2001. Irrigation Manual: Planning, Development, Monitoring and Evaluation of Irrigated Agriculture with Farmer Participation. Volume III, Module 8. Food and Agriculture Organization of the United Nations.",
        "Schoffel A, Lopes SJ, Koefender J, Lucio AD, Camera JN, et al. 2022. Adaptation of rapid multiplication method: Cassava stem and root yield at different spacings and transplanting seasons. Anais da Academia Brasileira de Ciências. 94(2):e20191273. doi:10.1590/0001-3765202220191273.",
        "Sianturi RJ. 2023. Pemanfaatan informasi spasial SIG untuk menganalisis risiko tanah longsor di Kabupaten Tapanuli Utara. Jurnal Penelitian Geografi. 12(1):1–11. doi:10.23960/jpg.v12.i1.28293.",
        "Silva RB, Teodoro I, Souza JLd, Junior RAF, Magalhães ID, et al. 2021. Physiological and productive aspects of cassava under different irrigation levels. Bragantia. 80. doi:10.1590/1678-4499.20200501.",
        "Silva RB, Teodoro I, Souza JLD, Junior RAF, Santos MAF, et al. 2023. Water balance and technical-financial performance of irrigation in the cassava cultivation. Revista Ceres. 70(5). doi:10.1590/0034-737X202370050007.",
        "Sismiani A, Rustendi I, Hudoyo CP. 2024. Analisis nilai parameter kuat geser tanah lempung organik akibat perubahan kadar air di sekitar underpass di Desa Kebocoran. Tecno. 25(1):53–62. doi:10.30595/techno.v25i1.17166.",
        "Sonnewald U, Fernie AR. 2018. Next-generation strategies for understanding and influencing source-sink relations in crop plants. Current Opinion in Plant Biology. 43:63–70. doi:10.1016/j.pbi.2018.01.004.",
        "Sutrisno J, Agustono, Fajarningsih RU, Khairiyakh R, Ulfa AN, et al. 2023. The impact of climate change on the production of cassava and sweet potato in Indonesia. IOP Conference Series: Earth and Environmental Science. 1180. doi:10.1088/1755-1315/1180/1/012038.",
        "Sumarni E, Hadi TW, Subagyono K, Syahputra MR. 2020. Integrasi prediksi musim dengan model simulasi pertanian untuk penentuan waktu tanam padi. Jurnal Tanah dan Iklim. 42(2):99–110. doi:10.21082/jti.v42n2.2018.99-110.",
        "Suwarto, Sulistyono E, Prastowo G. 2018. Respons agronomi tiga varietas ubi kayu pada berbagai tingkat kadar air tanah. Jurnal Ilmu Pertanian Indonesia. 23(1):44–51. doi:10.18343/jipi.23.1.44.",
        "Tironi LF, Streck NA, Gubiani PI, Benedetti RP, Freitas CPO. 2017. SIMANIHOT: A process-based model for simulating growth, development and productivity of cassava. Engenharia Agrícola. 37(3):471–483. doi:10.1590/1809-4430-Eng.Agric.v37n3p471-483/2017.",
        "Wokanubun A, Wattimena AY, Ririhena RE. 2020. Potensi dampak perubahan iklim terhadap produksi ubi kayu (Manihot esculenta Crantz) dan pendapatan petani di Desa Wain, Kecamatan Kei Kecil Timur, Kabupaten Maluku Tenggara. Jurnal Budidaya Pertanian. 16(2):206–214. doi:10.30598/jbdp.2020.16.2.206.",
        "Zhou G, Wang Q. 2018. A new nonlinear method for calculating growing degree days. Scientific Reports. 8(1):10149. doi:10.1038/s41598-018-28392-z."
]
    for i, reference in enumerate(report_refs, start=1):
        st.markdown(f'{i}. {reference}')


# ---------- Kalibrasi dan validasi model ----------
with tabs[9]:
    with st.expander("ℹ️ Cara membaca kalibrasi dan validasi", expanded=True):
        st.markdown("**Kalibrasi** mencari nilai parameter terpilih yang meminimalkan fungsi galat terhadap data observasi pada periode 2010–2015. **Validasi** menguji parameter hasil kalibrasi pada periode 2016–2018 tanpa penyetelan ulang. RMSE/MAE menunjukkan besar galat dalam ton/ha; RRMSE/MAPE menyatakan galat relatif; Bias positif berarti simulasi cenderung lebih tinggi dari observasi. R², NSE, dan indeks Willmott (d) memberi sudut pandang tambahan tentang kesesuaian. Interpretasi metrik perlu mempertimbangkan jumlah tahun observasi dan keterbatasan data.")

    st.markdown('<div class="section-title">Kalibrasi dan validasi produktivitas singkong</div>', unsafe_allow_html=True)
    st.markdown("""<div class="note"><b>Periode evaluasi:</b> kalibrasi 2010–2015 dan validasi 2016–2018. Data cuaca harian tersedia sebagai masukan model, sedangkan perbandingan dengan observasi hanya dilakukan pada tahun yang memiliki data produktivitas. Satuan produktivitas adalah <b>ton/ha</b>.</div>""", unsafe_allow_html=True)
    st.write('Kalibrasi mencari kombinasi parameter tanaman yang paling sesuai dengan produktivitas observasi. Parameter tanah dan parameter model lainnya dipertahankan pada nilai dasar; hanya lima parameter tanaman yang ditetapkan sebagai kandidat kalibrasi.')

    # Data cuaca dan produktivitas bawaan dimuat otomatis dari folder project.
    st.markdown('#### 1. Sumber data cuaca dan produktivitas')
    if not PRODUCTIVITY_FILE.exists():
        st.warning(
            'File `Produktivitas_Singkong.xlsx` belum ditemukan. Letakkan file tersebut '
            'sejajar dengan `appv7.py` dan `model.py` agar data produktivitas dapat dimuat otomatis.'
        )
    cal_weather = None
    cal_weather_source = ''
    if region in WEATHER_FILES:
        try:
            cal_weather = read_weather(WEATHER_FILES[region])
            cal_weather_source = WEATHER_FILES[region].name
            st.success(f'Data cuaca {region} dimuat otomatis: {len(cal_weather):,} hari · {cal_weather.tgl.min():%d-%m-%Y} sampai {cal_weather.tgl.max():%d-%m-%Y}.')
        except Exception as exc:
            st.error(f'Data cuaca bawaan tidak dapat dibaca: {exc}')
    else:
        st.info('Wilayah lainnya dipilih. Unggah data cuaca harian dan produktivitas wilayah tersebut.')
        if weather is not None:
            cal_weather = weather.copy()
            cal_weather_source = weather_source
            st.caption(f'Data cuaca dari panel dashboard digunakan sebagai data awal: {weather_source}.')

    weather_override = st.file_uploader('Unggah data cuaca kalibrasi-validasi', type=['csv','xlsx','xls'], key='kv_weather_upload', help='Data harian perlu mencakup musim tanam sampai panen. Format kolom mengikuti format data cuaca dashboard.')
    if weather_override is not None:
        try:
            cal_weather = read_weather(weather_override)
            cal_weather_source = weather_override.name
            st.success(f'Data cuaca unggahan terbaca: {len(cal_weather):,} hari · {cal_weather.tgl.min():%d-%m-%Y} sampai {cal_weather.tgl.max():%d-%m-%Y}.')
        except Exception as exc:
            cal_weather = None
            st.error(f'Data cuaca unggahan tidak dapat dibaca: {exc}')

    obs_upload = st.file_uploader(
        'Ganti data produktivitas observasi (opsional)',
        type=['xlsx','xls','csv'], key='kv_obs_upload',
        help='Secara default dashboard membaca Produktivitas_Singkong.xlsx milik pengguna. Unggah file lain hanya jika ingin mengganti data untuk sesi ini. Gunakan kolom Tahun dan kolom produktivitas wilayah dalam ton/ha.'
    )
    obs_error = None
    obs = pd.DataFrame(columns=['Tahun','Obs'])
    try:
        if obs_upload is not None:
            if obs_upload.name.lower().endswith(('.xlsx','.xls')):
                obs_raw = pd.read_excel(obs_upload)
            else:
                raw = obs_upload.getvalue()
                sep = ';' if b';' in raw.splitlines()[0] else ','
                obs_raw = pd.read_csv(obs_upload, sep=sep)
            obs_source = obs_upload.name
        elif region in ('Tapanuli Utara','Banyumas') and PRODUCTIVITY_FILE.exists():
            obs_raw = pd.read_excel(PRODUCTIVITY_FILE)
            obs_source = PRODUCTIVITY_FILE.name
        else:
            raise ValueError('Unggah data produktivitas untuk wilayah lainnya. Kolom wajib: Tahun dan Produktivitas (ton/ha).')

        norm = {''.join(ch for ch in str(c).lower() if ch.isalnum()): c for c in obs_raw.columns}
        year_col = next((norm[k] for k in ('tahun','year','thn','th') if k in norm), None)
        if year_col is None:
            raise ValueError("Kolom tahun tidak ditemukan. Gunakan nama kolom 'Tahun'.")
        if region in ('Tapanuli Utara','Banyumas'):
            target_norm = ''.join(ch for ch in region.lower() if ch.isalnum())
            value_col = norm.get(target_norm)
        else:
            value_col = next((norm[k] for k in ('produktivitastonha','produktivitas','observation','observasi','obs','yield','tonha') if k in norm), None)
            if value_col is None:
                candidates = [c for c in obs_raw.columns if c != year_col]
                value_col = candidates[0] if len(candidates) == 1 else None
        if value_col is None:
            raise ValueError(f"Kolom produktivitas untuk {region} tidak ditemukan. Gunakan nama kolom '{region}' atau 'Produktivitas (ton/ha)'.")
        obs = pd.DataFrame({
            'Tahun': pd.to_numeric(obs_raw[year_col], errors='coerce'),
            'Obs': pd.to_numeric(obs_raw[value_col].astype(str).str.replace(',','.',regex=False), errors='coerce')
        }).dropna(subset=['Tahun'])
        obs['Tahun'] = obs['Tahun'].astype(int)
        obs = obs.dropna(subset=['Obs']).sort_values('Tahun').reset_index(drop=True)
        if obs['Tahun'].duplicated().any():
            raise ValueError('Terdapat tahun duplikat pada data produktivitas.')
        if (obs['Obs'] <= 0).any():
            raise ValueError('Produktivitas observasi harus lebih besar dari nol. Tahun tanpa data boleh dibiarkan kosong.')
        obs_source_label = f'{obs_source} · kolom {value_col} · ton/ha'
    except Exception as exc:
        obs_error = str(exc)
        obs_source_label = 'Belum tersedia'
        obs = pd.DataFrame(columns=['Tahun','Obs'])

    if obs_error:
        st.error(f'Data produktivitas: {obs_error}')
    else:
        st.success(f'Data produktivitas berhasil dimuat otomatis/dari unggahan: {obs_source_label}.')
        if obs_upload is None and region in ('Tapanuli Utara', 'Banyumas'):
            st.caption(
                'Sumber aktif: file produktivitas yang disediakan pengguna (`Produktivitas_Singkong.xlsx`). '
                'Kolom wilayah dipilih otomatis mengikuti wilayah kajian di sidebar.'
            )
        elif obs_upload is not None:
            st.caption('Sumber aktif: file pengganti yang diunggah pengguna pada sesi ini.')
        st.dataframe(obs, use_container_width=True, hide_index=True)

    cal_years = [y for y in range(2010,2016) if y in set(obs.Tahun.astype(int))] if len(obs) else []
    val_years = [y for y in range(2016,2019) if y in set(obs.Tahun.astype(int))] if len(obs) else []
    c1,c2,c3,c4 = st.columns(4)
    c1.metric('Periode kalibrasi', '2010–2015')
    c2.metric('Observasi kalibrasi', str(len(cal_years)))
    c3.metric('Periode validasi', '2016–2018')
    c4.metric('Observasi validasi', str(len(val_years)))
    if len(obs):
        missing_cal = [y for y in range(2010,2016) if y not in set(obs.Tahun)]
        missing_val = [y for y in range(2016,2019) if y not in set(obs.Tahun)]
        if missing_cal:
            st.info('Produktivitas kalibrasi tidak tersedia untuk tahun ' + ', '.join(map(str,missing_cal)) + '. Tahun tersebut tidak dibandingkan dengan observasi dan tidak diisi nol.')
        if missing_val:
            st.info('Produktivitas validasi tidak tersedia untuk tahun ' + ', '.join(map(str,missing_val)) + '. Tahun tersebut tidak dibandingkan dengan observasi.')
    if region == 'Tapanuli Utara' and len(cal_years) < 5:
        st.warning('Tapanuli Utara memiliki lebih sedikit tahun observasi kalibrasi daripada lima kandidat parameter. Mengoptimasi kelima parameter sekaligus berisiko overfitting; sebaiknya pilih sebagian parameter saja.')

    st.markdown('#### 2. Pengaturan musim tanam dan optimasi')
    a,b,c = st.columns(3)
    plant_md = a.date_input('Tanggal tanam acuan (bulan dan hari)', value=pd.Timestamp(p0['tgl_tanam']).date().replace(year=2020), key='kv_plant_date')
    offset_mode = b.selectbox('Penentuan tahun tanam', ['Otomatis: cocokkan tahun panen','Tahun tanam = tahun observasi','Tanam 1 tahun sebelum observasi','Tanam 2 tahun sebelum observasi'], key='kv_offset_mode')
    n_eval = c.slider('Jumlah kandidat yang diuji', 40, 180, 80, 10, key='kv_n_eval', help='Mengatur banyaknya kombinasi parameter yang dicoba optimizer. Semakin besar nilainya, pencarian berpotensi lebih teliti tetapi proses kalibrasi lebih lama.')
    st.caption('Mode otomatis mencoba tahun tanam yang sama, satu tahun sebelumnya, lalu dua tahun sebelumnya; hasil simulasi dipasangkan berdasarkan tahun panen. Jumlah kandidat mengatur banyaknya percobaan kombinasi parameter, bukan jumlah tahun data.')

    param_defs = {
        'rue': ('RUE (g BK/MJ radiasi global)', 0.30, 1.50),
        'k': ('Koefisien pemadaman cahaya (k)', 0.40, 1.00),
        'sla': ('SLA (cm²/g)', 100.0, 400.0),
        'kg': ('Respirasi pertumbuhan (kg)', 0.05, 0.35),
        'km': ('Respirasi pemeliharaan (km)', 0.001, 0.03),
    }
    param_names = {k:v[0] for k,v in param_defs.items()}
    selected_params = st.multiselect('Parameter yang boleh dikalibrasi', list(param_defs), default=['rue','k'], format_func=lambda x:param_names[x], key='kv_cal_params', help='Hanya RUE, k, SLA, kg, dan km yang tersedia. Parameter tanah, GDD, Kc, kondisi awal, partisi biomassa, dan parameter lainnya tidak diubah oleh proses kalibrasi-validasi.')
    objective = st.radio('Fungsi tujuan optimasi', ['RMSE (ton/ha)','MAPE (%)'], horizontal=True, key='kv_objective')
    st.caption('Nilai awal mengikuti parameter dasar model. Nilai hasil kalibrasi akan langsung digunakan pada validasi tanpa penyetelan ulang.')

    def apply_cal_params(base, keys, vals):
        pp = copy.deepcopy(base)
        for key, value in zip(keys, vals):
            pp[key] = float(value)
        return pp

    def simulate_harvest_year(base, wdata, year, md, mode):
        month,day = md.month, md.day
        offsets = [0,-1,-2] if mode.startswith('Otomatis') else ([0] if mode.startswith('Tahun tanam') else ([-1] if '1 tahun' in mode else [-2]))
        errors=[]
        for off in offsets:
            try:
                plant = pd.Timestamp(year=int(year)+off, month=month, day=day)
                pp = copy.deepcopy(base)
                pp['tgl_tanam'] = plant
                sim = simulate(pp, wdata)
                harvest = pd.Timestamp(sim.iloc[-1]['Tanggal'])
                if harvest.year == int(year):
                    return {'Tahun':int(year),'Tanam':plant,'Panen':harvest,'HST':int(sim.iloc[-1]['HST']),'Obs':np.nan,'Sim':float(sim.iloc[-1]['ProdUmbiBasah_ton_ha']),'Catatan':''}
                errors.append(f'panen {harvest:%Y-%m-%d}, bukan tahun {year}')
            except Exception as exc:
                errors.append(str(exc))
        raise ValueError(' / '.join(errors[-2:]) or 'Musim tanam tidak ditemukan.')

    def evaluate_years(base, wdata, obs_data, years, md, mode):
        rows=[]
        for yr in years:
            matched = obs_data.loc[obs_data.Tahun == int(yr), 'Obs']
            if matched.empty:
                continue
            ob = float(matched.iloc[0])
            try:
                row = simulate_harvest_year(base,wdata,int(yr),md,mode)
                row['Obs'] = ob
            except Exception as exc:
                row = {'Tahun':int(yr),'Tanam':None,'Panen':None,'HST':np.nan,'Obs':ob,'Sim':np.nan,'Catatan':str(exc)}
            rows.append(row)
        return pd.DataFrame(rows)

    def calculate_metrics(ev):
        d = ev.dropna(subset=['Obs','Sim']) if len(ev) else pd.DataFrame(columns=['Obs','Sim'])
        if len(d) == 0:
            return pd.DataFrame([{'n':0,'RMSE':np.nan,'RRMSE (%)':np.nan,'MAE':np.nan,'MAPE (%)':np.nan,'Bias':np.nan,'R²':np.nan,'NSE':np.nan,'d':np.nan}])
        o = d.Obs.to_numpy(float); q = d.Sim.to_numpy(float); e = q-o
        rmse = float(np.sqrt(np.mean(e**2)))
        sst = float(np.sum((o-o.mean())**2))
        den = float(np.sum((np.abs(q-o.mean())+np.abs(o-o.mean()))**2))
        return pd.DataFrame([{
            'n':len(d),'RMSE':rmse,'RRMSE (%)':100*rmse/o.mean(),
            'MAE':float(np.mean(np.abs(e))),'MAPE (%)':float(100*np.mean(np.abs(e)/o)),
            'Bias':float(e.mean()),
            'R²':float(np.corrcoef(o,q)[0,1]**2) if len(d)>=2 and np.std(o)>0 and np.std(q)>0 else np.nan,
            'NSE':1-float(np.sum(e**2))/sst if len(d)>=2 and sst>0 else np.nan,
            'd':1-float(np.sum(e**2))/den if len(d)>=2 and den>0 else np.nan
        }])

    kv_tabs = st.tabs(['Data & pengaturan','Hasil kalibrasi','Hasil validasi'])
    with kv_tabs[0]:
        st.markdown('**Ringkasan ketersediaan data**')
        if cal_weather is None:
            st.warning('Data cuaca belum tersedia atau belum dapat dibaca. Lengkapi unggahan data cuaca sebelum menjalankan kalibrasi.')
        else:
            st.write(f'Sumber cuaca: **{cal_weather_source}** · {cal_weather.tgl.min():%d %b %Y} – {cal_weather.tgl.max():%d %b %Y} · {len(cal_weather):,} hari.')
            weather_years = set(pd.to_datetime(cal_weather.tgl).dt.year.unique().tolist())
            missing_weather = [y for y in range(2009,2019) if y not in weather_years]
            if missing_weather:
                st.warning('Tahun kalender yang tidak tercakup dalam data cuaca: '+', '.join(map(str,missing_weather))+'. Pastikan rentang cuaca mencakup musim tanam hingga panen untuk setiap tahun observasi.')
        if not obs_error:
            st.write(f'Sumber produktivitas: **{obs_source_label}**.')
        st.markdown('**Tahun yang benar-benar dipakai dalam evaluasi**')
        st.write(f'Kalibrasi: {", ".join(map(str,cal_years)) if cal_years else "belum ada observasi"}.')
        st.write(f'Validasi: {", ".join(map(str,val_years)) if val_years else "belum ada observasi"}.')
        st.caption('Tahun dengan nilai produktivitas kosong tetap boleh tercakup dalam data cuaca, tetapi tidak masuk ke perhitungan metrik.')

    can_run = cal_weather is not None and len(cal_years)>0 and len(selected_params)>0 and obs_error is None
    if st.button('▶ Jalankan kalibrasi 2010–2015', type='primary', disabled=not can_run, key='kv_run_calibration'):
        try:
            base = copy.deepcopy(p0)
            keys = list(selected_params)
            bounds = [(param_defs[k][1],param_defs[k][2]) for k in keys]
            start_vals = [float(np.clip(base[k],lo,hi)) for k,(lo,hi) in zip(keys,bounds)]
            years = list(cal_years)
            if len(keys) >= len(years):
                st.warning(f'{len(keys)} parameter dioptimasi menggunakan {len(years)} tahun observasi. Risiko overfitting cukup tinggi; hasil validasi independen menjadi penentu penting.')

            def objective_fn(vals):
                pp = apply_cal_params(base,keys,vals)
                ev = evaluate_years(pp,cal_weather,obs,years,plant_md,offset_mode)
                if len(ev) != len(years) or ev.Sim.isna().any():
                    return 1e9
                errors = ev.Sim.to_numpy(float)-ev.Obs.to_numpy(float)
                if objective.startswith('MAPE'):
                    return float(100*np.mean(np.abs(errors)/ev.Obs.to_numpy(float)))
                return float(np.sqrt(np.mean(errors**2)))

            rng = np.random.default_rng(42)
            m = len(keys)
            n_lhs = max(20,int(round(.45*n_eval)))
            U = np.column_stack([(rng.permutation(n_lhs)+rng.random(n_lhs))/n_lhs for _ in range(m)])
            u0 = np.asarray([(v-lo)/(hi-lo) for v,(lo,hi) in zip(start_vals,bounds)],dtype=float)
            U = np.vstack([np.clip(u0,0,1),U])
            def from_unit(u):
                return np.asarray([lo+np.clip(u[j],0,1)*(hi-lo) for j,(lo,hi) in enumerate(bounds)])
            def f_unit(u):
                clipped = np.clip(np.asarray(u,dtype=float),0,1)
                penalty = 10.0*float(np.sum((np.asarray(u)-clipped)**2))
                return objective_fn(from_unit(clipped))+penalty
            best_u = None; best_score = np.inf; history=[]
            bar = st.progress(0)
            for i,candidate in enumerate(U):
                score = f_unit(candidate)
                if score < best_score:
                    best_score = score; best_u = candidate.copy()
                history.append(best_score)
                bar.progress((i+1)/len(U))
            simplex = [best_u.copy()]
            for j in range(m):
                v = best_u.copy()
                v[j] = min(1.0,v[j]+.05) if v[j] <= .95 else max(0.0,v[j]-.05)
                simplex.append(v)
            simplex = np.asarray(simplex)
            fvals = np.asarray([f_unit(v) for v in simplex])
            n2 = max(10,int(n_eval)-len(U))
            for _ in range(n2):
                order = np.argsort(fvals); simplex = simplex[order]; fvals = fvals[order]
                if fvals[0] < best_score:
                    best_score = float(fvals[0]); best_u = simplex[0].copy()
                history.append(best_score)
                centroid = simplex[:-1].mean(axis=0); worst = simplex[-1]
                reflected = centroid+(centroid-worst); fr = f_unit(reflected)
                if fvals[0] <= fr < fvals[-2]:
                    simplex[-1] = np.clip(reflected,0,1); fvals[-1] = fr
                elif fr < fvals[0]:
                    expanded = centroid+2.0*(reflected-centroid); fe = f_unit(expanded)
                    if fe < fr: simplex[-1] = np.clip(expanded,0,1); fvals[-1] = fe
                    else: simplex[-1] = np.clip(reflected,0,1); fvals[-1] = fr
                else:
                    contracted = centroid+.5*(worst-centroid) if fr >= fvals[-1] else centroid+.5*(reflected-centroid)
                    fc = f_unit(contracted)
                    if fc < min(fr,fvals[-1]): simplex[-1] = np.clip(contracted,0,1); fvals[-1] = fc
                    else:
                        for j in range(1,len(simplex)):
                            simplex[j] = simplex[0]+.5*(simplex[j]-simplex[0]); fvals[j] = f_unit(simplex[j])
                if np.max(np.abs(simplex-simplex[0])) < 1e-5:
                    break
            best_idx = int(np.argmin(fvals))
            if fvals[best_idx] < best_score:
                best_u = simplex[best_idx].copy()
            best_vals = from_unit(best_u)
            best_score = objective_fn(best_vals)
            if best_score >= 1e8:
                raise ValueError('Tidak ada kombinasi parameter yang menghasilkan simulasi valid untuk semua tahun kalibrasi. Periksa kelengkapan data cuaca, tanggal tanam, dan ambang GDD.')
            calibrated = apply_cal_params(base,keys,best_vals)
            ev_cal = evaluate_years(calibrated,cal_weather,obs,years,plant_md,offset_mode)
            st.session_state['kv_cal_result'] = {
                'base':base,'params':calibrated,'keys':keys,'values':best_vals,'score':best_score,
                'history':history,'ev_cal':ev_cal,'years':years,'plant_md':plant_md,
                'offset_mode':offset_mode,'region':region,'objective':objective,'weather_source':cal_weather_source
            }
            st.session_state.pop('kv_val_result',None)
            st.success(f'Kalibrasi selesai. {objective} terbaik = {best_score:.3f}.')
        except Exception as exc:
            st.error(f'Kalibrasi gagal: {exc}')

    cal_result = st.session_state.get('kv_cal_result')
    if cal_result and cal_result.get('region') != region:
        st.warning('Hasil kalibrasi tersimpan untuk wilayah lain. Jalankan ulang kalibrasi untuk wilayah yang sedang dipilih.')
        cal_result = None

    with kv_tabs[1]:
        if not cal_result:
            st.info('Belum ada hasil kalibrasi untuk wilayah ini. Buka tab Data & pengaturan, lalu jalankan kalibrasi.')
        else:
            st.markdown(f"**Wilayah:** {cal_result['region']} · **Tahun observasi:** {', '.join(map(str,cal_result['years']))} · **Fungsi tujuan:** {cal_result['objective']}")
            param_rows=[]
            for k,v in zip(cal_result['keys'],cal_result['values']):
                param_rows.append({'Parameter':param_names[k],'Nilai awal':float(cal_result['base'][k]),'Nilai hasil kalibrasi':float(v)})
            st.markdown('**Parameter hasil kalibrasi**')
            st.dataframe(pd.DataFrame(param_rows),use_container_width=True,hide_index=True)
            ev = cal_result['ev_cal'].copy()
            ev['Galat (ton/ha)'] = ev.Sim-ev.Obs
            ev['Galat (%)'] = 100*(ev.Sim-ev.Obs)/ev.Obs
            st.markdown('**Perbandingan produktivitas kalibrasi**')
            st.caption('Obs adalah produktivitas observasi, Sim adalah hasil model. Galat = Sim − Obs; galat positif berarti model melebihkan hasil, sedangkan galat negatif berarti model merendahkan hasil.')
            st.dataframe(ev,use_container_width=True,hide_index=True)
            st.dataframe(calculate_metrics(ev).round(4),use_container_width=True,hide_index=True)
            st.caption('n = jumlah pasangan observasi-simulasi yang valid. RMSE dan MAE makin kecil makin baik; MAPE/RRMSE menunjukkan galat relatif. Bias mendekati nol menunjukkan tidak ada kecenderungan sistematis yang besar.')
            hist = pd.DataFrame({'Evaluasi':np.arange(1,len(cal_result['history'])+1),'Nilai objektif terbaik':cal_result['history']})
            with st.expander('Lihat proses konvergensi optimasi'):
                st.plotly_chart(px.line(hist,x='Evaluasi',y='Nilai objektif terbaik',title='Konvergensi optimasi kalibrasi'),use_container_width=True,key='kv_cal_convergence')
            st.download_button('Unduh hasil kalibrasi (CSV)',ev.to_csv(index=False).encode('utf-8-sig'),'hasil_kalibrasi_2010_2015.csv','text/csv')
            if st.button('Terapkan lima parameter hasil kalibrasi ke simulasi utama',key='kv_apply_cal_params'):
                st.session_state['calibrated_params_for_export'] = copy.deepcopy(cal_result['params'])
                st.success('Parameter hasil kalibrasi tersimpan. Parameter lainnya tetap menggunakan nilai dasar model.')

    with kv_tabs[2]:
        if not cal_result:
            st.info('Validasi dapat dijalankan setelah kalibrasi selesai.')
        elif not val_years:
            st.warning('Tidak ada data produktivitas observasi untuk tahun validasi 2016–2018.')
        else:
            st.markdown('Validasi menggunakan **parameter hasil kalibrasi tanpa penyetelan ulang**. Dengan demikian, validasi tetap independen dari proses optimasi.')
            if st.button('▶ Jalankan validasi 2016–2018',type='primary',key='kv_run_validation'):
                try:
                    ev_val = evaluate_years(cal_result['params'],cal_weather,obs,list(val_years),cal_result['plant_md'],cal_result['offset_mode'])
                    if ev_val.empty or ev_val.Sim.isna().any():
                        failed = ev_val.loc[ev_val.Sim.isna(),['Tahun','Catatan']].to_dict('records') if len(ev_val) else []
                        raise ValueError(f'Simulasi validasi tidak berhasil pada semua tahun. Detail: {failed}')
                    st.session_state['kv_val_result'] = {'ev':ev_val,'region':region,'params':copy.deepcopy(cal_result['params'])}
                    st.success('Validasi selesai menggunakan parameter hasil kalibrasi.')
                except Exception as exc:
                    st.error(f'Validasi gagal: {exc}')
            val_result = st.session_state.get('kv_val_result')
            if val_result and val_result.get('region') == region:
                ve = val_result['ev'].copy()
                ve['Galat (ton/ha)'] = ve.Sim-ve.Obs
                ve['Galat (%)'] = 100*(ve.Sim-ve.Obs)/ve.Obs
                st.markdown('**Perbandingan produktivitas validasi**')
                st.caption('Tabel membandingkan hasil model yang parameternya sudah dikalibrasi dengan observasi pada tahun validasi yang tidak dipakai untuk optimasi.')
                st.dataframe(ve,use_container_width=True,hide_index=True)
                st.dataframe(calculate_metrics(ve).round(4),use_container_width=True,hide_index=True)
                st.caption('Metrik validasi menunjukkan kemampuan model pada data yang tidak digunakan untuk mencari parameter. Nilai metrik perlu dibaca bersama n dan rentang produktivitas observasi.')
                m = calculate_metrics(ve).iloc[0]
                mape = m['MAPE (%)']; rrmse = m['RRMSE (%)']
                status = 'Baik (memenuhi)' if np.isfinite(mape) and np.isfinite(rrmse) and mape<20 and rrmse<20 else ('Cukup' if np.isfinite(mape) and np.isfinite(rrmse) and mape<50 and rrmse<30 else 'Belum memadai')
                st.info(f'Penilaian indikatif: {status}. Kriteria ini merupakan panduan interpretasi, bukan batas universal kelayakan model.')
                st.download_button('Unduh hasil validasi (CSV)',ve.to_csv(index=False).encode('utf-8-sig'),'hasil_validasi_2016_2018.csv','text/csv')

    # ---------- Tiga grafik ringkasan kalibrasi-validasi ----------
    cal_result_for_plot = st.session_state.get('kv_cal_result')
    val_result_for_plot = st.session_state.get('kv_val_result')
    if (cal_result_for_plot and val_result_for_plot
            and cal_result_for_plot.get('region') == region
            and val_result_for_plot.get('region') == region):
        st.markdown('### Visualisasi kesesuaian model')
        st.caption('Tiga grafik berikut merangkum hasil kalibrasi, validasi, dan kedekatan seluruh hasil simulasi terhadap data produktivitas BPS.')
        cal_plot = cal_result_for_plot['ev_cal'].dropna(subset=['Obs','Sim']).copy()
        val_plot = val_result_for_plot['ev'].dropna(subset=['Obs','Sim']).copy()
        fig_cal = go.Figure()
        fig_cal.add_trace(go.Scatter(x=cal_plot['Tahun'], y=cal_plot['Obs'], mode='lines+markers', name='Observasi', line=dict(color='#202020', width=2), marker=dict(symbol='circle', size=8)))
        fig_cal.add_trace(go.Scatter(x=cal_plot['Tahun'], y=cal_plot['Sim'], mode='lines+markers', name='Hasil kalibrasi', line=dict(color='#FFC857', width=3, dash='dash'), marker=dict(symbol='triangle-up', size=9, color='#FFC857')))
        fig_cal.update_layout(title='KALIBRASI: observasi vs simulasi', xaxis_title='Tahun', yaxis_title='Umbi basah (ton/ha)', template='plotly_white', legend=dict(orientation='h', y=1.12, bgcolor='rgba(0,0,0,0)'), margin=dict(l=35,r=20,t=65,b=35), plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        fig_val = go.Figure()
        fig_val.add_trace(go.Scatter(x=val_plot['Tahun'], y=val_plot['Obs'], mode='lines+markers', name='Observasi', line=dict(color='#202020', width=2), marker=dict(symbol='circle', size=8)))
        fig_val.add_trace(go.Scatter(x=val_plot['Tahun'], y=val_plot['Sim'], mode='lines+markers', name='Hasil validasi', line=dict(color='#35C7FF', width=3, dash='dash'), marker=dict(symbol='triangle-up', size=9, color='#35C7FF')))
        fig_val.update_layout(title='VALIDASI: observasi vs simulasi', xaxis_title='Tahun', yaxis_title='Umbi basah (ton/ha)', template='plotly_white', legend=dict(orientation='h', y=1.12, bgcolor='rgba(0,0,0,0)'), margin=dict(l=35,r=20,t=65,b=35), plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        top_left, top_right = st.columns(2)
        top_left.plotly_chart(fig_cal, use_container_width=True, key='kv_summary_cal_three')
        top_right.plotly_chart(fig_val, use_container_width=True, key='kv_summary_val_three')

        combined = pd.concat([
            cal_plot.assign(Periode='Kalibrasi', Simbol='circle'),
            val_plot.assign(Periode='Validasi', Simbol='triangle-up')
        ], ignore_index=True)
        lo = float(min(combined['Obs'].min(), combined['Sim'].min()))
        hi = float(max(combined['Obs'].max(), combined['Sim'].max()))
        pad = max((hi-lo)*0.12, 0.5)
        lo, hi = lo-pad, hi+pad
        xx = np.linspace(lo, hi, 100)
        fig_fit = go.Figure()
        fig_fit.add_trace(go.Scatter(x=xx, y=xx*1.10, mode='lines', line=dict(width=0), showlegend=False, hoverinfo='skip'))
        fig_fit.add_trace(go.Scatter(x=xx, y=xx*0.90, mode='lines', fill='tonexty', fillcolor='rgba(74,180,112,0.16)', line=dict(width=0), name='Toleransi ±10%', hoverinfo='skip'))
        fig_fit.add_trace(go.Scatter(x=[lo,hi], y=[lo,hi], mode='lines', line=dict(color='#666', dash='dash', width=1.5), name='Garis ideal 1:1'))
        for period, symbol, color in [('Kalibrasi','circle','#24618a'),('Validasi','triangle-up','#39834a')]:
            d = combined[combined['Periode']==period]
            fig_fit.add_trace(go.Scatter(x=d['Obs'], y=d['Sim'], mode='markers+text', text=d['Tahun'].astype(str), textposition='top center', name=f'{period} (n={len(d)})', marker=dict(symbol=symbol, size=10, color=color)))
        # Kotak ringkasan metrik di dalam grafik, seperti contoh yang diberikan.
        cal_m = calculate_metrics(cal_plot).iloc[0]
        val_m = calculate_metrics(val_plot).iloc[0]
        note = (
            f"Kalibrasi (n = {int(cal_m['n'])})<br>"
            f"RMSE = {cal_m['RMSE']:.3f} ton/ha | MAPE = {cal_m['MAPE (%)']:.2f}%<br>"
            f"Validasi (n = {int(val_m['n'])})<br>"
            f"RMSE = {val_m['RMSE']:.3f} ton/ha | MAPE = {val_m['MAPE (%)']:.2f}%"
        )
        fig_fit.update_layout(
            title='Kesesuaian model dengan BPS',
            xaxis_title='Hasil observasi BPS (ton/ha)',
            yaxis_title='Hasil simulasi model (ton/ha)',
            template='plotly_white',
            margin=dict(l=45,r=25,t=65,b=45),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            legend=dict(orientation='h', y=-0.22, bgcolor='rgba(0,0,0,0)'),
            annotations=[dict(
                xref='paper', yref='paper', x=0.025, y=0.975,
                xanchor='left', yanchor='top', text=note,
                showarrow=False, align='left',
                bgcolor='rgba(255,255,255,0.78)',
                bordercolor='rgba(90,90,90,0.45)', borderwidth=1,
                borderpad=5, font=dict(size=10, color='#333333')
            )]
        )
        fig_fit.update_xaxes(range=[lo,hi], scaleanchor='y', scaleratio=1)
        fig_fit.update_yaxes(range=[lo,hi])
        bottom = st.columns([1,3,1])
        bottom[1].plotly_chart(fig_fit, use_container_width=True, key='kv_summary_fit_three')
    elif cal_result_for_plot and cal_result_for_plot.get('region') == region:
        st.info('Grafik ringkasan tiga panel akan tampil setelah hasil validasi 2016–2018 selesai dijalankan.')

    with st.expander('Keterangan metrik evaluasi',expanded=False):
        st.markdown('- **RMSE** dan **MAE**: besar galat simulasi dalam ton/ha.\n- **RRMSE** dan **MAPE**: galat relatif dalam persen.\n- **Bias**: rata-rata selisih simulasi dikurangi observasi; nilai positif menunjukkan model cenderung melebihkan hasil.\n- **R²**: koefisien determinasi berdasarkan korelasi observasi dan simulasi.\n- **NSE**: efisiensi Nash–Sutcliffe.\n- **d**: indeks kesesuaian Willmott.')

