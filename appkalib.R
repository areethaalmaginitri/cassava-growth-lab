# =====================================================================
# DASHBOARD SHINY - MODEL PERTUMBUHAN SINGKONG (Manihot esculenta Crantz)
# Konsep model sama dengan model_singkong.R:
#   Gambar 1 Perkembangan : GDD harian = maks(0,(Tmax+Tmin)/2 - Tb); 4 fase (init, dev, mid, late)
#   Gambar 2 Pertumbuhan  : Qint (k, LAI) -> Bp -> Ba (x WDF) -> daun, batang, akar, umbi (- respirasi)
#   Gambar 3 Neraca air   : hujan, intersepsi, Em, Etm, Tm, Es, Ta, KAT, perkolasi, KL, TLP
# Wilayah: Tapanuli Utara dan Banyumas (parameter default terpisah, lihat param_wilayah)
# Tab "Kalibrasi dan Validasi": bandingkan umbi basah simulasi dengan produktivitas observasi per tahun
# Jalankan: shiny::runApp("singkong_shiny")   (paket: shiny; readxl bila memakai .xlsx)
# =====================================================================
library(shiny)

# >>> WILAYAH YANG TERPILIH SAAT APLIKASI PERTAMA DIBUKA: "Tapanuli Utara" atau "Banyumas" <<<
wilayah_awal <- "Tapanuli Utara"
# File iklim bawaan tiap wilayah (dibaca otomatis bila ada di folder app)
file_wilayah <- c("Tapanuli Utara" = "Data_Iklim_Tapanuli_Utara.csv",
                  "Banyumas"       = "Data_Iklim_Banyumas.csv")

# ---------------------------------------------------------------------
# 1. PARAMETER DEFAULT (nilai dan sumber: lihat tab "Catatan parameter")
# ---------------------------------------------------------------------
partisi_default <- rbind(
  "Fase-1" = c(0.45, 0.30, 0.25, 0.00),
  "Fase-2" = c(0.45, 0.30, 0.20, 0.05),
  "Fase-3" = c(0.21, 0.23, 0.06, 0.50),
  "Fase-4" = c(0.10, 0.15, 0.05, 0.70))
colnames(partisi_default) <- c("daun", "batang", "akar", "umbi")
nama_fase <- c("1 Inisiasi", "2 Perkembangan", "3 Batang-Daun", "4 Pematangan")

# Parameter dasar (nilai yang sama untuk kedua wilayah)
param_dasar <- list(
  tgl_tanam = as.Date("2015-01-01"), Lat = 0, Alt = 0, tinggi_angin = 2,
  tb = 10, gdd_fase = c(260, 510, 1260, 850),
  k = 0.78, sla = 242.613, rue = 1.64, kg = 0.11, km = 0.0005,
  LAI_awal = 0.89, wdaun_awal = 82.73, wbatang_awal = 520.11, wakar_awal = 3.37, wumbi_awal = 950.45,
  partisi = partisi_default,
  KATawal = 0.3245, KL = 0.40, TLP = 0.0455, Zr = 600,
  runoff_frac = 0.4, coef_Ic = 0.4233, LAI_maks_Ic = 3.0,
  kc_fase = c(0.30, 0.55, 0.80, 0.55),
  U = 8.0, alpha = 3.5, reset_hujan = 5.0,
  KA_umbi = 65,   # kadar air umbi segar (%), untuk konversi bobot kering -> basah
  sen_daun = 0)   # laju gugur daun (g/g/hari); 0 = tanpa gugur daun (perilaku model lama)

# Parameter per wilayah: tiap wilayah punya daftar sendiri. Ubah nilai di sini untuk membedakan
# parameter antarwilayah (modifyList menimpa nilai dasar di atas). Elevasi = titik tengah rentang.
param_wilayah <- list(
  "Tapanuli Utara" = modifyList(param_dasar, list(Lat = 2.2614, Alt = 925)),    # elevasi 150-1700 m
  "Banyumas"       = modifyList(param_dasar, list(Lat = -7.53,  Alt = 1550)))   # elevasi 0-3100 m
stopifnot(wilayah_awal %in% names(param_wilayah))

# Daftar id input -> nilai default (dipakai UI, tombol reset, dan pemuatan parameter wilayah)
nm_organ <- c("daun", "batang", "akar", "umbi")
default_input <- function(d = param_wilayah[[wilayah_awal]]) {
  x <- d[c("Lat", "Alt", "tinggi_angin", "tb", "k", "sla", "rue", "kg", "km", "LAI_awal",
           "wdaun_awal", "wbatang_awal", "wakar_awal", "wumbi_awal", "KATawal", "KL", "TLP", "Zr", "runoff_frac", "coef_Ic",
           "LAI_maks_Ic", "U", "alpha", "reset_hujan", "KA_umbi", "sen_daun", "tgl_tanam")]
  for (i in 1:4) {
    x[[paste0("gdd_", i)]] <- d$gdd_fase[i]
    x[[paste0("kc_", i)]] <- d$kc_fase[i]
  }
  for (r in 1:4) for (o in nm_organ) x[[paste("pt", r, o, sep = "_")]] <- d$partisi[r, o]
  x
}

param_dari_input <- function(input) {
  g <- function(id) { v <- input[[id]]; if (is.null(v) || length(v) != 1) NA_real_ else v }
  pt <- matrix(NA_real_, 4, 4, dimnames = list(paste0("Fase-", 1:4), nm_organ))
  for (r in 1:4) for (o in nm_organ) pt[r, o] <- g(paste("pt", r, o, sep = "_"))
  tgl <- input$tgl_tanam
  list(
    tgl_tanam = if (is.null(tgl)) as.Date(NA) else as.Date(tgl),
    Lat = g("Lat"), Alt = g("Alt"), tinggi_angin = g("tinggi_angin"), tb = g("tb"),
    gdd_fase = vapply(1:4, function(i) g(paste0("gdd_", i)), 0),
    k = g("k"), sla = g("sla"), rue = g("rue"), kg = g("kg"), km = g("km"),
    LAI_awal = g("LAI_awal"), wdaun_awal = g("wdaun_awal"), wbatang_awal = g("wbatang_awal"),
    wakar_awal = g("wakar_awal"), wumbi_awal = g("wumbi_awal"),
    partisi = pt,
    KATawal = g("KATawal"), KL = g("KL"), TLP = g("TLP"), Zr = g("Zr"),
    runoff_frac = g("runoff_frac"), coef_Ic = g("coef_Ic"), LAI_maks_Ic = g("LAI_maks_Ic"),
    kc_fase = vapply(1:4, function(i) g(paste0("kc_", i)), 0),
    U = g("U"), alpha = g("alpha"), reset_hujan = g("reset_hujan"), KA_umbi = g("KA_umbi"),
    sen_daun = g("sen_daun"))
}

# ---------------------------------------------------------------------
# 2. BACA DATA CUACA
# ---------------------------------------------------------------------
baca_cuaca <- function(path, nama = path) {
  if (grepl("\\.xlsx?$", nama, ignore.case = TRUE)) {
    if (!requireNamespace("readxl", quietly = TRUE))
      stop("Instal dulu: install.packages('readxl')")
    d <- as.data.frame(readxl::read_excel(path))
  } else {
    b1 <- readLines(path, n = 1, warn = FALSE)
    sep <- if (grepl(";", b1, fixed = TRUE)) ";" else ","
    d <- read.csv(path, sep = sep, check.names = FALSE, stringsAsFactors = FALSE)
  }
  nn <- gsub("[^a-z0-9]", "", tolower(names(d)))
  cari <- function(alias) { j <- which(nn %in% alias); if (length(j)) j[1] else NA_integer_ }
  idx <- c(tgl = cari(c("tgl", "tanggal", "date", "waktu")),
           tmax = cari(c("tmax", "tmaks", "tx", "suhumax", "suhumaks", "suhumaksimum", "tmaksimum")),
           tmin = cari(c("tmin", "tn", "suhumin", "suhuminimum", "tminimum")),
           suhu = cari(c("suhu", "tavg", "tmean", "tave", "suhurerata", "suhurata", "suhuratarata")),
           rh = cari(c("rh", "rhavg", "kelembaban", "kelembapan")),
           ch = cari(c("ch", "curahhujan", "hujan", "rr", "rain", "precip")),
           Rs = cari(c("rs", "radiasi", "srad", "radiasimatahari", "solar")),
           angin = cari(c("angin", "ws", "wind", "windspeed", "kecepatanangin")))
  if (anyNA(idx[c("tgl", "rh", "ch", "Rs", "angin")])) {
    if (ncol(d) == 6) {           # format lama: tgl, suhu, rh, ch, Rs, angin
      idx <- c(tgl = 1, tmax = NA, tmin = NA, suhu = 2, rh = 3, ch = 4, Rs = 5, angin = 6)
    } else stop("Kolom tidak dikenali. Header yang dibutuhkan: tgl, tmax, tmin, (suhu opsional), rh, ch, Rs, angin. Ditemukan: ",
                paste(names(d), collapse = ", "))
  }
  if (is.na(idx[["suhu"]]) && anyNA(idx[c("tmax", "tmin")]))
    stop("Data harus memiliki kolom tmax dan tmin (atau suhu).")
  tg <- d[[idx[["tgl"]]]]
  if (inherits(tg, "POSIXt")) {
    tg <- as.Date(tg)
  } else if (inherits(tg, "Date")) {
  } else if (is.numeric(tg)) {
    tg <- as.Date(tg, origin = "1899-12-30")
  } else {
    tg <- as.Date(as.character(tg), tryFormats = c("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"))
  }
  nm_ <- function(j) if (is.na(j)) rep(NA_real_, nrow(d)) else suppressWarnings(as.numeric(d[[j]]))
  out <- data.frame(tgl = tg, tmax = nm_(idx[["tmax"]]), tmin = nm_(idx[["tmin"]]),
                    suhu = nm_(idx[["suhu"]]), rh = nm_(idx[["rh"]]), ch = nm_(idx[["ch"]]),
                    Rs = nm_(idx[["Rs"]]), angin = nm_(idx[["angin"]]))
  if (anyNA(out$tgl) || anyDuplicated(out$tgl)) stop("Tanggal tidak valid atau duplikat.")
  tanpa <- all(is.na(out$tmax)) || all(is.na(out$tmin))
  if (tanpa) { out$tmax <- out$suhu; out$tmin <- out$suhu }   # tanpa Tmax/Tmin: GDD memakai suhu rerata
  sel <- is.na(out$suhu); out$suhu[sel] <- (out$tmax[sel] + out$tmin[sel]) / 2
  if (any(out$tmax < out$tmin, na.rm = TRUE)) stop("Ada Tmax < Tmin pada data.")
  out <- out[order(out$tgl), , drop = FALSE]
  attr(out, "tanpa_tmaxmin") <- tanpa
  out
}

