"""Definisi field formulir, validasi input, dan catatan bisnis untuk aplikasi prediksi churn."""

YES_NO = [("Yes", "Ya"), ("No", "Tidak")]
INTERNET_SERVICES = ["OnlineSecurity", "OnlineBackup", "DeviceProtection",
                     "TechSupport", "StreamingTV", "StreamingMovies"]


def _opts(pairs):
    return [{"value": v, "label": l} for v, l in pairs]


FIELDS = [
    # ---- Demografi ----
    dict(name="gender", label="Jenis kelamin", group="Demografi", type="select", default="Female",
         options=_opts([("Female", "Perempuan"), ("Male", "Laki-laki")])),
    dict(name="SeniorCitizen", label="Pelanggan lansia (senior citizen)", group="Demografi", type="select",
         default=0, options=_opts([(0, "Bukan"), (1, "Ya")])),
    dict(name="Partner", label="Memiliki pasangan", group="Demografi", type="select", default="No",
         options=_opts(YES_NO)),
    dict(name="Dependents", label="Memiliki tanggungan", group="Demografi", type="select", default="No",
         options=_opts(YES_NO)),
    # ---- Layanan ----
    dict(name="PhoneService", label="Layanan telepon", group="Layanan", type="select", default="Yes",
         options=_opts(YES_NO)),
    dict(name="MultipleLines", label="Banyak saluran telepon", group="Layanan", type="select", default="No",
         options=_opts(YES_NO), needs="PhoneService"),
    dict(name="InternetService", label="Layanan internet", group="Layanan", type="select", default="Fiber optic",
         options=_opts([("DSL", "DSL"), ("Fiber optic", "Fiber optic"), ("No", "Tidak berlangganan")])),
    dict(name="OnlineSecurity", label="Keamanan online", group="Layanan", type="select", default="No",
         options=_opts(YES_NO), needs="InternetService"),
    dict(name="OnlineBackup", label="Backup online", group="Layanan", type="select", default="No",
         options=_opts(YES_NO), needs="InternetService"),
    dict(name="DeviceProtection", label="Proteksi perangkat", group="Layanan", type="select", default="No",
         options=_opts(YES_NO), needs="InternetService"),
    dict(name="TechSupport", label="Dukungan teknis", group="Layanan", type="select", default="No",
         options=_opts(YES_NO), needs="InternetService"),
    dict(name="StreamingTV", label="Streaming TV", group="Layanan", type="select", default="No",
         options=_opts(YES_NO), needs="InternetService"),
    dict(name="StreamingMovies", label="Streaming film", group="Layanan", type="select", default="No",
         options=_opts(YES_NO), needs="InternetService"),
    # ---- Akun ----
    dict(name="tenure", label="Lama berlangganan (bulan)", group="Akun dan Tagihan", type="number",
         default=3, min=0, max=72, step=1),
    dict(name="Contract", label="Jenis kontrak", group="Akun dan Tagihan", type="select", default="Month-to-month",
         options=_opts([("Month-to-month", "Bulanan"), ("One year", "1 tahun"), ("Two year", "2 tahun")])),
    dict(name="PaperlessBilling", label="Tagihan tanpa kertas", group="Akun dan Tagihan", type="select",
         default="Yes", options=_opts(YES_NO)),
    dict(name="PaymentMethod", label="Metode pembayaran", group="Akun dan Tagihan", type="select",
         default="Electronic check",
         options=_opts([("Electronic check", "Electronic check"), ("Mailed check", "Mailed check"),
                        ("Bank transfer (automatic)", "Transfer bank (otomatis)"),
                        ("Credit card (automatic)", "Kartu kredit (otomatis)")])),
    dict(name="MonthlyCharges", label="Tagihan bulanan (Rp)", group="Akun dan Tagihan", type="number",
         default=89.5, min=0, max=300, step=0.05),
    dict(name="TotalCharges", label="Total tagihan (Rp)", group="Akun dan Tagihan", type="number",
         default=268.5, min=0, max=20000, step=0.05),
]
FEATURE_ORDER = [f["name"] for f in FIELDS]


def validate(payload):
    """Kembalikan (data_bersih, daftar_error). Nilai dinormalkan seperti saat training."""
    errors, clean = [], {}
    if not isinstance(payload, dict):
        return None, ["Body request harus berupa JSON object."]

    for f in FIELDS:
        name, raw = f["name"], payload.get(f["name"])
        if raw is None or raw == "":
            if name == "TotalCharges":           # opsional: estimasi tenure x tagihan bulanan
                continue
            errors.append(f"Field '{name}' wajib diisi.")
            continue
        if f["type"] == "number":
            try:
                val = float(raw)
            except (TypeError, ValueError):
                errors.append(f"Field '{name}' harus berupa angka.")
                continue
            if not (f["min"] <= val <= f["max"]):
                errors.append(f"Field '{name}' harus di antara {f['min']} dan {f['max']}.")
                continue
            clean[name] = int(val) if name == "tenure" else val
        else:
            allowed = {str(o["value"]): o["value"] for o in f["options"]}
            if name in INTERNET_SERVICES + ["MultipleLines"] and str(raw) in ("No internet service", "No phone service"):
                raw = "No"
            if str(raw) not in allowed:
                errors.append(f"Nilai '{raw}' tidak valid untuk '{name}'.")
                continue
            clean[name] = allowed[str(raw)]
    if errors:
        return None, errors

    if "TotalCharges" not in clean:
        clean["TotalCharges"] = round(clean["tenure"] * clean["MonthlyCharges"], 2)
    # Konsistensi dengan preprocessing training ("No internet service" / "No phone service" -> "No")
    if clean["InternetService"] == "No":
        for k in INTERNET_SERVICES:
            clean[k] = "No"
    if clean["PhoneService"] == "No":
        clean["MultipleLines"] = "No"
    return clean, []


def risk_level(prob):
    if prob < 0.30:
        return "Rendah"
    if prob < 0.50:
        return "Sedang"
    if prob < 0.70:
        return "Tinggi"
    return "Sangat tinggi"


def business_notes(d):
    """Catatan sederhana berbasis aturan (bukan penjelasan model) untuk tim retensi."""
    notes = []
    if d["Contract"] == "Month-to-month":
        notes.append("Kontrak bulanan: tawarkan kontrak 1 atau 2 tahun dengan diskon.")
    if d["tenure"] < 12:
        notes.append("Pelanggan baru (kurang dari 12 bulan): berikan program onboarding dan pantau lebih dekat.")
    if d["InternetService"] == "Fiber optic" and d["TechSupport"] == "No":
        notes.append("Fiber optic tanpa dukungan teknis: tawarkan paket dukungan teknis.")
    if d["InternetService"] != "No" and d["OnlineSecurity"] == "No":
        notes.append("Belum memakai keamanan online: tawarkan paket keamanan.")
    if d["PaymentMethod"] == "Electronic check":
        notes.append("Membayar dengan electronic check: dorong pindah ke pembayaran otomatis.")
    if d["MonthlyCharges"] > 80:
        notes.append("Tagihan bulanan tinggi: tinjau paket yang lebih sesuai kebutuhan.")
    return notes