# ---------------------------------------------------------------------
# 3. MODEL SIMULASI (sama dengan model_singkong.R; parameter lewat daftar p)
# ---------------------------------------------------------------------
simulasi_singkong <- function(p, data0) {
  list2env(p, environment())
  nb <- length(gdd_fase)
  
  param <- list(Lat=Lat, Alt=Alt, tinggi_angin=tinggi_angin, tb=tb, k=k, sla=sla, rue=rue,
                kg=kg, km=km, LAI_awal=LAI_awal, wdaun_awal=wdaun_awal, wbatang_awal=wbatang_awal,
                wakar_awal=wakar_awal, wumbi_awal=wumbi_awal,
                KATawal=KATawal, KL=KL, TLP=TLP, Zr=Zr, runoff_frac=runoff_frac, coef_Ic=coef_Ic,
                LAI_maks_Ic=LAI_maks_Ic, U=U, alpha=alpha, reset_hujan=reset_hujan, KA_umbi=KA_umbi,
                sen_daun=sen_daun)
  kosong <- names(param)[!vapply(param, function(x)
    is.numeric(x) && length(x) == 1 && is.finite(x), logical(1))]
  if (length(kosong)) stop("Isi parameter ini: ", paste(kosong, collapse=", "))
  if (length(tgl_tanam) != 1 || is.na(tgl_tanam)) stop("Isi tanggal tanam.")
  if (nb != 4 || any(!is.finite(gdd_fase)) || any(gdd_fase <= 0))
    stop("Ambang GDD fase 1 sampai 4 harus diisi dan positif.")
  if (!is.matrix(partisi) || nrow(partisi) != nb || ncol(partisi) != 4 ||
      anyNA(partisi) || any(partisi < 0) || any(abs(rowSums(partisi) - 1) > 1e-6))
    stop("Partisi: semua nilai harus >=0 dan jumlah tiap fase = 1 (gunakan tombol 'Normalkan partisi').")
  if (length(kc_fase) != 4 || any(!is.finite(kc_fase)) || any(kc_fase <= 0))
    stop("Isi Kc dengan 4 nilai positif (init, dev, mid, late).")
  if (any(c(k, sla, rue, Zr, U, alpha, reset_hujan, LAI_maks_Ic) <= 0) ||
      kg < 0 || kg >= 1 || km < 0 || LAI_awal <= 0 || wdaun_awal <= 0 || wbatang_awal < 0 || wakar_awal < 0 ||
      wumbi_awal < 0 ||
      TLP < 0 || TLP > KATawal || KATawal > KL || KL >= 1 ||
      runoff_frac < 0 || runoff_frac >= 1 || coef_Ic < 0 ||
      Lat < -90 || Lat > 90 || Alt < -400 || Alt >= 5000 ||
      tinggi_angin <= 0.2 || tinggi_angin >= 25)
    stop("Ada parameter di luar batas. Syarat: TLP <= KAT awal <= KL < 1; kg, runoff dalam [0,1); dst.")
  if (KA_umbi <= 0 || KA_umbi >= 95) stop("Kadar air umbi harus di antara 0 dan 95 persen.")
  if (sen_daun < 0 || sen_daun >= 1) stop("Laju gugur daun harus di antara 0 dan 1 (g/g/hari).")
  if (KL > 0.60) warning("KL > 0.60: verifikasi nilai kapasitas lapang tanah.")
  
  # --- data cuaca ---
  data0$tgl <- as.Date(data0$tgl)
  for (nama in c("tmax", "tmin", "suhu", "rh", "Rs", "angin")) {
    data0[[paste0(nama, "_diimputasi")]] <- is.na(data0[[nama]])
    rerata <- mean(data0[[nama]], na.rm = TRUE)
    if (!is.finite(rerata)) stop("Tidak ada nilai valid untuk ", nama)
    data0[[nama]][is.na(data0[[nama]])] <- rerata
  }
  data0$CH_diimputasi <- is.na(data0$ch)
  data0$ch[is.na(data0$ch)] <- 0
  data0 <- data0[data0$tgl >= tgl_tanam, , drop = FALSE]
  if (nrow(data0) < 2) stop("Data cuaca setelah tanggal tanam tidak mencukupi.")
  
  # --- Loop 1: perkembangan (GDD, 4 fase) ---
  batas <- c(0, cumsum(gdd_fase))
  GDD_hari  <- pmax(0, (data0$tmax + data0$tmin) / 2 - tb)
  GDD_kumul <- c(0, cumsum(GDD_hari[-1]))
  idx_panen <- which(GDD_kumul >= sum(gdd_fase))[1]
  if (is.na(idx_panen))
    stop("Umur panen belum tercapai: data cuaca terlalu pendek (butuh ", round(sum(gdd_fase)),
         " C.hari, tersedia ", round(max(GDD_kumul)), "). Pilih tanggal tanam lebih awal, ",
         "perkecil ambang GDD, atau tambah data.")
  data      <- data0[seq_len(idx_panen), , drop = FALSE]
  GDD_kumul <- GDD_kumul[seq_len(idx_panen)]
  GDD_hari  <- GDD_hari[seq_len(idx_panen)]
  if (any(diff(as.numeric(data$tgl)) != 1)) stop("Ada tanggal yang hilang pada musim simulasi.")
  if (any(data$ch < 0 | data$rh < 0 | data$rh > 100 | data$Rs < 0 | data$angin < 0))
    stop("Rentang cuaca tidak valid pada musim simulasi.")
  imput <- c(tmax = sum(data$tmax_diimputasi), tmin = sum(data$tmin_diimputasi),
             suhu = sum(data$suhu_diimputasi), rh = sum(data$rh_diimputasi),
             Rs = sum(data$Rs_diimputasi), angin = sum(data$angin_diimputasi),
             CH = sum(data$CH_diimputasi))
  
  n <- nrow(data); HST <- seq_len(n)
  fase_idx <- pmin(nb, findInterval(GDD_kumul, batas, rightmost.closed = TRUE))
  fase <- nama_fase[fase_idx]
  fase_termal <- pmin(nb, (fase_idx - 1) + (GDD_kumul - batas[fase_idx]) / gdd_fase[fase_idx])
  s  <- pmin(1, GDD_kumul / sum(gdd_fase)); s[n] <- 1
  ds <- c(0, diff(s))
  kc_hari <- kc_fase[fase_idx]            # Kc per fase GDD (init, dev, mid, late)
  
  # --- inisialisasi ---
  v <- function() numeric(n)
  Rs <- v(); ETo <- v(); kc <- v(); etc <- v(); em <- v(); tm <- v(); ea <- v(); ta <- v()
  Rs[1] <- data$Rs[1]; kc[1] <- kc_hari[1]
  ic <- v(); ch_ef <- v(); ro <- v(); infiltrasi <- v(); pc <- v(); wdf <- v(); S <- v()
  Qint <- v(); Bp <- v(); Ba <- v(); Rg <- v(); Rm <- v(); lai <- v()
  wakar <- v(); wbatang <- v(); wdaun <- v(); wumbi <- v(); wtot <- v()
  residu_air <- v(); residu_biomassa <- v(); gugur <- v()
  lai[1]     <- LAI_awal
  wdaun[1]   <- wdaun_awal
  wbatang[1] <- wbatang_awal; wakar[1] <- wakar_awal; wumbi[1] <- wumbi_awal
  wtot[1]    <- wdaun[1] + wbatang[1] + wakar[1] + wumbi[1]
  S[1]       <- KATawal * Zr
  wdf[1]     <- pmin(1, pmax(0, (KATawal - TLP) / (KL - TLP)))
  E1_kumul <- 0; hari_tahap2 <- 0L
  S_fc <- KL * Zr; S_wp <- TLP * Zr
  phi <- Lat * pi / 180
  Patm <- 101.3 * ((293 - .0065 * Alt) / 293)^5.26
  gamma <- .000665 * Patm
  
  # --- Loop 2: radiasi, ETo, neraca air, biomassa ---
  for (i in 2:n) {
    Tavg <- data$suhu[i]; RH <- data$rh[i]; CH <- data$ch[i]
    J  <- as.integer(format(data$tgl[i], "%j"))
    dr <- 1 + .033 * cos(2 * pi * J / 365)
    delta <- .409 * sin(2 * pi * J / 365 - 1.39)
    ws <- acos(pmax(-1, pmin(1, -tan(phi) * tan(delta))))
    Ra <- (24 * 60 / pi) * .082 * dr *
      (ws * sin(phi) * sin(delta) + cos(phi) * cos(delta) * sin(ws))
    Rs[i] <- data$Rs[i]
    Rso <- (.75 + 2e-5 * Alt) * Ra
    es <- .6108 * exp(17.27 * Tavg / (Tavg + 237.3)); eakt <- RH / 100 * es
    Delta <- 4098 * es / (Tavg + 237.3)^2
    Rns <- .77 * Rs[i]
    Rnl <- 4.903e-9 * (Tavg + 273.16)^4 * (.34 - .14 * sqrt(eakt)) *
      pmax(0, (1.35 * pmin(1, Rs[i] / Rso) - .35))
    Rn <- Rns - Rnl
    u2 <- data$angin[i] * 4.87 / log(67.8 * tinggi_angin - 5.42)
    ETo[i] <- max(0, (.408 * Delta * Rn + gamma * (900 / (Tavg + 273)) * u2 * (es - eakt)) /
                    (Delta + gamma * (1 + .34 * u2)))
    kc[i]  <- kc_hari[i]
    etc[i] <- kc[i] * ETo[i]
    if (!is.finite(etc[i])) stop("Nilai ETc tidak valid pada HST=", i, ". Periksa Kc dan data cuaca.")
    
    # intersepsi, limpasan, infiltrasi
    lailama   <- lai[i-1]
    ic[i]     <- min(CH, coef_Ic * min(lailama, LAI_maks_Ic))
    ch_ef[i]  <- CH - ic[i]
    ro[i]     <- runoff_frac * ch_ef[i]
    infiltrasi[i] <- ch_ef[i] - ro[i]
    
    # neraca air tanah (Ritchie dua tahap)
    setelah_hujan <- S[i-1] + infiltrasi[i]
    pc[i]     <- max(0, setelah_hujan - S_fc)
    tersedia  <- setelah_hujan - pc[i]
    em[i]     <- etc[i] * exp(-k * lailama)
    tm[i]     <- max(0, etc[i] - em[i])
    if (infiltrasi[i] >= reset_hujan) { E1_kumul <- 0; hari_tahap2 <- 0L }
    if (E1_kumul < U) {
      Ea_pot <- em[i]
    } else {
      hari_tahap2 <- hari_tahap2 + 1L
      Ea_pot <- min(em[i], alpha * (sqrt(hari_tahap2) - sqrt(hari_tahap2 - 1)))
    }
    air_bisa_diambil <- max(0, tersedia - S_wp)
    ea[i] <- min(Ea_pot, air_bisa_diambil)
    if (E1_kumul < U) E1_kumul <- E1_kumul + ea[i]
    faktor_air <- pmin(1, pmax(0, air_bisa_diambil / (S_fc - S_wp)))
    ta[i] <- min(tm[i] * faktor_air, max(0, air_bisa_diambil - ea[i]))
    wdf[i] <- if (tm[i] > 1e-12) ta[i] / tm[i] else 1
    S[i]   <- tersedia - ea[i] - ta[i]
    residu_air[i] <- S[i] - (S[i-1] + CH - ic[i] - ro[i] - pc[i] - ea[i] - ta[i])
    
    # biomassa potensial, aktual, respirasi, partisi
    Qint[i] <- Rs[i] * (1 - exp(-k * lailama))
    Bp[i]   <- rue * Qint[i]
    Ba[i]   <- Bp[i] * wdf[i]
    Rg[i]   <- kg * Ba[i]
    Bnet    <- Ba[i] - Rg[i]
    Q10f    <- 2^((Tavg - 20) / 10)
    Wlama   <- c(wdaun[i-1], wbatang[i-1], wakar[i-1], wumbi[i-1])
    alokasi <- Bnet * partisi[fase_idx[i], c("daun", "batang", "akar", "umbi")]
    resp    <- pmin(km * Q10f * Wlama, Wlama + alokasi)
    baru    <- Wlama + alokasi - resp
    gugur[i] <- sen_daun * baru[1]               # daun gugur (serasah), keluar dari biomassa hidup
    baru[1]  <- baru[1] - gugur[i]
    wdaun[i] <- baru[1]; wbatang[i] <- baru[2]; wakar[i] <- baru[3]; wumbi[i] <- baru[4]
    Rm[i]   <- sum(resp)
    wtot[i] <- sum(baru)
    lai[i]  <- sla * wdaun[i] / 10000
    residu_biomassa[i] <- (wtot[i] - wtot[i-1]) - (Bnet - Rm[i] - gugur[i])
  }
  
  hasil <- data.frame(
    Tanggal = data$tgl, HST = HST, Fase = fase, FaseNo = fase_idx, FaseTermal = fase_termal,
    GDD_hari = GDD_hari, GDD_kumul = GDD_kumul, s = s, ds = ds,
    Tmax = data$tmax, Tmin = data$tmin, Suhu = data$suhu, RH = data$rh, CH = data$ch, Radiasi = Rs,
    ETo = ETo, Kc = kc, ETc = etc, Em = em, Ea = ea, Tm = tm, Ta = ta, ETa = ea + ta,
    Intersepsi = ic, CH_ef = ch_ef, Runoff = ro, Infiltrasi = infiltrasi,
    Perkolasi = pc, SimpananAir_mm = S, KAT = S / Zr, WDF = wdf,
    Qint = Qint, Bp = Bp, Ba = Ba, Rg = Rg, Rm = Rm,
    Daun = wdaun, Batang = wbatang, Akar = wakar, Umbi = wumbi,
    Total = wtot, LAI = lai, Gugur = gugur, ResiduAir_mm = residu_air, ResiduBiomassa_gm2 = residu_biomassa)
  hasil$ProdDaun_tonBK_ha   <- 0.01 * wdaun
  hasil$ProdBatang_tonBK_ha <- 0.01 * wbatang
  hasil$ProdAkar_tonBK_ha   <- 0.01 * wakar
  hasil$ProdUmbi_tonBK_ha   <- 0.01 * wumbi
  hasil$ProdTotal_tonBK_ha  <- 0.01 * wtot
  hasil$ProdUmbiBasah_ton_ha <- hasil$ProdUmbi_tonBK_ha / (1 - KA_umbi / 100)   # bobot basah = BK / (1 - KA)
  hasil$IndeksPanen <- ifelse(wtot > 0, wumbi / wtot, NA_real_)
  if (any(!is.finite(hasil$LAI)) || any(hasil$LAI < 0) ||
      any(hasil$WDF < -1e-10 | hasil$WDF > 1 + 1e-10) ||
      max(abs(residu_air)) > 1e-6 || max(abs(residu_biomassa)) > 1e-6)
    stop("Pemeriksaan hasil gagal (neraca tidak tertutup); cek parameter.")
  hasil$WUE_gL <- c(NA_real_, ifelse((ea + ta)[-1] > 0.01, diff(wtot) / (ea + ta)[-1], NA_real_))
  attr(hasil, "imputasi") <- imput
  hasil
}

# ---------------------------------------------------------------------
# 3b. KALIBRASI DAN VALIDASI (fungsi pendukung)
# ---------------------------------------------------------------------
# Data observasi bawaan (produktivitas kuintal/ha, contoh dari gambar). Dipakai bila tidak ada unggahan/file.
obs_bawaan <- data.frame(Tahun = 2014:2018,
                         `Tapanuli Utara` = c(393.76, 291.06, 275.41, 257.54, 315.13),
                         Banyumas         = c(144.12, 162.87, 195.2, 172.76, 260.13), check.names = FALSE)
# File observasi bawaan (dibaca otomatis bila ada di folder aplikasi). Kolom: Tahun, Tapanuli Utara, Banyumas
file_obs <- c("Data_Produktivitas_Singkong.xlsx", "Data_Produktivitas_Singkong.csv",
              "Data_Produktivitas.xlsx", "Data_Produktivitas.csv")

baca_obs <- function(path, nama = path) {
  if (grepl("\\.xlsx?$", nama, ignore.case = TRUE)) {
    if (!requireNamespace("readxl", quietly = TRUE)) stop("Instal dulu: install.packages('readxl')")
    d <- as.data.frame(readxl::read_excel(path))
  } else {
    b1 <- readLines(path, n = 1, warn = FALSE)
    sep <- if (grepl(";", b1, fixed = TRUE)) ";" else ","
    d <- read.csv(path, sep = sep, check.names = FALSE, stringsAsFactors = FALSE, colClasses = "character")
  }
  nn <- gsub("[^a-z0-9]", "", tolower(names(d)))
  jt <- which(nn %in% c("tahun", "year", "thn", "th"))[1]
  if (is.na(jt)) stop("Kolom 'Tahun' tidak ditemukan. Ditemukan: ", paste(names(d), collapse = ", "))
  angka <- function(x) {                       # menerima angka Excel atau teks berkoma desimal ("393,76")
    if (is.numeric(x)) return(as.numeric(x))
    x <- gsub("\\s", "", as.character(x))
    x <- ifelse(grepl(",", x), gsub(",", ".", gsub("\\.", "", x)), x)
    suppressWarnings(as.numeric(x))
  }
  out <- data.frame(Tahun = as.integer(round(angka(d[[jt]]))))
  nw <- gsub("[^a-z0-9]", "", tolower(names(param_wilayah)))
  for (i in seq_along(nw)) {
    j <- which(nn == nw[i])[1]
    if (!is.na(j)) out[[names(param_wilayah)[i]]] <- angka(d[[j]])
  }
  if (ncol(out) < 2) stop("Tidak ada kolom wilayah (", paste(names(param_wilayah), collapse = ", "), ") pada data observasi.")
  out <- out[is.finite(out$Tahun), , drop = FALSE]
  if (anyDuplicated(out$Tahun)) stop("Ada tahun ganda pada data observasi.")
  out
}

# Parameter yang dapat dikalibrasi / disetel. tipe "faktor" = pengali terhadap nilai dasar (1 = tidak berubah).
kal_def <- data.frame(
  kode  = c("rue", "k", "sla", "kg", "km", "sen_daun", "KA_umbi", "pt_umbi", "kc_fase", "gdd_fase", "tb",
            "KL", "TLP", "KATawal", "Zr", "runoff_frac", "coef_Ic", "U", "alpha",
            "wumbi_awal", "wdaun_awal", "wbatang_awal"),
  label = c("RUE (g BK/MJ)", "Koefisien pemadaman k", "SLA (cm2/g)", "Respirasi pertumbuhan kg",
            "Respirasi pemeliharaan km", "Laju gugur daun (g/g/hari)", "Kadar air umbi (%)",
            "Partisi ke umbi fase 2-4 (faktor)", "Kc semua fase (faktor)", "Ambang GDD semua fase (faktor)",
            "Suhu dasar Tb (C)", "Kapasitas lapang KL", "Titik layu permanen TLP", "KAT awal",
            "Kedalaman akar Zr (mm)", "Fraksi limpasan", "Koefisien intersepsi", "Ambang evaporasi tahap 1 U (mm)",
            "Koef. evaporasi tahap 2 alpha", "Umbi awal (g BK/m2)", "Daun awal (g BK/m2)", "Batang awal (g BK/m2)"),
  tipe  = c(rep("skalar", 7), rep("faktor", 3), rep("skalar", 12)),
  lo    = c(0.5, 0.4, 100, 0.05, 0.0001, 0, 55, 0.5, 0.6, 0.8, 8,
            0.25, 0.02, 0.05, 300, 0, 0, 3, 2, 0, 5, 0),
  hi    = c(3.0, 1.0, 400, 0.35, 0.003, 0.05, 80, 1.5, 1.4, 1.2, 14,
            0.55, 0.20, 0.55, 1000, 0.7, 1, 15, 6, 1500, 300, 1000),
  step  = c(0.05, 0.01, 5, 0.01, 0.0001, 0.001, 1, 0.05, 0.05, 0.05, 0.5,
            0.01, 0.005, 0.01, 50, 0.05, 0.05, 0.5, 0.25, 10, 5, 10),
  stringsAsFactors = FALSE)
kal_choices <- setNames(kal_def$kode, kal_def$label)
kal_default <- c("rue", "sen_daun")

nilai_awal <- function(p, kode) vapply(kode, function(k) {
  if (kal_def$tipe[kal_def$kode == k] == "faktor") 1 else as.numeric(p[[k]]) }, 0)

# Terapkan nilai parameter (skalar = nilai mutlak; faktor = pengali) ke daftar parameter dasar p0
terapkan_par <- function(p0, kode, nilai) {
  p <- p0
  for (j in seq_along(kode)) {
    k <- kode[j]; v <- unname(nilai[j])
    if (is.na(v)) next
    if (k %in% c("kc_fase", "gdd_fase")) {
      p[[k]] <- p0[[k]] * v
    } else if (k == "pt_umbi") {
      pt <- p0$partisi
      for (r in 2:4) {
        u0 <- pt[r, "umbi"]; u <- min(0.95, u0 * v)
        if (u0 < 1) pt[r, c("daun", "batang", "akar")] <- pt[r, c("daun", "batang", "akar")] * (1 - u) / (1 - u0)
        pt[r, "umbi"] <- u
      }
      p$partisi <- pt
    } else p[[k]] <- v
  }
  if (!("KATawal" %in% kode)) p$KATawal <- min(max(p$KATawal, p$TLP), p$KL)   # jaga TLP <= KAT awal <= KL
  p
}

tgl_tanam_tahun <- function(tahun, md) {
  m <- as.integer(format(md, "%m")); d <- as.integer(format(md, "%d"))
  x <- suppressWarnings(as.Date(sprintf("%04d-%02d-%02d", tahun, m, d)))
  if (is.na(x)) x <- as.Date(sprintf("%04d-%02d-28", tahun, m))
  x
}

# Simulasi satu musim tanam untuk satu tahun data (tanggal tanam = hari-bulan md pada tahun + offset)
sim_tahun <- function(p, cuaca, tahun, md, offset = 0) {
  tgl <- tgl_tanam_tahun(tahun + offset, md)
  gagal <- function(msg) list(ok = FALSE, msg = msg, tanam = tgl)
  if (tgl < min(cuaca$tgl) || tgl > max(cuaca$tgl))
    return(gagal(paste0("Tanggal tanam ", format(tgl), " di luar rentang data cuaca (", format(min(cuaca$tgl)), " s/d ", format(max(cuaca$tgl)), ").")))
  if (!(tgl %in% cuaca$tgl)) return(gagal(paste0("Tanggal tanam ", format(tgl), " tidak ada pada data cuaca.")))
  p$tgl_tanam <- tgl
  r <- tryCatch(suppressWarnings(simulasi_singkong(p, cuaca)), error = function(e) conditionMessage(e))
  if (is.character(r)) return(gagal(r))
  a <- r[nrow(r), ]
  list(ok = TRUE, tanam = tgl, panen = a$Tanggal, hst = a$HST, basah = a$ProdUmbiBasah_ton_ha,
       kering = a$ProdUmbi_tonBK_ha, lai = max(r$LAI))
}

# Tabel simulasi vs observasi untuk sejumlah tahun
evaluasi_tahun <- function(p, cuaca, o, tahun, md, offset) {
  tahun <- sort(unique(tahun[tahun %in% o$Tahun]))
  if (!length(tahun)) return(NULL)
  do.call(rbind, lapply(tahun, function(y) {
    r <- sim_tahun(p, cuaca, y, md, offset)
    data.frame(Tahun = y, Tanam = format(r$tanam), Panen = if (r$ok) format(r$panen) else NA_character_,
               HST = if (r$ok) r$hst else NA_real_, Obs = o$Obs[match(y, o$Tahun)],
               Sim = if (r$ok) r$basah else NA_real_, Catatan = if (r$ok) "" else r$msg, stringsAsFactors = FALSE)
  }))
}

# Metrik akurasi (obs dan sim dalam ton basah/ha)
metrik <- function(obs, sim) {
  ok <- is.finite(obs) & is.finite(sim); obs <- obs[ok]; sim <- sim[ok]; n <- length(obs)
  if (n == 0) return(data.frame(n = 0, RMSE = NA_real_, RRMSE = NA_real_, MAE = NA_real_, MAPE = NA_real_,
                                Bias = NA_real_, R2 = NA_real_, NSE = NA_real_, d = NA_real_))
  e <- sim - obs; sst <- sum((obs - mean(obs))^2); rmse <- sqrt(mean(e^2))
  data.frame(n = n, RMSE = rmse, RRMSE = 100 * rmse / mean(obs), MAE = mean(abs(e)), MAPE = 100 * mean(abs(e) / obs),
             Bias = mean(e),
             R2  = if (n >= 3 && sd(obs) > 0 && sd(sim) > 0) cor(obs, sim)^2 else NA_real_,
             NSE = if (n >= 3 && sst > 0) 1 - sum(e^2) / sst else NA_real_,
             d   = if (n >= 3) { den <- sum((abs(sim - mean(obs)) + abs(obs - mean(obs)))^2)
             if (den > 0) 1 - sum(e^2) / den else NA_real_ } else NA_real_)
}
# Penilaian kasar: MAPE (Lewis, 1982) dan RRMSE (Jamieson dkk., 1991)
kategori_akurasi <- function(mape, rrmse) {
  if (!is.finite(mape) || !is.finite(rrmse)) return("-")
  if (mape < 20 && rrmse < 20) "Baik (memenuhi)" else if (mape < 50 && rrmse < 30) "Cukup" else "Belum memadai"
}

# Kalibrasi: pencarian acak terstruktur (Latin hypercube) lalu penyempurnaan Nelder-Mead/optimize
kalibrasi_model <- function(p0, cuaca, o, kode, lo, hi, md, offset, tujuan = "RMSE", n_eval = 300, tick = function() NULL) {
  m <- length(kode); thn <- o$Tahun; obs <- o$Obs
  n_calls <- 0L; best <- Inf; riwayat <- numeric(0)
  nilai_u <- function(u) lo + u * (hi - lo)
  f_raw <- function(u) {
    n_calls <<- n_calls + 1L; tick()
    p <- terapkan_par(p0, kode, nilai_u(u))
    sim <- vapply(thn, function(y) { r <- sim_tahun(p, cuaca, y, md, offset); if (r$ok) r$basah else NA_real_ }, 0)
    v <- if (anyNA(sim)) 1e6 else if (tujuan == "MAPE") 100 * mean(abs(sim - obs) / obs) else sqrt(mean((sim - obs)^2))
    best <<- min(best, v); riwayat <<- c(riwayat, best); v
  }
  f <- function(u) { uc <- pmin(1, pmax(0, u)); f_raw(uc) + 10 * sum((u - uc)^2) }
  u0 <- pmin(1, pmax(0, (nilai_awal(p0, kode) - lo) / (hi - lo)))
  n1 <- max(10, round(0.45 * n_eval))
  U <- matrix(vapply(seq_len(m), function(j) (sample.int(n1) - runif(n1)) / n1, numeric(n1)), nrow = n1, ncol = m)
  U <- rbind(u0, U)
  fv <- apply(U, 1, f)
  ib <- which.min(fv); u_b <- U[ib, ]; f_b <- fv[ib]
  if (f_b >= 1e6) stop("Tidak ada kombinasi parameter yang menghasilkan simulasi valid pada tahun kalibrasi. ",
                       "Periksa data cuaca (harus mencakup tanggal tanam sampai panen tiap tahun) dan pengaturan tanggal tanam.")
  n2 <- max(10, n_eval - nrow(U))
  if (m == 1) {
    o1 <- optimize(function(x) f(x), c(max(0, u_b - 0.15), min(1, u_b + 0.15)), tol = 1e-4)
    if (o1$objective < f_b) { u_b <- o1$minimum; f_b <- o1$objective }
  } else {
    o2 <- optim(u_b, f, method = "Nelder-Mead", control = list(maxit = n2, reltol = 1e-9))
    u_c <- pmin(1, pmax(0, o2$par)); f_c <- f_raw(u_c)
    if (f_c < f_b) { u_b <- u_c; f_b <- f_c }
  }
  list(nilai = nilai_u(u_b), objektif = f_b, objektif_awal = fv[1], riwayat = riwayat, n_eval = n_calls)
}

# Teks nilai efektif parameter hasil kalibrasi (untuk tabel)
teks_efektif <- function(p, k) {
  switch(k,
         kc_fase = paste(sprintf("%.2f", p$kc_fase), collapse = " / "),
         gdd_fase = paste(sprintf("%.0f", p$gdd_fase), collapse = " / "),
         pt_umbi = paste(sprintf("%.2f", p$partisi[2:4, "umbi"]), collapse = " / "),
         format(signif(p[[k]], 4)))
}

# ---------------------------------------------------------------------
# 4. UI
# ---------------------------------------------------------------------

lab_fase <- function(f, nb = 4) ifelse(f > nb, "Siap panen (GDD total tercapai)", nama_fase[pmin(f, nb)])

# Prediksi fase: GDD aktual sampai tgl_acuan, sesudahnya GDD dari data prakiraan (data setelah
# tgl_acuan); jika data habis dipakai rerata GDD n_rata hari terakhir.
prediksi_fase <- function(data, tgl_tanam, tgl_acuan, tb, gdd_fase, n_rata = 14, horizon = c(7, 14, 30)) {
  nb <- length(gdd_fase); batas <- c(0, cumsum(gdd_fase))
  g <- pmax(0, (data$tmax + data$tmin) / 2 - tb)
  g_data <- setNames(g, as.character(data$tgl))
  n_obs <- as.integer(tgl_acuan - tgl_tanam) + 1
  n_all <- n_obs + 700
  tgl <- tgl_tanam + 0:(n_all - 1)
  gg <- unname(g_data[as.character(tgl)])
  rata <- mean(gg[max(1, n_obs - n_rata + 1):n_obs], na.rm = TRUE)
  if (!is.finite(rata) || rata <= 0) rata <- mean(g, na.rm = TRUE)
  if (!is.finite(rata) || rata <= 0) stop("GDD harian nol: periksa Tb dan data suhu.")
  sumber <- ifelse(seq_len(n_all) <= n_obs, "aktual", ifelse(is.na(gg), "rata-rata", "data prakiraan"))
  gg[is.na(gg)] <- rata; gg[1] <- 0
  kum <- cumsum(gg)
  fase <- findInterval(kum, batas)             # 1..nb ; nb+1 = GDD total tercapai
  ia <- n_obs; fase_ac <- fase[ia]; cum_ac <- kum[ia]
  idx_mulai <- vapply(1:(nb + 1), function(f) if (f == 1) 1L else which(kum >= batas[f])[1], 1L)
  tgl_mulai <- tgl[idx_mulai]
  fmt <- function(x) ifelse(is.na(x), "-", paste0(format(x), ifelse(!is.na(x) & x > tgl_acuan, " (est.)", "")))
  tab_fase <- data.frame(
    Fase = nama_fase, `Ambang GDD` = gdd_fase, `GDD kumulatif akhir` = batas[-1],
    Mulai = fmt(tgl_mulai[1:nb]), `Tanggal ambang tercapai` = fmt(tgl_mulai[2:(nb + 1)]),
    Status = ifelse(1:nb < fase_ac, "Selesai", ifelse(1:nb == fase_ac, "Berjalan", "Akan datang")),
    `Sisa GDD` = pmax(0, batas[-1] - cum_ac), check.names = FALSE)
  tab_h <- do.call(rbind, lapply(horizon, function(h) { j <- ia + h
  data.frame(Horizon = paste0("+", h, " hari"), Tanggal = format(tgl[j]), `GDD kumulatif` = kum[j],
             Fase = lab_fase(fase[j], nb), `Sumber suhu` = sumber[j], check.names = FALSE) }))
  sisa <- if (fase_ac <= nb) batas[fase_ac + 1] - cum_ac else 0
  tgl_next <- if (fase_ac <= nb) tgl_mulai[fase_ac + 1] else as.Date(NA)
  list(tgl = tgl, kum = kum, sumber = sumber, batas = batas, n_obs = ia, nb = nb,
       fase_ac = fase_ac, cum_ac = cum_ac, sisa = sisa, tgl_next = tgl_next,
       hari_lagi = if (fase_ac <= nb) as.integer(tgl_next - tgl_acuan) else NA_integer_,
       est_sederhana = if (fase_ac <= nb) sisa / rata else NA_real_, rata = rata, n_rata = n_rata,
       n_dari_data = sum(sumber[ia + seq_len(max(horizon))] == "data prakiraan"), horizon_maks = max(horizon),
       tab_fase = tab_fase, tab_h = tab_h)
}

# Parameter yang dapat diuji pada analisis sensitivitas (satu parameter diubah per run)
sens_choices <- c("Kadar air umbi (%)" = "KA_umbi", "Koefisien pemadaman k" = "k", "SLA" = "sla", "RUE" = "rue",
                  "Respirasi pertumbuhan kg" = "kg", "Respirasi pemeliharaan km" = "km", "Suhu dasar Tb" = "tb",
                  "Kapasitas lapang KL" = "KL", "Titik layu permanen TLP" = "TLP", "KAT awal" = "KATawal",
                  "Kedalaman akar Zr" = "Zr", "Fraksi limpasan" = "runoff_frac", "Koefisien intersepsi" = "coef_Ic",
                  "Kc (semua fase)" = "kc_fase", "Ambang GDD (semua fase)" = "gdd_fase",
                  "Ambang evaporasi tahap 1 (U)" = "U", "Koefisien evaporasi tahap 2 (alpha)" = "alpha",
                  "Umbi awal" = "wumbi_awal", "LAI awal" = "LAI_awal", "Laju gugur daun" = "sen_daun")
sens_default <- c("KA_umbi", "k", "sla", "rue", "kg", "km", "KL", "TLP", "kc_fase", "gdd_fase")
sens_out_choices <- c("Umbi basah (ton/ha)" = "basah", "Umbi kering (ton BK/ha)" = "kering",
                      "Biomassa total (ton BK/ha)" = "total", "Indeks panen" = "ip", "Umur panen (HST)" = "hst", "LAI maksimum" = "lai")

di <- default_input()
num <- function(id, label, step = NA, min = NA, max = NA)
  numericInput(id, label, value = di[[id]], step = step, min = min, max = max)
bagian <- function(judul, ..., buka = FALSE)
  tags$details(class = "bagian", open = if (buka) NA else NULL,
               tags$summary(judul), div(class = "isi", ...))
warna_organ <- c(Akar = "#8B4513", Batang = "#4682B4", Daun = "#228B22", Umbi = "#E08A00")

grid_partisi <- tags$table(class = "tbl-partisi",
                           tags$tr(tags$th("Fase"), lapply(c("Daun", "Batang", "Akar", "Umbi"), tags$th), tags$th("Jumlah")),
                           lapply(1:4, function(r) tags$tr(
                             tags$td(nama_fase[r]),
                             lapply(nm_organ, function(o) tags$td(numericInput(paste("pt", r, o, sep = "_"), NULL,
                                                                               value = di[[paste("pt", r, o, sep = "_")]],
                                                                               min = 0, max = 1, step = 0.05, width = "72px"))),
                             tags$td(uiOutput(paste0("jml_pt_", r), inline = TRUE)))))

# Panel input parameter validasi (semua parameter yang dapat disetel; nilai diisi ulang setelah kalibrasi)
vp_ui <- lapply(seq_len(nrow(kal_def)), function(i) {
  d <- kal_def[i, ]
  numericInput(paste0("vp_", d$kode), d$label, value = unname(nilai_awal(param_wilayah[[wilayah_awal]], d$kode)),
               step = d$step, width = "100%")
})

css <- "
body{background:#f5f6f8}
h2.judul{margin:8px 0 0 0;font-weight:700;color:#1d4d2b}
.sub{color:#555;margin-bottom:10px}
details.bagian{background:#fff;border:1px solid #dde1e6;border-radius:8px;margin-bottom:8px}
details.bagian>summary{cursor:pointer;padding:8px 12px;font-weight:600;color:#1d4d2b}
details.bagian .isi{padding:2px 12px 8px 12px}
details.bagian .form-group{margin-bottom:6px}
details.bagian label{font-weight:500;font-size:12.5px;margin-bottom:1px}
.kartu{display:inline-block;background:#fff;border:1px solid #dde1e6;border-left:5px solid #2e7d32;
  border-radius:8px;padding:8px 14px;margin:0 8px 8px 0;min-width:150px;vertical-align:top}
.kartu .nilai{font-size:22px;font-weight:700;color:#1d4d2b}
.kartu .ket{font-size:12px;color:#666}
.kartu.oranye{border-left-color:#e08a00}.kartu.biru{border-left-color:#4682b4}
.tbl-partisi td,.tbl-partisi th{padding:1px 4px;font-size:12px;text-align:center}
.tbl-partisi .form-group{margin:0}.tbl-partisi input{padding:2px 4px;height:26px;font-size:12px}
.galat{background:#fdecea;border:1px solid #f5c2c0;color:#8a1f17;padding:10px 14px;border-radius:8px}
.tombol-utama{width:100%;font-weight:700;margin-bottom:6px}
"

ui <- fluidPage(
  tags$head(tags$style(HTML(css))),
  h2(class = "judul", "Model Pertumbuhan Singkong"),
  div(class = "sub", "Perkembangan (GDD, 4 fase) \u2022 Pertumbuhan (4 organ) \u2022 Neraca air tanah \u2014 ubah parameter lalu klik Jalankan"),
  sidebarLayout(
    sidebarPanel(width = 4,
                 selectInput("wilayah", "Wilayah (parameter ikut wilayah terpilih)", choices = names(param_wilayah),
                             selected = wilayah_awal),
                 actionButton("run", "\u25B6 Jalankan simulasi", class = "btn-success tombol-utama"),
                 fluidRow(
                   column(6, actionButton("reset", "Reset default", class = "btn-default", width = "100%")),
                   column(6, actionButton("norm", "Normalkan partisi", class = "btn-default", width = "100%"))),
                 tags$div(style = "height:8px"),
                 bagian("1. Data cuaca dan waktu tanam",
                        fileInput("file_cuaca", "Unggah data iklim untuk wilayah terpilih (CSV ; atau , / xlsx). Kolom: tanggal, Tmax, Tmin, RH, CH, Rs, angin",
                                  accept = c(".csv", ".xlsx", ".xls")),
                        verbatimTextOutput("info_data", placeholder = TRUE),
                        dateInput("tgl_tanam", "Tanggal tanam (awal simulasi)", value = di$tgl_tanam, language = "id"),
                        buka = TRUE),
                 bagian("2. Lokasi",
                        num("Lat", "Lintang (\u00B0, + = LU)", 0.1), num("Alt", "Elevasi (m)", 10),
                        num("tinggi_angin", "Tinggi ukur angin (m)", 0.5)),
                 bagian("3. Perkembangan: GDD 4 fase (Gambar 1)",
                        tags$small("GDD harian = maks(0, (Tmax+Tmin)/2 - Tb). Fase berpindah saat GDD kumulatif mencapai ambang. Umur tanaman dan tanggal panen sepenuhnya mengikuti data iklim."),
                        num("tb", "Suhu dasar Tb (\u00B0C)", 0.5),
                        tags$table(class = "tbl-partisi",
                                   tags$tr(tags$th("Fase"), tags$th("Ambang GDD fase (\u00B0C.hari)")),
                                   lapply(1:4, function(i) tags$tr(tags$td(nama_fase[i]),
                                                                   tags$td(numericInput(paste0("gdd_", i), NULL, value = di[[paste0("gdd_", i)]], min = 1, step = 10, width = "90px"))))),
                        uiOutput("gdd_total_info")),
                 bagian("4. Pertumbuhan (Gambar 2)",
                        num("k", "Koefisien pemadaman k", 0.01), num("sla", "SLA (cm\u00B2/g)", 5),
                        num("rue", "RUE (g BK/MJ radiasi global)", 0.05),
                        num("kg", "Respirasi pertumbuhan kg (fraksi)", 0.01),
                        num("km", "Respirasi pemeliharaan km (g/g/hari pada 20 \u00B0C)", 0.0001, 0),
                        num("sen_daun", "Laju gugur daun (g/g/hari; 0 = tanpa gugur daun)", 0.001, 0, 0.5),
                        num("KA_umbi", "Kadar air umbi (%, bobot segar)", 1, 1, 94),
                        tags$small("Dipakai mengonversi umbi kering (BK) ke umbi basah: basah = BK / (1 - KA). Tidak memengaruhi biomassa, hanya produktivitas basah."),
                        tags$label("Kondisi awal"),
                        num("LAI_awal", "LAI awal", 0.01), num("wdaun_awal", "Daun awal (g BK/m\u00B2)", 1),
                        num("wbatang_awal", "Batang awal (g BK/m\u00B2)", 1), num("wakar_awal", "Akar awal (g BK/m\u00B2)", 0.5),
                        num("wumbi_awal", "Umbi awal (g BK/m\u00B2)", 1)),
                 bagian("5. Partisi BK baru per fase",
                        tags$small("Urutan: daun, batang, akar, umbi. Jumlah tiap baris harus = 1."),
                        grid_partisi),
                 bagian("6. Neraca air (Gambar 3)",
                        num("KATawal", "KAT awal (m\u00B3/m\u00B3)", 0.005), num("KL", "Kapasitas lapang KL (m\u00B3/m\u00B3)", 0.005),
                        num("TLP", "Titik layu permanen TLP (m\u00B3/m\u00B3)", 0.005), num("Zr", "Kedalaman akar Zr (mm)", 50),
                        num("runoff_frac", "Fraksi limpasan", 0.01), num("coef_Ic", "Koefisien intersepsi (mm/LAI)", 0.01),
                        num("LAI_maks_Ic", "LAI maks. untuk intersepsi", 0.5),
                        tags$label("Kc FAO-56"),
                        fluidRow(lapply(1:4, function(i) column(3, num(paste0("kc_", i), c("Kc init", "Kc dev", "Kc mid", "Kc late")[i], 0.05)))),
                        tags$small("Setiap fase memakai Kc-nya sendiri (init, dev, mid, late). Karena fase ditentukan GDD, Kc otomatis berganti pada tanggal yang menyesuaikan suhu."),
                        tags$label("Evaporasi tanah (Ritchie)"),
                        num("U", "Ambang tahap 1 U (mm)", 0.5), num("alpha", "Koef. tahap 2 (mm/\u221Ahari)", 0.1),
                        num("reset_hujan", "Infiltrasi yang mereset (mm)", 0.5))
    ),
    mainPanel(width = 8,
              tabsetPanel(id = "tab",
                          tabPanel("Ringkasan", br(), uiOutput("kartu"), br(),
                                   h4("Ringkasan per fase GDD"), tableOutput("tbl_fase"),
                                   uiOutput("info_kontrol")),
                          tabPanel("Perkembangan", br(),
                                   fluidRow(column(6, plotOutput("p_tu", height = 300)), column(6, plotOutput("p_kc", height = 300))),
                                   fluidRow(column(6, plotOutput("p_suhu", height = 300)), column(6, plotOutput("p_fsuhu", height = 300)))),
                          tabPanel("Prediksi fase", br(),
                                   fluidRow(column(4, dateInput("tgl_acuan", "Tanggal acuan (hari ini)", value = di$tgl_tanam + 60, language = "id")),
                                            column(4, numericInput("n_rata", "Bila data prakiraan habis: rata-rata GDD n hari terakhir", 14, min = 3, step = 1))),
                                   uiOutput("kartu_pred"), plotOutput("p_pred", height = 340),
                                   h4("Status tiap fase"), tableOutput("tbl_pred_fase"),
                                   h4("Prediksi fase 7, 14, 30 hari ke depan"), tableOutput("tbl_pred_h"), uiOutput("info_pred")),
                          tabPanel("Pertumbuhan", br(),
                                   fluidRow(column(6, plotOutput("p_organ", height = 320)), column(6, plotOutput("p_lai", height = 320))),
                                   fluidRow(column(6, plotOutput("p_pn", height = 320)), column(6, plotOutput("p_partisi", height = 320)))),
                          tabPanel("Neraca air", br(),
                                   fluidRow(column(6, plotOutput("p_kat", height = 320)), column(6, plotOutput("p_et", height = 320))),
                                   fluidRow(column(6, plotOutput("p_wdf", height = 320)), column(6, plotOutput("p_air_total", height = 320)))),
                          tabPanel("Produktivitas", br(),
                                   fluidRow(column(6, plotOutput("p_umbi", height = 320)), column(6, plotOutput("p_bio", height = 320))),
                                   fluidRow(column(6, plotOutput("p_ip", height = 320)), column(6, plotOutput("p_wue", height = 320)))),
                          tabPanel("Bandingkan skenario", br(),
                                   fluidRow(column(6, textInput("nama_sk", "Nama skenario", value = "Skenario 1")),
                                            column(3, br(), actionButton("simpan_sk", "Simpan hasil saat ini", class = "btn-primary")),
                                            column(3, br(), actionButton("hapus_sk", "Hapus semua"))),
                                   plotOutput("p_sk", height = 340), tableOutput("tbl_sk")),
                          tabPanel("Tabel harian", br(),
                                   fluidRow(column(4, numericInput("langkah", "Tampilkan setiap N hari", 10, min = 1, step = 1)),
                                            column(4, br(), downloadButton("unduh_csv", "Unduh hasil harian (CSV)")),
                                            column(4, br(), downloadButton("unduh_par", "Unduh parameter (CSV)"))),
                                   div(style = "overflow-x:auto", tableOutput("tbl_harian"))),
                          tabPanel("Analisis sensitivitas", br(),
                                   tags$p("Menguji seberapa stabil hasil model terhadap perubahan parameter. Metode: satu parameter diubah per run (one-at-a-time) secara relatif terhadap nilai saat ini, parameter lain tetap. Tujuannya menguji kestabilan model, bukan mencari angka yang paling cocok dengan data BPS."),
                                   textInput("obs_bps", "Produktivitas observasi BPS (ton basah/ha); satu atau beberapa nilai, pisahkan koma (opsional, untuk RMSE, MAE, MAPE)", value = "", width = "100%"),
                                   tabsetPanel(
                                     tabPanel("Multi-parameter", br(),
                                              fluidRow(
                                                column(6, selectizeInput("sens_par", "Parameter yang diuji", choices = sens_choices,
                                                                         selected = sens_default, multiple = TRUE, width = "100%")),
                                                column(3, textInput("sens_var", "Perubahan relatif (%)", value = "-20, -10, 10, 20")),
                                                column(3, selectInput("sens_out", "Keluaran yang dianalisis", choices = sens_out_choices, selected = "basah"))),
                                              actionButton("run_sens", "\u25B6 Jalankan analisis sensitivitas", class = "btn-primary"),
                                              downloadButton("unduh_sens", "Unduh semua run (CSV)"), br(), br(),
                                              uiOutput("info_sens_m"),
                                              fluidRow(column(6, plotOutput("p_tornado", height = 400)), column(6, plotOutput("p_spider", height = 400))),
                                              h4("Peringkat sensitivitas parameter"), tableOutput("tbl_sens_m"), uiOutput("cat_sens_m"),
                                              tags$details(tags$summary("Semua run"), div(style = "overflow-x:auto", tableOutput("tbl_sens_run")))),
                                     tabPanel("Kadar air umbi (contoh)", br(),
                                              fluidRow(column(5, textInput("ka_skenario", "Skenario kadar air umbi (%), pisahkan koma", value = "60, 65, 70, 75"))),
                                              uiOutput("info_sens"), plotOutput("p_sens", height = 340),
                                              h4("Hasil per skenario kadar air"), tableOutput("tbl_sens"), uiOutput("cat_sens")))),
                          tabPanel("Kalibrasi dan Validasi", br(),
                                   tags$p(style = "color:#555;font-size:12.5px",
                                          "Bandingkan umbi basah hasil simulasi dengan produktivitas observasi per tahun (data Excel dalam kuintal/ha, otomatis dikonversi ke ton/ha). ",
                                          "Alur: (1) pilih tahun kalibrasi dan validasi, (2) kalibrasi parameter pada tahun kalibrasi, (3) uji pada tahun validasi, mulai dari parameter hasil kalibrasi lalu boleh disetel manual."),
                                   tabsetPanel(id = "kv_tab",
                                               tabPanel("1. Data dan tahun", br(),
                                                        fluidRow(
                                                          column(5,
                                                                 fileInput("file_obs", "Unggah data produktivitas observasi (xlsx/csv). Kolom: Tahun, Tapanuli Utara, Banyumas",
                                                                           accept = c(".csv", ".xlsx", ".xls")),
                                                                 radioButtons("obs_unit", "Satuan data observasi",
                                                                              choices = c("kuintal/ha (dibagi 10 menjadi ton/ha)" = "kuintal", "ton/ha" = "ton"), selected = "kuintal"),
                                                                 uiOutput("info_obs")),
                                                          column(7, h4("Data observasi wilayah terpilih"), tableOutput("tbl_obs"))),
                                                        hr(),
                                                        fluidRow(
                                                          column(4, selectizeInput("kal_thn", "Tahun KALIBRASI", choices = obs_bawaan$Tahun, selected = 2014:2016, multiple = TRUE)),
                                                          column(4, selectizeInput("val_thn", "Tahun VALIDASI", choices = obs_bawaan$Tahun, selected = 2017:2018, multiple = TRUE)),
                                                          column(4, selectInput("kal_offset", "Tahun tanam terhadap tahun data",
                                                                                choices = c("Sama dengan tahun data" = "0", "Satu tahun sebelumnya (panen jatuh di tahun data)" = "-1")))),
                                                        fluidRow(
                                                          column(4, dateInput("kal_md", "Tanggal tanam tiap tahun (hanya hari dan bulan dipakai)", value = di$tgl_tanam, language = "id")),
                                                          column(8, uiOutput("info_tahun")))),
                                               tabPanel("2. Kalibrasi", br(),
                                                        fluidRow(
                                                          column(6, selectizeInput("kal_par", "Parameter yang dikalibrasi", choices = kal_choices, selected = kal_default,
                                                                                   multiple = TRUE, width = "100%")),
                                                          column(3, selectInput("kal_tujuan", "Fungsi tujuan", c("RMSE (ton/ha)" = "RMSE", "MAPE (%)" = "MAPE"))),
                                                          column(3, numericInput("kal_neval", "Jumlah evaluasi model", 300, min = 50, max = 3000, step = 50))),
                                                        uiOutput("kal_batas"),
                                                        tags$small("Gunakan jumlah parameter lebih sedikit daripada jumlah tahun kalibrasi, dan rentang yang masuk akal secara fisik; bila tidak, model mudah 'menghafal' data (overfitting) dan hasil validasi tidak berarti. Faktor = pengali terhadap nilai sidebar (1 = tidak berubah)."),
                                                        br(), br(),
                                                        actionButton("run_kal", "\u25B6 Jalankan kalibrasi", class = "btn-primary"),
                                                        actionButton("terapkan_kal", "Terapkan hasil kalibrasi ke sidebar", class = "btn-default"),
                                                        br(), br(), uiOutput("info_kal"),
                                                        fluidRow(column(6, plotOutput("p_kal_tahun", height = 330)), column(6, plotOutput("p_kal_konv", height = 330))),
                                                        h4("Parameter hasil kalibrasi"), tableOutput("tbl_kal_par"),
                                                        h4("Simulasi vs observasi (parameter hasil kalibrasi)"), div(style = "overflow-x:auto", tableOutput("tbl_kal_ev"))),
                                               tabPanel("3. Validasi", br(),
                                                        uiOutput("info_val"),
                                                        fluidRow(
                                                          column(4, actionButton("run_val", "\u25B6 Jalankan validasi dengan parameter di bawah", class = "btn-success")),
                                                          column(3, actionButton("reset_val", "Kembalikan ke hasil kalibrasi")),
                                                          column(5, actionButton("pakai_sidebar", "Pakai parameter sidebar sebagai dasar (tanpa kalibrasi)"))),
                                                        tags$div(style = "height:8px"),
                                                        tags$details(class = "bagian", open = NA,
                                                                     tags$summary("Parameter validasi (awal = hasil kalibrasi; ubah lalu klik Jalankan validasi)"),
                                                                     div(class = "isi", tags$small("Parameter bertanda 'faktor' adalah pengali terhadap hasil kalibrasi (1 = tidak diubah). ",
                                                                                                   "Menyetel parameter agar cocok dengan data validasi membuat validasi tidak lagi independen; ",
                                                                                                   "karena itu hasil parameter kalibrasi asli tetap ditampilkan sebagai pembanding."),
                                                                         div(style = "column-count:2;column-gap:18px", vp_ui))),
                                                        h4("Akurasi model"), div(style = "overflow-x:auto", tableOutput("tbl_val_metrik")), uiOutput("cat_val"),
                                                        fluidRow(column(6, plotOutput("p_val_tahun", height = 330)), column(6, plotOutput("p_val_scatter", height = 330))),
                                                        h4("Rincian per tahun"), div(style = "overflow-x:auto", tableOutput("tbl_val_ev")))
                                   )),
                          tabPanel("Catatan parameter", br(), tableOutput("tbl_catatan"))
              ))))

# ---------------------------------------------------------------------
# 5. SERVER
# ---------------------------------------------------------------------
catatan <- data.frame(
  Parameter = c("Wilayah", "Lat, Alt, tinggi angin", "Tb 10 \u00B0C; GDD harian", "Ambang GDD 4 fase",
                "k, RUE, SLA", "kg, km", "Partisi per fase", "Kc per fase",
                "KL, TLP, KAT awal, runoff, intersepsi, Zr", "Kondisi awal", "Kadar air umbi", "Gugur daun (sen_daun)", "Kalibrasi dan validasi"),
  Sumber_dan_status = c(
    "Parameter default dipisah per wilayah (param_wilayah di app.R). Memilih wilayah memuat ulang semua parameter, dan data iklim bawaan ikut wilayah. Wilayah awal diatur lewat wilayah_awal.",
    "Tapanuli Utara: 2,2614 LU, elevasi 150-1700 m; Banyumas: 7,53 LS, elevasi 0-3100 m; angin diukur pada 2 m. Elevasi yang dipakai = titik tengah rentang (925 m dan 1550 m). [VERIFIKASI]",
    "Tb 10 \u00B0C. GDD harian = maks(0, (Tmax+Tmin)/2 - Tb), tanpa batas atas. Data iklim: NASA POWER.",
    "260, 510, 1260, 850 \u00B0C.hari (total 2880). Tidak ada lagi durasi normal: fase berpindah dan panen terjadi saat GDD kumulatif mencapai ambang, jadi umur tanaman ditentukan data iklim saja.",
    "k = 0,78; RUE = 1,64; SLA = 242,613 cm2/g (sama untuk kedua wilayah).",
    "kg = 0,11; km = 0,0005 kg CH2O/kg BK/hari (dipakai sebagai g/g/hari pada 20 \u00B0C, Q10 = 2). Nilai km dikembalikan ke 0,0005; cek respirasi pemeliharaan (Rm) pada hasil.",
    "Fase 1: 0,45/0,30/0,25/0; fase 2: 0,45/0,30/0,20/0,05; fase 3: 0,21/0,23/0,06/0,50; fase 4: 0,10/0,15/0,05/0,70. Urutan: daun, batang, akar, umbi.",
    "Kc init/dev/mid/late = 0,30/0,55/0,80/0,55.",
    "KL 40% (asumsi awal), TLP 4,55% (asumsi awal), KAT awal 32,45% (asumsi awal), fraksi limpasan 0,4, koefisien intersepsi 0,4233, kedalaman akar maks 60 cm (Zr = 600 mm).",
    "LAI awal 0,89; daun 82,73, batang 520,11, akar 3,37, umbi 950,45 (diasumsikan g BK/m2). LAI awal hanya dipakai pada hari pertama; sesudahnya LAI dihitung dari biomassa daun x SLA.",
    "Default 65% (bobot segar), dapat diubah. Bobot basah = bobot kering / (1 - KA). Gunakan hasil pengukuran atau literatur; rentang uji pada Analisis sensitivitas 60-75%. [VERIFIKASI]",
    "Fraksi BK daun yang gugur per hari (keluar dari biomassa hidup, neraca massa tetap tertutup). Default 0 = perilaku model lama (tanpa gugur daun). Dapat dikalibrasi.",
    "Tab Kalibrasi dan Validasi: tiap tahun data = satu musim tanam penuh pada tanggal tanam yang sama; keluaran yang dibandingkan = umbi basah (ton/ha) vs produktivitas observasi (kuintal/ha dibagi 10). Metrik: RMSE, RRMSE, MAE, MAPE, Bias, R2, NSE, d."),
  stringsAsFactors = FALSE)
names(catatan) <- c("Parameter", "Sumber dan status")

server <- function(input, output, session) {
  
  # --- data cuaca ---
  upload <- reactiveValues()          # data unggahan, disimpan per wilayah
  observeEvent(input$file_cuaca, {
    upload[[input$wilayah]] <- list(path = input$file_cuaca$datapath, name = input$file_cuaca$name)
  })
  cuaca <- reactive({
    w <- if (is.null(input$wilayah)) wilayah_awal else input$wilayah
    tryCatch({
      up <- upload[[w]]
      if (!is.null(up)) {
        list(ok = TRUE, data = baca_cuaca(up$path, up$name), nama = paste0(w, ": ", up$name))
      } else if (file.exists(file_wilayah[[w]])) {
        list(ok = TRUE, data = baca_cuaca(file_wilayah[[w]]), nama = paste0(w, ": ", file_wilayah[[w]]))
      } else list(ok = FALSE, msg = paste0("Belum ada data cuaca untuk ", w, ". Unggah file CSV/xlsx pada bagian 1 ",
                                           "atau letakkan ", file_wilayah[[w]], " di folder aplikasi."))
    }, error = function(e) list(ok = FALSE, msg = conditionMessage(e)))
  })
  output$info_data <- renderText({
    cu <- cuaca()
    if (!cu$ok) return(cu$msg)
    d <- cu$data
    paste0(cu$nama, "\n", nrow(d), " hari: ", format(min(d$tgl)), " s/d ", format(max(d$tgl)))
  })
  observeEvent(cuaca(), {
    cu <- cuaca()
    if (cu$ok) {
      r <- range(cu$data$tgl)
      cur <- isolate(input$tgl_tanam)
      updateDateInput(session, "tgl_tanam", min = r[1], max = r[2],
                      value = if (is.null(cur) || is.na(cur) || cur < r[1] || cur > r[2]) r[1] else cur)
      cur2 <- isolate(input$tgl_acuan)
      updateDateInput(session, "tgl_acuan", min = r[1], max = r[2],
                      value = if (is.null(cur2) || is.na(cur2) || cur2 < r[1] || cur2 > r[2]) min(r[1] + 60, r[2]) else cur2)
    }
  })
  
  # --- pengisian parameter mengikuti wilayah; reset dan normalisasi ---
  isi_input <- function(d, dengan_tanggal = TRUE) {
    for (id in names(d)) {
      if (id == "tgl_tanam") { if (dengan_tanggal) updateDateInput(session, id, value = d[[id]]) }
      else updateNumericInput(session, id, value = unname(as.numeric(d[[id]])))
    }
  }
  observeEvent(input$wilayah, {
    isi_input(default_input(param_wilayah[[input$wilayah]]), dengan_tanggal = FALSE)
    showNotification(paste0("Parameter dimuat untuk ", input$wilayah, ". Klik Jalankan simulasi untuk memperbarui hasil."),
                     type = "message")
  }, ignoreInit = TRUE)
  observeEvent(input$reset, isi_input(default_input(param_wilayah[[input$wilayah]])))
  observeEvent(input$norm, {
    for (r in 1:4) {
      v <- vapply(nm_organ, function(o) { x <- input[[paste("pt", r, o, sep = "_")]]
      if (is.null(x) || is.na(x) || x < 0) 0 else x }, 0)
      if (sum(v) > 0) {
        v <- v / sum(v)
        for (o in nm_organ) updateNumericInput(session, paste("pt", r, o, sep = "_"), value = round(v[[o]], 4))
      }
    }
  })
  lapply(1:4, function(r) {
    output[[paste0("jml_pt_", r)]] <- renderUI({
      v <- vapply(nm_organ, function(o) { x <- input[[paste("pt", r, o, sep = "_")]]
      if (is.null(x) || is.na(x)) NA_real_ else x }, 0)
      j <- sum(v)
      tags$span(style = paste0("font-weight:600;color:", if (is.na(j) || abs(j - 1) > 1e-6) "#c62828" else "#2e7d32"),
                if (is.na(j)) "?" else sprintf("%.2f", j))
    })
  })
  
  # --- total GDD sampai panen (jumlah ambang 4 fase; umur panen mengikuti data iklim) ---
  output$gdd_total_info <- renderUI({
    g <- vapply(1:4, function(i) { v <- input[[paste0("gdd_", i)]]; if (is.null(v) || is.na(v)) NA_real_ else v }, 0)
    tags$p(style = "font-size:12px;color:#555;margin-top:6px",
           sprintf("Total GDD sampai panen: %.0f \u00B0C.hari. Umur panen mengikuti data iklim.", sum(g)))
  })
  
  # --- simulasi ---
  hasil <- eventReactive(input$run, {
    cu <- cuaca()
    if (!cu$ok) return(list(ok = FALSE, msg = cu$msg))
    p <- param_dari_input(input)
    tryCatch(list(ok = TRUE, df = simulasi_singkong(p, cu$data), p = p, wilayah = input$wilayah),
             error = function(e) list(ok = FALSE, msg = conditionMessage(e)))
  }, ignoreNULL = FALSE)
  H <- function() {
    h <- hasil()
    validate(need(h$ok, paste("Simulasi gagal:", h$msg)))
    h
  }
  
  # --- ringkasan ---
  kartu <- function(nilai, ket, kelas = "") div(class = paste("kartu", kelas), div(class = "nilai", nilai), div(class = "ket", ket))
  output$kartu <- renderUI({
    h <- H(); d <- h$df; a <- d[nrow(d), ]
    tagList(
      kartu(h$wilayah, "Wilayah", "biru"), kartu(a$HST, "Umur panen (HST)"), kartu(format(a$Tanggal, "%d %b %Y"), "Tanggal panen"),
      kartu(sprintf("%.1f", a$ProdUmbi_tonBK_ha), "Umbi kering (ton BK/ha)", "oranye"),
      kartu(sprintf("%.1f", a$ProdUmbiBasah_ton_ha), sprintf("Umbi basah (ton/ha), KA %.0f%%", h$p$KA_umbi), "oranye"),
      kartu(sprintf("%.1f", a$ProdTotal_tonBK_ha), "Biomassa hidup total (ton BK/ha)"),
      kartu(sprintf("%.2f", a$IndeksPanen), "Indeks panen"),
      kartu(sprintf("%.2f", max(d$LAI)), "LAI maksimum", "biru"),
      kartu(sprintf("%.0f", sum(d$CH)), "Hujan musim (mm)", "biru"),
      kartu(sprintf("%.0f", sum(d$ETa)), "ETa musim (mm)", "biru"),
      kartu(sprintf("%.2f", mean(d$WDF[-1])), "Rerata Ta/Tm", "biru"))
  })
  output$tbl_fase <- renderTable({
    h <- H(); d <- h$df; p <- h$p; batas <- c(0, cumsum(p$gdd_fase))
    do.call(rbind, lapply(1:4, function(f) {
      i <- which(d$FaseNo == f); if (!length(i)) return(NULL)
      a <- min(i); b <- max(i)
      data.frame(Fase = nama_fase[f], `Durasi aktual (hari)` = length(i),
                 `Ambang GDD` = p$gdd_fase[f], `GDD kumulatif akhir` = batas[f + 1],
                 Mulai = format(d$Tanggal[a]), Selesai = format(d$Tanggal[b]),
                 `Kc` = d$Kc[max(a, 2)], `LAI akhir` = d$LAI[b],
                 `Umbi (t BK/ha)` = d$ProdUmbi_tonBK_ha[b], `Total (t BK/ha)` = d$ProdTotal_tonBK_ha[b],
                 `Suhu rerata` = mean(d$Suhu[i]), check.names = FALSE)
    }))
  }, digits = 2, striped = TRUE, spacing = "s")
  output$info_kontrol <- renderUI({
    h <- H(); d <- h$df; im <- attr(d, "imputasi"); p <- h$p
    lai_t <- p$sla * p$wdaun_awal / 10000
    tagList(
      tags$p(style = "color:#555;font-size:12px",
             sprintf("Kontrol: residu neraca air maks %.1e mm; residu biomassa maks %.1e g/m\u00B2. Imputasi (hari): Tmax %d, Tmin %d, suhu %d, RH %d, Rs %d, angin %d, CH %d.",
                     max(abs(d$ResiduAir_mm)), max(abs(d$ResiduBiomassa_gm2)),
                     im[["tmax"]], im[["tmin"]], im[["suhu"]], im[["rh"]], im[["Rs"]], im[["angin"]], im[["CH"]])),
      if (abs(lai_t - p$LAI_awal) > 0.1 * lai_t)
        tags$p(style = "color:#9a5b00;font-size:12px",
               sprintf("Peringatan konsistensi: LAI awal (%.2f) tidak sama dengan SLA x daun awal / 10000 (%.2f). LAI hari pertama memakai LAI awal, hari berikutnya dihitung dari biomassa daun, sehingga LAI melonjak pada hari ke-2.", p$LAI_awal, lai_t)),
      if (max(d$LAI) > 8)
        tags$p(style = "color:#9a5b00;font-size:12px",
               sprintf("Peringatan: LAI maksimum %.1f jauh di atas kisaran singkong lapang (sekitar 3 sampai 6). Tanpa gugur daun, LAI dan biomassa terus naik; atur laju gugur daun (bagian 4) atau kalibrasi.", max(d$LAI))))
  })
  
  # --- grafik ---
  gaya <- function() par(mar = c(4.2, 4.4, 2.6, 1), las = 1, cex.main = 1.05)
  garis_fase <- function(d) {
    x <- d$HST[match(2:4, d$FaseNo)]
    abline(v = x[!is.na(x)], lty = 3, col = "grey70")
  }
  output$p_tu <- renderPlot({
    h <- H(); d <- h$df; gaya()
    plot(d$HST, d$GDD_kumul, type = "l", lwd = 2, col = "#1d4d2b", xlab = "HST", ylab = "GDD kumulatif (\u00B0C.hari)",
         main = "GDD kumulatif (garis putus = ambang fase)")
    abline(h = cumsum(h$p$gdd_fase), lty = 3, col = "grey70"); garis_fase(d); grid()
  })
  output$p_kc <- renderPlot({
    d <- H()$df; gaya()
    plot(d$HST, d$Kc, type = "l", lwd = 2, col = "darkgreen", ylim = c(0, max(1, d$Kc)),
         xlab = "HST", ylab = "Kc", main = "Koefisien tanaman (mengikuti fase GDD)"); garis_fase(d); grid()
  })
  output$p_suhu <- renderPlot({
    h <- H(); d <- h$df; gaya()
    plot(d$HST, d$Tmax, type = "l", col = "#c0392b", ylim = range(c(d$Tmin, d$Tmax, h$p$tb)),
         xlab = "HST", ylab = "Suhu (\u00B0C)", main = "Tmax dan Tmin harian (garis putus = Tb)")
    lines(d$HST, d$Tmin, col = "#4682b4"); abline(h = h$p$tb, lty = 2, col = "grey40"); garis_fase(d); grid()
    legend("bottomright", legend = c("Tmax", "Tmin"), col = c("#c0392b", "#4682b4"), lty = 1, bty = "n", cex = .8)
  })
  output$p_fsuhu <- renderPlot({
    d <- H()$df; gaya()
    plot(d$HST, d$GDD_hari, type = "l", col = "#e08a00", xlab = "HST", ylab = "GDD harian (\u00B0C.hari)", main = "GDD harian")
    garis_fase(d); grid()
  })
  output$p_organ <- renderPlot({
    d <- H()$df; gaya()
    matplot(d$HST, d[, names(warna_organ)], type = "l", lty = 1, lwd = 2, col = warna_organ,
            xlab = "HST", ylab = "Biomassa (g BK/m\u00B2)", main = "Biomassa organ"); garis_fase(d); grid()
    legend("topleft", legend = names(warna_organ), col = warna_organ, lty = 1, lwd = 2, bty = "n", cex = .8)
  })
  output$p_lai <- renderPlot({
    d <- H()$df; gaya()
    plot(d$HST, d$LAI, type = "l", lwd = 2, col = "forestgreen", xlab = "HST", ylab = "LAI", main = "Indeks luas daun"); garis_fase(d); grid()
  })
  output$p_pn <- renderPlot({
    d <- H()$df; gaya()
    matplot(d$HST, d[, c("Bp", "Ba")], type = "l", lty = 1, lwd = 1.5, col = c("grey55", "#2e7d32"),
            xlab = "HST", ylab = "g BK/m\u00B2/hari", main = "Biomassa potensial (Bp) dan aktual (Ba, dibatasi air)"); grid()
    legend("topleft", legend = c("Bp potensial", "Ba aktual"), col = c("grey55", "#2e7d32"), lty = 1, bty = "n", cex = .8)
  })
  output$p_partisi <- renderPlot({
    h <- H(); pt <- h$p$partisi
    par(mar = c(4.2, 4.4, 2.6, 1), las = 1, cex.main = 1.05)
    m <- t(pt[, c("akar", "batang", "daun", "umbi")])
    barplot(m, col = warna_organ, names.arg = 1:4, xlab = "Fase", ylab = "Fraksi BK baru", main = "Partisi per fase")
    legend("topleft", legend = names(warna_organ), fill = warna_organ, bty = "n", cex = .7, horiz = TRUE)
  })
  output$p_kat <- renderPlot({
    h <- H(); d <- h$df; gaya()
    plot(d$HST, d$KAT, type = "l", lwd = 2, col = "#1f77b4", ylim = range(c(d$KAT, h$p$TLP, h$p$KL)),
         xlab = "HST", ylab = "KAT (m\u00B3/m\u00B3)", main = "Kadar air tanah")
    abline(h = c(h$p$KL, h$p$TLP), lty = 2, col = c("darkgreen", "red"))
    legend("bottomright", legend = c("KAT", "KL", "TLP"), col = c("#1f77b4", "darkgreen", "red"), lty = c(1, 2, 2), bty = "n", cex = .8); grid()
  })
  output$p_et <- renderPlot({
    d <- H()$df; gaya()
    matplot(d$HST, d[, c("ETo", "ETc", "ETa")], type = "l", lty = 1, lwd = 1.5, col = c("grey50", "#e08a00", "#1f77b4"),
            xlab = "HST", ylab = "mm/hari", main = "Evapotranspirasi"); grid()
    legend("topleft", legend = c("ETo", "ETc (Etm)", "ETa (Es+Ta)"), col = c("grey50", "#e08a00", "#1f77b4"), lty = 1, bty = "n", cex = .8)
  })
  output$p_wdf <- renderPlot({
    d <- H()$df; gaya()
    plot(d$HST, d$WDF, type = "l", col = "#8e44ad", ylim = c(0, 1.05), xlab = "HST", ylab = "Ta/Tm (WDF)",
         main = "Faktor stres air (1 = tanpa stres)"); grid()
  })
  output$p_air_total <- renderPlot({
    d <- H()$df; n <- nrow(d)
    tot <- c(Hujan = sum(d$CH), Intersepsi = sum(d$Intersepsi), Limpasan = sum(d$Runoff),
             Perkolasi = sum(d$Perkolasi), Es = sum(d$Ea), Ta = sum(d$Ta),
             dSimpanan = d$SimpananAir_mm[n] - d$SimpananAir_mm[1])
    par(mar = c(4.2, 6.5, 2.6, 1), las = 1, cex.main = 1.05)
    bp <- barplot(tot, horiz = TRUE, col = c("#1f77b4", "grey60", "grey60", "#8c564b", "#e08a00", "#2e7d32", "#9467bd"),
                  xlab = "mm selama musim", main = "Total neraca air musim", xlim = c(0, max(tot) * 1.15))
    text(tot, bp, sprintf("%.0f", tot), pos = 4, cex = .8)
  })
  skenario_garis <- function(kolom, ylab, judul) {
    d <- H()$df; gaya()
    sk <- sk_daftar$d
    xs <- c(d$HST, unlist(lapply(sk, function(s) s$df$HST)))
    ys <- c(d[[kolom]], unlist(lapply(sk, function(s) s$df[[kolom]])))
    plot(range(xs), range(ys, na.rm = TRUE), type = "n", xlab = "HST", ylab = ylab, main = judul); grid()
    lines(d$HST, d[[kolom]], lwd = 2.5, col = "black")
    for (i in seq_along(sk)) lines(sk[[i]]$df$HST, sk[[i]]$df[[kolom]], lwd = 1.8, col = i + 1, lty = 2)
    legend("topleft", legend = c("Saat ini", vapply(sk, function(s) s$nama, "")), col = c("black", seq_along(sk) + 1),
           lty = c(1, rep(2, length(sk))), lwd = 2, bty = "n", cex = .8)
  }
  sk_daftar <- reactiveValues(d = list())
  output$p_umbi <- renderPlot(skenario_garis("ProdUmbi_tonBK_ha", "Umbi (ton BK/ha)", "Umbi kering kumulatif (saat ini vs skenario tersimpan)"))
  output$p_bio <- renderPlot({
    d <- H()$df; gaya()
    cl <- c("#E08A00", "#8B4513", "#4682B4", "#228B22", "black")
    matplot(d$HST, d[, c("ProdUmbi_tonBK_ha", "ProdAkar_tonBK_ha", "ProdBatang_tonBK_ha", "ProdDaun_tonBK_ha",
                         "ProdTotal_tonBK_ha")], type = "l", lty = 1, lwd = 2, col = cl,
            xlab = "HST", ylab = "ton BK/ha", main = "Biomassa organ dan total"); grid()
    legend("topleft", legend = c("Umbi", "Akar", "Batang", "Daun", "Total"), col = cl, lty = 1, lwd = 2, bty = "n", cex = .75)
  })
  output$p_ip <- renderPlot({
    d <- H()$df; gaya()
    plot(d$HST, d$IndeksPanen, type = "l", lwd = 2, col = "#e08a00", ylim = c(0, 1), xlab = "HST",
         ylab = "Umbi / biomassa hidup total", main = "Indeks panen"); grid()
  })
  output$p_wue <- renderPlot({
    d <- H()$df; gaya()
    plot(d$HST, d$WUE_gL, type = "l", col = "#2e7d32", xlab = "HST", ylab = "g BK / L air (kenaikan biomassa / ETa)", main = "WUE harian"); grid()
  })
  
  # --- skenario ---
  observeEvent(input$simpan_sk, {
    h <- hasil()
    if (!h$ok) { showNotification("Tidak ada hasil valid untuk disimpan.", type = "error"); return() }
    nama <- trimws(input$nama_sk); if (!nzchar(nama)) nama <- paste("Skenario", length(sk_daftar$d) + 1)
    sk_daftar$d <- c(sk_daftar$d, list(list(nama = nama, df = h$df, p = h$p)))
    updateTextInput(session, "nama_sk", value = paste("Skenario", length(sk_daftar$d) + 1))
  })
  observeEvent(input$hapus_sk, sk_daftar$d <- list())
  output$p_sk <- renderPlot(skenario_garis("ProdTotal_tonBK_ha", "Biomassa total (ton BK/ha)", "Biomassa hidup total: saat ini vs skenario"))
  output$tbl_sk <- renderTable({
    h <- H(); ring <- function(nama, d) { a <- d[nrow(d), ]
    data.frame(Skenario = nama, `HST panen` = a$HST, `Umbi BK (t/ha)` = a$ProdUmbi_tonBK_ha, `Umbi basah (t/ha)` = a$ProdUmbiBasah_ton_ha,
               `Total BK (t/ha)` = a$ProdTotal_tonBK_ha,
               `Indeks panen` = a$IndeksPanen, `LAI maks` = max(d$LAI), check.names = FALSE) }
    do.call(rbind, c(list(ring("Saat ini", h$df)), lapply(sk_daftar$d, function(s) ring(s$nama, s$df))))
  }, digits = 2, striped = TRUE, spacing = "s")
  
  # --- analisis sensitivitas kadar air umbi ---
  baca_angka <- function(x) {
    v <- suppressWarnings(as.numeric(trimws(strsplit(if (is.null(x)) "" else x, "[,;[:space:]]+")[[1]])))
    v[is.finite(v)]
  }
  sens <- reactive({
    h <- H(); a <- h$df[nrow(h$df), ]
    ka <- baca_angka(input$ka_skenario)
    validate(need(length(ka) > 0 && all(ka > 0 & ka < 95), "Isi skenario kadar air (%) antara 0 dan 95, pisahkan koma."))
    ka_dasar <- h$p$KA_umbi
    ka <- sort(unique(c(ka, ka_dasar)))
    obs <- baca_angka(input$obs_bps)
    obs <- obs[obs > 0]
    kering <- a$ProdUmbi_tonBK_ha
    basah <- kering / (1 - ka / 100)
    i0 <- which(ka == ka_dasar)
    out <- data.frame(`KA (%)` = ka, Peran = ifelse(ka == ka_dasar, "Dasar", ""),
                      `Umbi kering (t BK/ha)` = kering, `Umbi basah (t/ha)` = basah,
                      `Selisih vs dasar (%)` = 100 * (basah - basah[i0]) / basah[i0], check.names = FALSE)
    if (length(obs) > 0) {
      e <- lapply(basah, function(b) b - obs)
      out$Bias <- vapply(e, mean, 0)
      out$RMSE <- vapply(e, function(x) sqrt(mean(x^2)), 0)
      out$MAE  <- vapply(e, function(x) mean(abs(x)), 0)
      out$`MAPE (%)` <- vapply(basah, function(b) 100 * mean(abs(b - obs) / obs), 0)
      out$`Perubahan RMSE vs dasar (%)` <- if (out$RMSE[i0] > 0) 100 * (out$RMSE - out$RMSE[i0]) / out$RMSE[i0] else NA_real_
    }
    list(tab = out, obs = obs, ka = ka, basah = basah, ka_dasar = ka_dasar, kering = kering)
  })
  output$info_sens <- renderUI({
    s <- sens()
    tags$p(style = "color:#555;font-size:12px",
           sprintf("Umbi kering hasil simulasi: %.2f t BK/ha (tidak bergantung pada kadar air). Kadar air dasar: %.0f%%. %s",
                   s$kering, s$ka_dasar,
                   if (length(s$obs)) sprintf("Observasi BPS: %d nilai, rerata %.2f t/ha.", length(s$obs), mean(s$obs))
                   else "Isi produktivitas observasi BPS untuk menghitung RMSE, MAE, dan MAPE."))
  })
  output$p_sens <- renderPlot({
    s <- sens(); gaya()
    yl <- range(c(0, s$basah, s$obs)) * c(1, 1.12)
    bp <- barplot(s$basah, names.arg = paste0(s$ka, "%"), col = ifelse(s$ka == s$ka_dasar, "#E08A00", "#c9cfd6"),
                  ylim = yl, xlab = "Kadar air umbi", ylab = "Umbi basah (ton/ha)", main = "Produktivitas umbi basah menurut skenario kadar air")
    text(bp, s$basah, sprintf("%.1f", s$basah), pos = 3, cex = .85)
    if (length(s$obs)) {
      abline(h = mean(s$obs), lty = 2, lwd = 2, col = "#c0392b")
      legend("topleft", legend = c("Rerata observasi BPS", "KA dasar"), col = c("#c0392b", "#E08A00"),
             lty = c(2, NA), pch = c(NA, 15), lwd = 2, bty = "n", cex = .8)
    }
  })
  output$tbl_sens <- renderTable(sens()$tab, digits = 2, striped = TRUE, spacing = "s")
  output$cat_sens <- renderUI({
    s <- sens()
    jawab <- if (length(s$obs)) {
      tb <- s$tab; j <- which.min(tb$RMSE); r <- range(tb$`Umbi basah (t/ha)`)
      sprintf("Rentang umbi basah antar skenario %.1f sampai %.1f t/ha (%.0f%% dari nilai dasar); KA dengan RMSE terkecil: %.0f%% (RMSE %.2f t/ha). ",
              r[1], r[2], 100 * diff(r) / tb$`Umbi basah (t/ha)`[tb$Peran == "Dasar"], tb$`KA (%)`[j], tb$RMSE[j])
    } else ""
    tags$div(style = "color:#555;font-size:12px",
             tags$p(jawab),
             tags$p("Catatan: karena bobot basah = BK / (1 - KA), kadar air hanya mengubah skala hasil, bukan dinamika biomassa. Pertanyaan stabilitas model terhadap parameter lain (k, RUE, km, dll.) perlu diuji terpisah."),
             tags$p("Penting: KA yang paling cocok dengan data BPS belum tentu kadar air aktual singkong, jangan diperlakukan sebagai hasil pengukuran. Tetapkan KA realistis dari data pengukuran atau literatur; analisis ini untuk menguji kestabilan hasil terhadap asumsi, bukan untuk mencari angka yang paling cocok."))
  })
  
  # --- analisis sensitivitas multi-parameter (satu parameter diubah per run) ---
  ringkas_sens <- function(df) {
    a <- df[nrow(df), ]
    c(basah = a$ProdUmbiBasah_ton_ha, kering = a$ProdUmbi_tonBK_ha, total = a$ProdTotal_tonBK_ha,
      ip = a$IndeksPanen, hst = a$HST, lai = max(df$LAI))
  }
  sens_multi <- eventReactive(input$run_sens, {
    cu <- cuaca(); validate(need(cu$ok, cu$msg))
    p0 <- param_dari_input(input)
    kode <- input$sens_par
    validate(need(length(kode) > 0, "Pilih minimal satu parameter."))
    vr <- baca_angka(input$sens_var); vr <- sort(unique(vr[vr > -100 & vr != 0]))
    validate(need(length(vr) > 0, "Isi perubahan relatif (%), misalnya -20, -10, 10, 20."))
    base <- tryCatch(suppressWarnings(simulasi_singkong(p0, cu$data)), error = function(e) conditionMessage(e))
    validate(need(!is.character(base), paste("Simulasi dasar gagal:", base)))
    b <- ringkas_sens(base)
    obs <- baca_angka(input$obs_bps); obs <- obs[obs > 0]
    n <- length(kode) * length(vr); rows <- vector("list", n); j <- 0
    withProgress(message = "Menjalankan model", value = 0, {
      for (k in kode) for (v in vr) {
        j <- j + 1
        p <- p0; p[[k]] <- p0[[k]] * (1 + v / 100)
        r <- tryCatch(ringkas_sens(suppressWarnings(simulasi_singkong(p, cu$data))), error = function(e) NULL)
        if (is.null(r)) r <- setNames(rep(NA_real_, length(b)), names(b))
        nilai <- if (length(p[[k]]) == 1) p[[k]] else NA_real_
        rows[[j]] <- data.frame(kode = k, parameter = names(sens_choices)[match(k, sens_choices)], var = v,
                                nilai = nilai, t(r), stringsAsFactors = FALSE)
        incProgress(1 / n, detail = sprintf("%s %+g%%", names(sens_choices)[match(k, sens_choices)], v))
      }
    })
    runs <- do.call(rbind, rows)
    if (length(obs)) {
      runs$RMSE <- vapply(runs$basah, function(x) if (is.na(x)) NA_real_ else sqrt(mean((x - obs)^2)), 0)
      runs$MAE  <- vapply(runs$basah, function(x) if (is.na(x)) NA_real_ else mean(abs(x - obs)), 0)
      runs$MAPE <- vapply(runs$basah, function(x) if (is.na(x)) NA_real_ else 100 * mean(abs(x - obs) / obs), 0)
    }
    list(runs = runs, base = b, vr = vr, obs = obs,
         rmse0 = if (length(obs)) sqrt(mean((b[["basah"]] - obs)^2)) else NA_real_)
  })
  sens_ringkas <- reactive({
    m <- sens_multi(); y <- input$sens_out
    if (is.null(y) || !nzchar(y)) y <- "basah"
    y0 <- m$base[[y]]; d <- m$runs
    d$y <- d[[y]]; d$dY <- 100 * (d$y - y0) / y0; d$SI <- d$dY / d$var
    vlo <- min(m$vr); vhi <- max(m$vr)
    rows <- lapply(unique(d$kode), function(k) {
      x <- d[d$kode == k, ]
      lo <- x[x$var == vlo, ]; hi <- x[x$var == vhi, ]
      sw <- suppressWarnings(max(abs(x$dY), na.rm = TRUE)); if (!is.finite(sw)) sw <- NA_real_
      si <- if (all(is.na(x$SI))) NA_real_ else mean(abs(x$SI), na.rm = TRUE)
      data.frame(kode = k, Parameter = x$parameter[1],
                 lo = if (nrow(lo)) lo$y else NA_real_, hi = if (nrow(hi)) hi$y else NA_real_,
                 dlo = if (nrow(lo)) lo$dY else NA_real_, dhi = if (nrow(hi)) hi$dY else NA_real_,
                 swing = sw, SI = si, gagal = sum(is.na(x$y)), stringsAsFactors = FALSE)
    })
    s <- do.call(rbind, rows)
    s <- s[order(-s$SI, na.last = TRUE), ]
    s$Peringkat <- seq_len(nrow(s))
    s$Kategori <- ifelse(is.na(s$SI), "-", ifelse(s$SI >= 1, "Tinggi", ifelse(s$SI >= 0.2, "Sedang", "Rendah")))
    list(s = s, d = d, y = y, y0 = y0, vlo = vlo, vhi = vhi, label = names(sens_out_choices)[match(y, sens_out_choices)])
  })
  output$info_sens_m <- renderUI({
    if (!isTruthy(input$run_sens))
      return(tags$p(style = "color:#555;font-size:12px", "Pilih parameter, rentang perubahan, dan keluaran, lalu klik Jalankan analisis sensitivitas."))
    m <- sens_multi(); r <- sens_ringkas()
    tags$p(style = "color:#555;font-size:12px",
           sprintf("Nilai dasar (parameter saat ini): umbi basah %.2f t/ha, umbi kering %.2f t BK/ha, biomassa total %.2f t BK/ha, panen HST %d. %s Total %d run model.",
                   m$base[["basah"]], m$base[["kering"]], m$base[["total"]], round(m$base[["hst"]]),
                   if (length(m$obs)) sprintf("RMSE dasar terhadap BPS: %.2f t/ha.", m$rmse0) else "Isi data BPS untuk RMSE, MAE, MAPE.",
                   nrow(m$runs)))
  })
  output$p_tornado <- renderPlot({
    r <- sens_ringkas(); s <- r$s[order(r$s$SI, na.last = FALSE), ]; n <- nrow(s)
    par(mar = c(4.2, 12, 2.6, 1), las = 1, cex.main = 1.05)
    rg <- range(c(0, s$dlo, s$dhi), na.rm = TRUE); if (diff(rg) == 0) rg <- c(-1, 1)
    plot(NA, xlim = rg * 1.1, ylim = c(0.4, n + 0.6), yaxt = "n", xlab = paste("Perubahan", r$label, "(%)"), ylab = "",
         main = "Diagram tornado (urut indeks sensitivitas)")
    axis(2, at = seq_len(n), labels = s$Parameter, tick = FALSE, cex.axis = .8)
    for (i in seq_len(n)) {
      if (is.finite(s$dlo[i])) rect(0, i - .35, s$dlo[i], i + .35, col = "#4682B4", border = NA)
      if (is.finite(s$dhi[i])) rect(0, i - .35, s$dhi[i], i + .35, col = "#E08A00", border = NA)
    }
    abline(v = 0); grid(ny = NA)
    legend("bottomright", legend = c(sprintf("Parameter %+g%%", r$vlo), sprintf("Parameter %+g%%", r$vhi)),
           fill = c("#4682B4", "#E08A00"), bty = "n", cex = .8)
  })
  output$p_spider <- renderPlot({
    r <- sens_ringkas(); d <- r$d; kode <- unique(d$kode); gaya()
    col <- hcl.colors(length(kode), "Dark 3")
    plot(range(c(0, d$var)), range(c(0, d$dY), na.rm = TRUE), type = "n", xlab = "Perubahan parameter (%)",
         ylab = paste("Perubahan", r$label, "(%)"), main = "Respons keluaran terhadap perubahan parameter")
    abline(h = 0, v = 0, col = "grey60"); grid()
    for (i in seq_along(kode)) { x <- d[d$kode == kode[i], ]; x <- x[order(x$var), ]
    lines(c(x$var, 0)[order(c(x$var, 0))], c(x$dY, 0)[order(c(x$var, 0))], type = "b", pch = 16, cex = .6, col = col[i], lwd = 1.6) }
    legend("topleft", legend = d$parameter[match(kode, d$kode)], col = col, lty = 1, lwd = 2, bty = "n", cex = .65)
  })
  output$tbl_sens_m <- renderTable({
    r <- sens_ringkas(); s <- r$s
    o <- data.frame(Peringkat = s$Peringkat, Parameter = s$Parameter, lo = s$lo, hi = s$hi,
                    `Perubahan keluaran maks (%)` = s$swing, `Indeks sensitivitas` = s$SI, Kategori = s$Kategori,
                    `Run gagal` = s$gagal, check.names = FALSE)
    names(o)[3:4] <- c(sprintf("Keluaran pada %+g%%", r$vlo), sprintf("Keluaran pada %+g%%", r$vhi))
    o
  }, digits = 3, striped = TRUE, spacing = "s")
  runs_tabel <- function(m) {
    d <- m$runs
    o <- data.frame(Parameter = d$parameter, `Perubahan (%)` = d$var, `Nilai parameter` = d$nilai,
                    `Umbi basah (t/ha)` = d$basah, `Umbi kering (t BK/ha)` = d$kering,
                    `Biomassa total (t BK/ha)` = d$total, `Indeks panen` = d$ip, `HST panen` = d$hst,
                    `LAI maks` = d$lai, check.names = FALSE)
    if ("RMSE" %in% names(d)) { o$RMSE <- d$RMSE; o$MAE <- d$MAE; o$`MAPE (%)` <- d$MAPE }
    o
  }
  output$tbl_sens_run <- renderTable(runs_tabel(sens_multi()), digits = 3, striped = TRUE, spacing = "xs")
  output$unduh_sens <- downloadHandler(
    filename = function() paste0("sensitivitas_singkong_", format(Sys.Date(), "%Y%m%d"), ".csv"),
    content = function(file) write.csv(runs_tabel(sens_multi()), file, row.names = FALSE))
  output$cat_sens_m <- renderUI({
    r <- sens_ringkas(); s <- r$s[is.finite(r$s$SI), ]
    atas <- if (nrow(s)) sprintf("Parameter paling berpengaruh terhadap %s: %s. ", r$label,
                                 paste(head(s$Parameter, 3), collapse = ", ")) else ""
    tags$div(style = "color:#555;font-size:12px",
             tags$p(atas),
             tags$p("Indeks sensitivitas = rerata |perubahan keluaran (%) / perubahan parameter (%)|. Kategori (Tinggi >= 1, Sedang 0,2-1, Rendah < 0,2) hanya panduan kasar. Run gagal berarti kombinasi parameter melanggar syarat model atau data cuaca tidak cukup sampai panen (misalnya Tb atau ambang GDD berubah)."),
             tags$p("Keterbatasan: metode satu-parameter-per-run tidak menangkap interaksi antarparameter, dan persentase perubahan sama belum tentu sama masuk akalnya untuk tiap parameter (cek rentang realistis tiap parameter). Hasil ini menunjukkan seberapa stabil model, bukan parameter mana yang paling cocok dengan data BPS."))
  })
  
  # --- prediksi fase ---
  pred <- reactive({
    cu <- cuaca()
    if (!cu$ok) return(list(ok = FALSE, msg = cu$msg))
    tt <- input$tgl_tanam; ta <- input$tgl_acuan; tb <- input$tb; nr <- input$n_rata
    gdd <- vapply(1:4, function(i) { v <- input[[paste0("gdd_", i)]]; if (is.null(v) || is.na(v)) NA_real_ else v }, 0)
    if (is.null(tt) || is.na(tt) || is.null(ta) || is.na(ta) || is.null(tb) || is.na(tb) || anyNA(gdd) || any(gdd <= 0))
      return(list(ok = FALSE, msg = "Isi tanggal tanam, tanggal acuan, Tb, dan ambang GDD."))
    if (ta < tt) return(list(ok = FALSE, msg = "Tanggal acuan harus sama atau setelah tanggal tanam."))
    if (is.null(nr) || is.na(nr) || nr < 1) nr <- 14
    tryCatch(c(list(ok = TRUE), prediksi_fase(cu$data, tt, ta, tb, gdd, round(nr))),
             error = function(e) list(ok = FALSE, msg = conditionMessage(e)))
  })
  P <- function() { p <- pred(); validate(need(p$ok, p$msg)); p }
  output$kartu_pred <- renderUI({
    p <- P()
    if (p$fase_ac > p$nb) return(tagList(kartu("Siap panen", "GDD total tercapai"),
                                         kartu(sprintf("%.0f", p$cum_ac), "GDD kumulatif (\u00B0C.hari)")))
    tagList(kartu(lab_fase(p$fase_ac, p$nb), "Fase saat ini"),
            kartu(sprintf("%.0f", p$cum_ac), "GDD kumulatif (\u00B0C.hari)", "oranye"),
            kartu(sprintf("%.0f", p$sisa), "GDD tersisa ke fase berikutnya", "oranye"),
            kartu(format(p$tgl_next, "%d %b %Y"), "Estimasi pindah fase", "biru"),
            kartu(p$hari_lagi, "hari lagi", "biru"))
  })
  output$p_pred <- renderPlot({
    p <- P(); gaya(); ia <- p$n_obs; tot <- tail(p$batas, 1)
    iend <- which(p$kum >= tot)[1]
    iend <- if (is.na(iend)) length(p$kum) else min(length(p$kum), iend + 10)
    iend <- max(iend, min(length(p$kum), ia + 30))
    plot(p$tgl[1:iend], p$kum[1:iend], type = "n", ylim = c(0, max(tot, p$kum[iend]) * 1.03),
         xlab = "Tanggal", ylab = "GDD kumulatif (\u00B0C.hari)", main = "GDD aktual (garis) dan prakiraan (putus)")
    abline(h = p$batas[-1], lty = 3, col = "grey60")
    text(p$tgl[1], p$batas[-1], labels = paste("akhir Fase", 1:p$nb), adj = c(0, -0.4), cex = .75, col = "grey35")
    lines(p$tgl[1:ia], p$kum[1:ia], lwd = 2.5, col = "#1d4d2b")
    lines(p$tgl[ia:iend], p$kum[ia:iend], lwd = 2.5, lty = 2, col = "#e08a00")
    abline(v = p$tgl[ia], lty = 2, col = "#4682b4"); grid()
    legend("bottomright", legend = c("Aktual", "Prakiraan", "Tanggal acuan"), col = c("#1d4d2b", "#e08a00", "#4682b4"),
           lty = c(1, 2, 2), lwd = 2, bty = "n", cex = .8)
  })
  output$tbl_pred_fase <- renderTable(P()$tab_fase, digits = 0, striped = TRUE, spacing = "s")
  output$tbl_pred_h <- renderTable(P()$tab_h, digits = 0, striped = TRUE, spacing = "s")
  output$info_pred <- renderUI({
    p <- P()
    t1 <- if (p$fase_ac <= p$nb)
      sprintf("Perhitungan sederhana (GDD harian tetap %.1f \u00B0C.hari/hari = rerata %d hari terakhir): %.0f / %.1f = %.1f hari. Dengan GDD harian prakiraan: %d hari. ",
              p$rata, p$n_rata, p$sisa, p$rata, p$est_sederhana, p$hari_lagi) else ""
    tags$p(style = "color:#555;font-size:12px",
           t1, sprintf("Dari %d hari prakiraan ke depan, %d hari memakai data suhu setelah tanggal acuan; sisanya memakai rerata GDD %d hari terakhir. Tanggal bertanda (est.) adalah estimasi.",
                       p$horizon_maks, p$n_dari_data, p$n_rata))
  })
  
  # --- tabel dan unduhan ---
  output$tbl_harian <- renderTable({
    d <- H()$df; st <- max(1, round(input$langkah %||% 10))
    d$Tanggal <- format(d$Tanggal)
    d[seq(1, nrow(d), by = st), c("Tanggal", "HST", "Fase", "Tmax", "Tmin", "GDD_hari", "GDD_kumul", "CH", "Radiasi", "ETo", "ETc", "ETa",
                                  "KAT", "WDF", "LAI", "Ba", "Daun", "Batang", "Akar", "Umbi",
                                  "ProdUmbi_tonBK_ha", "ProdUmbiBasah_ton_ha")]
  }, digits = 3, striped = TRUE, spacing = "xs")
  output$tbl_catatan <- renderTable(catatan, striped = TRUE, spacing = "s")
  output$unduh_csv <- downloadHandler(
    filename = function() paste0("hasil_harian_singkong_", format(Sys.Date(), "%Y%m%d"), ".csv"),
    content = function(file) write.csv(H()$df, file, row.names = FALSE))
  output$unduh_par <- downloadHandler(
    filename = function() paste0("parameter_singkong_", format(Sys.Date(), "%Y%m%d"), ".csv"),
    content = function(file) {
      p <- H()$p
      x <- unlist(lapply(names(p), function(n) {
        v <- p[[n]]
        if (is.matrix(v)) { vv <- as.vector(t(v)); names(vv) <- paste0(n, "_", rep(rownames(v), each = ncol(v)), "_", rep(colnames(v), nrow(v))); vv }
        else if (length(v) > 1) { names(v) <- paste0(n, "_", seq_along(v)); v }
        else { names(v) <- n; v } }))
      write.csv(data.frame(parameter = c("wilayah", names(x)), nilai = c(H()$wilayah, as.character(x))),
                file, row.names = FALSE)
    })
  
  # =====================================================================
  # KALIBRASI DAN VALIDASI
  # =====================================================================
  as_thn <- function(x) if (is.null(x) || !length(x)) integer(0) else as.integer(x)
  kal <- reactiveValues(hasil = NULL, versi = 0)
  
  # --- data observasi ---
  obs_up <- reactiveVal(NULL)
  observeEvent(input$file_obs, obs_up(list(path = input$file_obs$datapath, name = input$file_obs$name)))
  obs_all <- reactive({
    tryCatch({
      up <- obs_up()
      if (!is.null(up)) return(list(ok = TRUE, data = baca_obs(up$path, up$name), sumber = up$name))
      f <- file_obs[file.exists(file_obs)]
      if (length(f)) return(list(ok = TRUE, data = baca_obs(f[1], f[1]), sumber = f[1]))
      list(ok = TRUE, data = obs_bawaan, sumber = "data bawaan (contoh dari gambar, 2014-2018)")
    }, error = function(e) list(ok = FALSE, msg = conditionMessage(e)))
  })
  obs_wil <- reactive({
    o <- obs_all(); w <- input$wilayah
    if (!o$ok) return(list(ok = FALSE, msg = o$msg))
    if (is.null(w) || !(w %in% names(o$data)))
      return(list(ok = FALSE, msg = paste0("Kolom '", w, "' tidak ada pada data observasi.")))
    fk <- if (identical(input$obs_unit, "ton")) 1 else 10
    d <- data.frame(Tahun = o$data$Tahun, Asli = o$data[[w]])
    d <- d[is.finite(d$Asli), , drop = FALSE]
    d$Obs <- d$Asli / fk
    list(ok = TRUE, data = d[order(d$Tahun), , drop = FALSE], sumber = o$sumber, satuan_asli = if (fk == 1) "ton/ha" else "kuintal/ha")
  })
  observeEvent(list(obs_all(), input$wilayah), {
    o <- obs_wil(); if (!o$ok) return()
    th <- o$data$Tahun; n <- length(th); nk <- max(1, ceiling(0.6 * n))
    updateSelectizeInput(session, "kal_thn", choices = th, selected = th[seq_len(nk)])
    updateSelectizeInput(session, "val_thn", choices = th, selected = if (n > nk) th[(nk + 1):n] else character(0))
  })
  output$info_obs <- renderUI({
    o <- obs_wil()
    if (!o$ok) return(tags$div(class = "galat", o$msg))
    tags$p(style = "color:#555;font-size:12px",
           sprintf("Sumber: %s. %d tahun (%d sampai %d). Rerata %.1f ton/ha.", o$sumber, nrow(o$data), min(o$data$Tahun), max(o$data$Tahun), mean(o$data$Obs)))
  })
  output$tbl_obs <- renderTable({
    o <- obs_wil(); validate(need(o$ok, o$msg))
    d <- data.frame(Tahun = as.integer(o$data$Tahun), Asli = o$data$Asli, Obs = o$data$Obs)
    names(d) <- c("Tahun", paste0("Data asli (", o$satuan_asli, ")"), "Produktivitas (ton/ha)")
    d
  }, digits = 2, striped = TRUE, spacing = "s")
  output$info_tahun <- renderUI({
    cu <- cuaca(); k <- as_thn(input$kal_thn); v <- as_thn(input$val_thn)
    md <- input$kal_md; off <- as.integer(input$kal_offset %||% 0)
    if (is.null(md) || is.na(md)) return(NULL)
    pesan <- character(0)
    if (length(intersect(k, v))) pesan <- c(pesan, paste0("Tahun ", paste(intersect(k, v), collapse = ", "), " dipakai untuk kalibrasi dan validasi sekaligus (validasi tidak independen)."))
    if (cu$ok) {
      thn <- sort(unique(c(k, v)))
      bad <- thn[vapply(thn, function(y) { t <- tgl_tanam_tahun(y + off, md); t < min(cu$data$tgl) || t > max(cu$data$tgl) }, TRUE)]
      pesan <- c(pesan, sprintf("Data cuaca: %s s/d %s.", format(min(cu$data$tgl)), format(max(cu$data$tgl))))
      if (length(bad)) pesan <- c(pesan, paste0("Tanggal tanam di luar data cuaca untuk tahun: ", paste(bad, collapse = ", "), "."))
    } else pesan <- c(pesan, cu$msg)
    pesan <- c(pesan, "Tiap tahun disimulasikan satu musim tanam penuh sampai GDD panen tercapai; data cuaca harus mencakup tanggal tanam sampai panen.")
    tags$p(style = "color:#555;font-size:12px", paste(pesan, collapse = " "))
  })
  
  # --- batas parameter kalibrasi ---
  output$kal_batas <- renderUI({
    kode <- input$kal_par
    if (!length(kode)) return(tags$small("Pilih minimal satu parameter."))
    p <- isolate(param_dari_input(input))
    tags$table(class = "tbl-partisi", style = "width:100%",
               tags$tr(tags$th("Parameter"), tags$th("Batas bawah"), tags$th("Batas atas"), tags$th("Nilai awal")),
               lapply(kode, function(k) {
                 d <- kal_def[kal_def$kode == k, ]
                 lo <- isolate(input[[paste0("kb_lo_", k)]]); if (is.null(lo) || is.na(lo)) lo <- d$lo
                 hi <- isolate(input[[paste0("kb_hi_", k)]]); if (is.null(hi) || is.na(hi)) hi <- d$hi
                 tags$tr(tags$td(style = "text-align:left", d$label),
                         tags$td(numericInput(paste0("kb_lo_", k), NULL, value = lo, step = d$step, width = "100px")),
                         tags$td(numericInput(paste0("kb_hi_", k), NULL, value = hi, step = d$step, width = "100px")),
                         tags$td(format(signif(nilai_awal(p, k), 4))))
               }))
  })
  
  isi_vp <- function(p) for (k in kal_def$kode) updateNumericInput(session, paste0("vp_", k), value = unname(nilai_awal(p, k)))
  observeEvent(input$wilayah, {
    kal$hasil <- NULL
    isi_vp(param_wilayah[[input$wilayah]])
  }, ignoreInit = TRUE)
  
  # --- jalankan kalibrasi ---
  observeEvent(input$run_kal, {
    cu <- cuaca(); o <- obs_wil()
    if (!cu$ok) { showNotification(cu$msg, type = "error"); return() }
    if (!o$ok) { showNotification(o$msg, type = "error"); return() }
    kthn <- as_thn(input$kal_thn); vthn <- as_thn(input$val_thn); kode <- input$kal_par
    oc <- o$data[o$data$Tahun %in% kthn, , drop = FALSE]
    if (!nrow(oc)) { showNotification("Pilih minimal satu tahun kalibrasi yang ada pada data observasi.", type = "error"); return() }
    if (!length(kode)) { showNotification("Pilih minimal satu parameter untuk dikalibrasi.", type = "error"); return() }
    lo <- vapply(kode, function(k) { v <- input[[paste0("kb_lo_", k)]]; if (is.null(v) || is.na(v)) kal_def$lo[match(k, kal_def$kode)] else v }, 0)
    hi <- vapply(kode, function(k) { v <- input[[paste0("kb_hi_", k)]]; if (is.null(v) || is.na(v)) kal_def$hi[match(k, kal_def$kode)] else v }, 0)
    if (any(lo >= hi)) { showNotification("Batas bawah harus lebih kecil daripada batas atas.", type = "error"); return() }
    p0 <- param_dari_input(input)
    if (anyNA(unlist(p0[setdiff(names(p0), "tgl_tanam")]))) { showNotification("Parameter pada sidebar belum lengkap.", type = "error"); return() }
    md <- input$kal_md; offset <- as.integer(input$kal_offset)
    if (is.null(md) || is.na(md)) { showNotification("Isi tanggal tanam.", type = "error"); return() }
    neval <- max(50, round(input$kal_neval %||% 300))
    if (length(kode) >= nrow(oc))
      showNotification(sprintf("Peringatan: %d parameter untuk %d tahun kalibrasi, risiko overfitting tinggi. Kurangi parameter atau tambah tahun kalibrasi.", length(kode), nrow(oc)),
                       type = "warning", duration = 12)
    set.seed(123)
    res <- tryCatch(
      withProgress(message = "Kalibrasi model", value = 0,
                   kalibrasi_model(p0, cu$data, oc, kode, lo, hi, md, offset, input$kal_tujuan, neval, tick = function() incProgress(1 / neval))),
      error = function(e) e)
    if (inherits(res, "error")) { showNotification(conditionMessage(res), type = "error", duration = NULL); return() }
    p_kal <- terapkan_par(p0, kode, res$nilai)
    kal$hasil <- list(terkalibrasi = TRUE, wilayah = input$wilayah, p0 = p0, p = p_kal, kode = kode, lo = lo, hi = hi,
                      nilai = res$nilai, nilai0 = unname(nilai_awal(p0, kode)), res = res, tujuan = input$kal_tujuan,
                      kthn = kthn, md = md, offset = offset)
    kal$versi <- kal$versi + 1
    isi_vp(p_kal)
    showNotification("Kalibrasi selesai. Parameter validasi diisi dengan hasil kalibrasi; lihat tab Validasi.", type = "message")
  })
  observeEvent(input$terapkan_kal, {
    h <- kal$hasil
    if (is.null(h)) { showNotification("Belum ada hasil kalibrasi atau parameter dasar.", type = "error"); return() }
    isi_input(default_input(h$p), dengan_tanggal = FALSE)
    showNotification("Parameter hasil kalibrasi diterapkan ke sidebar. Klik Jalankan simulasi untuk melihat hasilnya di tab lain.", type = "message")
  })
  
  # --- evaluasi hasil kalibrasi (sebelum vs sesudah) ---
  gabung_tahun <- function(h) sort(unique(c(h$kthn, as_thn(input$val_thn))))
  ev_kal <- reactive({
    h <- kal$hasil; req(h, isTRUE(h$terkalibrasi))
    cu <- cuaca(); o <- obs_wil(); validate(need(cu$ok, cu$msg), need(o$ok, o$msg))
    thn <- gabung_tahun(h)
    list(awal = evaluasi_tahun(h$p0, cu$data, o$data, thn, h$md, h$offset),
         akhir = evaluasi_tahun(h$p, cu$data, o$data, thn, h$md, h$offset), h = h)
  })
  plot_tahun <- function(o, kthn, vthn, seri, judul) {
    xs <- sort(unique(c(kthn, vthn))); validate(need(length(xs) > 0, "Pilih tahun kalibrasi/validasi."))
    ob <- o$Obs[o$Tahun %in% xs]
    yl <- c(0, max(c(ob, unlist(lapply(seri, function(s) s$ev$Sim))), na.rm = TRUE) * 1.2)
    par(mar = c(4.2, 4.4, 2.6, 1), las = 1, cex.main = 1.05)
    plot(NA, xlim = range(xs) + c(-0.6, 0.6), ylim = yl, xaxt = "n", xlab = "Tahun", ylab = "Umbi basah (ton/ha)", main = judul)
    for (y in xs) rect(y - .5, 0, y + .5, yl[2], border = NA,
                       col = if (y %in% kthn && !(y %in% vthn)) "#e8f1fa" else if (y %in% vthn && !(y %in% kthn)) "#fdf0dc" else "#ececec")
    axis(1, at = xs); grid(nx = NA)
    for (s in seri) lines(s$ev$Tahun, s$ev$Sim, type = "b", pch = s$pch, lwd = 2, lty = 2, col = s$col)
    od <- o[o$Tahun %in% xs, ]; lines(od$Tahun, od$Obs, type = "b", pch = 16, lwd = 2.5, col = "black")
    legend("topright", legend = c("Observasi", vapply(seri, function(s) s$label, "")), col = c("black", vapply(seri, function(s) s$col, "")),
           pch = c(16, vapply(seri, function(s) s$pch, 1)), lty = c(1, rep(2, length(seri))), lwd = 2, bty = "n", cex = .8)
    mtext("latar biru = tahun kalibrasi, oranye = tahun validasi", side = 3, line = 0.1, cex = .7, col = "grey40")
  }
  output$p_kal_tahun <- renderPlot({
    e <- ev_kal(); o <- obs_wil()$data
    plot_tahun(o, e$h$kthn, as_thn(input$val_thn),
               list(list(label = "Sebelum kalibrasi", ev = e$awal, col = "#c0392b", pch = 1),
                    list(label = "Sesudah kalibrasi", ev = e$akhir, col = "#2e7d32", pch = 17)), "Umbi basah per tahun: sebelum vs sesudah kalibrasi")
  })
  output$p_kal_konv <- renderPlot({
    h <- kal$hasil; validate(need(!is.null(h) && isTRUE(h$terkalibrasi), "Belum ada hasil kalibrasi."))
    par(mar = c(4.2, 4.4, 2.6, 1), las = 1, cex.main = 1.05)
    r <- h$res$riwayat; r[r >= 1e6] <- NA
    plot(seq_along(r), r, type = "l", lwd = 2, col = "#4682b4", xlab = "Evaluasi model ke-", ylab = paste(h$tujuan, "terbaik sejauh ini"),
         main = "Konvergensi kalibrasi"); grid()
  })
  output$info_kal <- renderUI({
    h <- kal$hasil
    if (is.null(h) || !isTRUE(h$terkalibrasi))
      return(tags$p(style = "color:#555;font-size:12px", "Belum ada hasil kalibrasi. Atur tahun, parameter dan batas, lalu klik Jalankan kalibrasi (sekitar 15 sampai 60 detik)."))
    r <- h$res; sat <- if (h$tujuan == "MAPE") "%" else "ton/ha"
    tags$p(style = "color:#555;font-size:12px",
           sprintf("Wilayah %s. Fungsi tujuan %s pada tahun kalibrasi (%s): %.2f %s sebelum, %.2f %s sesudah kalibrasi (%d evaluasi model). Parameter yang dikalibrasi memakai nilai awal dari sidebar saat kalibrasi dijalankan.",
                   h$wilayah, h$tujuan, paste(h$kthn, collapse = ", "), r$objektif_awal, sat, r$objektif, sat, r$n_eval))
  })
  output$tbl_kal_par <- renderTable({
    h <- kal$hasil; validate(need(!is.null(h) && isTRUE(h$terkalibrasi), "Belum ada hasil kalibrasi."))
    do.call(rbind, lapply(seq_along(h$kode), function(j) {
      k <- h$kode[j]; pos <- (h$nilai[j] - h$lo[j]) / (h$hi[j] - h$lo[j])
      data.frame(Parameter = kal_def$label[kal_def$kode == k], `Batas bawah` = h$lo[j], `Batas atas` = h$hi[j],
                 `Nilai awal` = h$nilai0[j], `Nilai kalibrasi` = h$nilai[j], `Nilai efektif` = teks_efektif(h$p, k),
                 Status = if (pos <= 0.01) "di batas bawah" else if (pos >= 0.99) "di batas atas" else "di dalam rentang", check.names = FALSE)
    }))
  }, digits = 4, striped = TRUE, spacing = "s")
  tabel_ev <- function(ev, ev2 = NULL, kthn, vthn) {
    d <- ev
    d$Peran <- ifelse(d$Tahun %in% kthn & d$Tahun %in% vthn, "Kalibrasi+Validasi", ifelse(d$Tahun %in% kthn, "Kalibrasi", "Validasi"))
    d$`Galat (ton/ha)` <- d$Sim - d$Obs; d$`Galat (%)` <- 100 * (d$Sim - d$Obs) / d$Obs
    out <- data.frame(Tahun = as.integer(d$Tahun), Peran = d$Peran, Tanam = d$Tanam, Panen = d$Panen, HST = d$HST, `Obs (t/ha)` = d$Obs,
                      `Sim (t/ha)` = d$Sim, `Galat (t/ha)` = d$`Galat (ton/ha)`, `Galat (%)` = d$`Galat (%)`, check.names = FALSE)
    if (!is.null(ev2)) {
      m <- match(d$Tahun, ev2$Tahun)
      out$`Sim disetel (t/ha)` <- ev2$Sim[m]; out$`Galat disetel (%)` <- 100 * (ev2$Sim[m] - d$Obs) / d$Obs
    }
    cat <- d$Catatan; if (!is.null(ev2)) { c2 <- ev2$Catatan[match(d$Tahun, ev2$Tahun)]; cat <- ifelse(nzchar(cat), cat, ifelse(is.na(c2), "", c2)) }
    out$Catatan <- cat
    out
  }
  output$tbl_kal_ev <- renderTable({
    e <- ev_kal(); tabel_ev(e$akhir, NULL, e$h$kthn, as_thn(input$val_thn))
  }, digits = 2, striped = TRUE, spacing = "s")
  
  # --- validasi ---
  observeEvent(input$reset_val, {
    h <- kal$hasil
    if (is.null(h)) { showNotification("Belum ada parameter dasar.", type = "error"); return() }
    isi_vp(h$p); showNotification("Parameter validasi dikembalikan ke hasil kalibrasi (atau parameter dasar).", type = "message")
  })
  observeEvent(input$pakai_sidebar, {
    p <- param_dari_input(input)
    if (anyNA(unlist(p[setdiff(names(p), "tgl_tanam")]))) { showNotification("Parameter pada sidebar belum lengkap.", type = "error"); return() }
    md <- input$kal_md
    if (is.null(md) || is.na(md)) { showNotification("Isi tanggal tanam pada tab Data dan tahun.", type = "error"); return() }
    kal$hasil <- list(terkalibrasi = FALSE, wilayah = input$wilayah, p0 = p, p = p, kode = character(0),
                      kthn = as_thn(input$kal_thn), md = md, offset = as.integer(input$kal_offset))
    kal$versi <- kal$versi + 1
    isi_vp(p)
    showNotification("Parameter sidebar dipakai sebagai dasar validasi.", type = "message")
  })
  output$info_val <- renderUI({
    h <- kal$hasil
    if (is.null(h)) return(tags$div(class = "galat", "Belum ada parameter dasar. Jalankan kalibrasi di tab 2, atau klik 'Pakai parameter sidebar sebagai dasar'."))
    tags$p(style = "color:#555;font-size:12px",
           if (isTRUE(h$terkalibrasi)) sprintf("Dasar validasi: parameter hasil kalibrasi (%s) pada tahun kalibrasi %s.", h$wilayah, paste(h$kthn, collapse = ", "))
           else sprintf("Dasar validasi: parameter sidebar (belum dikalibrasi), wilayah %s.", h$wilayah),
           sprintf(" Tanggal tanam tiap tahun: %s; tahun tanam = tahun data %s.", format(h$md, "%d %B"), if (h$offset == 0) "" else "- 1"))
  })
  ev_base <- reactive({
    h <- kal$hasil; req(h)
    cu <- cuaca(); o <- obs_wil(); validate(need(cu$ok, cu$msg), need(o$ok, o$msg))
    evaluasi_tahun(h$p, cu$data, o$data, gabung_tahun(h), h$md, h$offset)
  })
  tweak <- reactiveVal(NULL)        # hasil validasi dengan parameter yang disetel manual
  observeEvent(input$run_val, {
    h <- kal$hasil
    if (is.null(h)) { showNotification("Belum ada parameter dasar. Jalankan kalibrasi dulu.", type = "error"); return() }
    cu <- cuaca(); o <- obs_wil()
    if (!cu$ok || !o$ok) { showNotification(if (!cu$ok) cu$msg else o$msg, type = "error"); return() }
    vals <- vapply(kal_def$kode, function(k) { v <- input[[paste0("vp_", k)]]; if (is.null(v) || length(v) != 1) NA_real_ else v }, 0)
    pv <- terapkan_par(h$p, kal_def$kode, vals)
    tweak(list(ev = evaluasi_tahun(pv, cu$data, o$data, gabung_tahun(h), h$md, h$offset), p = pv))
  })
  observeEvent(list(kal$versi, input$val_thn, input$wilayah, input$obs_unit), tweak(NULL), ignoreNULL = FALSE, ignoreInit = TRUE)
  tabel_metrik <- function(lst, kthn, vthn) {
    grp <- list(Kalibrasi = kthn, Validasi = vthn, `Semua tahun` = union(kthn, vthn))
    do.call(rbind, lapply(names(lst), function(nm) do.call(rbind, lapply(names(grp), function(g) {
      ev <- lst[[nm]]; if (is.null(ev)) return(NULL)
      ev <- ev[ev$Tahun %in% grp[[g]], , drop = FALSE]; if (!nrow(ev)) return(NULL)
      m <- metrik(ev$Obs, ev$Sim)
      data.frame(Parameter = nm, Periode = g, n = m$n, `RMSE (t/ha)` = m$RMSE, `RRMSE (%)` = m$RRMSE, `MAE (t/ha)` = m$MAE,
                 `MAPE (%)` = m$MAPE, `Bias (t/ha)` = m$Bias, `R2` = m$R2, NSE = m$NSE, `d (Willmott)` = m$d,
                 Penilaian = kategori_akurasi(m$MAPE, m$RRMSE), check.names = FALSE)
    }))))
  }
  daftar_ev <- function() {
    b <- ev_base(); tw <- tweak()
    lst <- list(`Hasil kalibrasi (awal)` = b)
    if (!is.null(tw) && !is.null(tw$ev)) lst[["Disetel manual"]] <- tw$ev
    if (!isTRUE(kal$hasil$terkalibrasi)) names(lst)[1] <- "Parameter sidebar (awal)"
    lst
  }
  output$tbl_val_metrik <- renderTable({
    h <- kal$hasil; validate(need(!is.null(h), "Belum ada parameter dasar."))
    tabel_metrik(daftar_ev(), h$kthn, as_thn(input$val_thn))
  }, digits = 2, striped = TRUE, spacing = "s", na = "-")
  output$cat_val <- renderUI({
    h <- kal$hasil; if (is.null(h)) return(NULL)
    tags$div(style = "color:#555;font-size:12px",
             tags$p("RMSE, MAE, Bias dalam ton basah/ha; RRMSE = RMSE / rerata observasi; MAPE = rerata |galat| / observasi; Bias > 0 berarti model melebihkan. ",
                    "R2, NSE dan d hanya dihitung bila n >= 3 tahun. Penilaian kasar: 'Baik' bila MAPE < 20% dan RRMSE < 20%; 'Cukup' bila MAPE < 50% dan RRMSE < 30%."),
             tags$p("Dengan jumlah tahun yang sedikit, angka akurasi sangat peka terhadap satu tahun saja, jadi anggap sebagai indikasi, bukan bukti validitas mutlak. ",
                    "Baris 'Disetel manual' tidak independen karena parameternya disetel mengacu pada data validasi; yang mencerminkan kemampuan prediksi adalah baris hasil kalibrasi (awal)."))
  })
  output$p_val_tahun <- renderPlot({
    h <- kal$hasil; validate(need(!is.null(h), "Belum ada parameter dasar.")); o <- obs_wil(); validate(need(o$ok, o$msg))
    tw <- tweak()
    seri <- list(list(label = if (isTRUE(h$terkalibrasi)) "Hasil kalibrasi" else "Parameter sidebar", ev = ev_base(), col = "#2e7d32", pch = 17))
    if (!is.null(tw) && !is.null(tw$ev)) seri[[2]] <- list(label = "Disetel manual", ev = tw$ev, col = "#e08a00", pch = 15)
    plot_tahun(o$data, h$kthn, as_thn(input$val_thn), seri, "Observasi vs simulasi per tahun")
  })
  output$p_val_scatter <- renderPlot({
    h <- kal$hasil; validate(need(!is.null(h), "Belum ada parameter dasar."))
    b <- ev_base(); tw <- tweak(); vthn <- as_thn(input$val_thn)
    par(mar = c(4.2, 4.4, 2.6, 1), las = 1, cex.main = 1.05)
    rg <- range(c(0, b$Obs, b$Sim, if (!is.null(tw$ev)) tw$ev$Sim), na.rm = TRUE) * c(1, 1.1)
    plot(NA, xlim = rg, ylim = rg, xlab = "Observasi (ton/ha)", ylab = "Simulasi (ton/ha)", main = "Simulasi vs observasi (garis 1:1)")
    abline(0, 1, lty = 2, col = "grey40"); grid()
    pt <- function(ev, pch) { cl <- ifelse(ev$Tahun %in% vthn, "#e08a00", "#4682b4"); points(ev$Obs, ev$Sim, pch = pch, col = cl, cex = 1.6, lwd = 2)
    text(ev$Obs, ev$Sim, ev$Tahun, pos = 3, cex = .7, col = "grey30") }
    pt(b, 17); if (!is.null(tw$ev)) pt(tw$ev, 15)
    legend("topleft", legend = c("Tahun kalibrasi", "Tahun validasi", "Hasil kalibrasi", "Disetel manual"),
           col = c("#4682b4", "#e08a00", "grey30", "grey30"), pch = c(16, 16, 17, 15), bty = "n", cex = .8)
  })
  output$tbl_val_ev <- renderTable({
    h <- kal$hasil; validate(need(!is.null(h), "Belum ada parameter dasar."))
    tw <- tweak()
    tabel_ev(ev_base(), if (!is.null(tw)) tw$ev else NULL, h$kthn, as_thn(input$val_thn))
  }, digits = 2, striped = TRUE, spacing = "s", na = "-")
  
}

`%||%` <- function(a, b) if (is.null(a) || is.na(a)) b else a

shinyApp(ui, server)