# Prediksi Customer Churn Telekomunikasi

Aplikasi web untuk **Tugas Besar Machine Learning Part 3**. Pengguna mengisi data pelanggan pada formulir, lalu
aplikasi menampilkan probabilitas churn, tingkat risiko, dan catatan untuk tim retensi.

- **Model**: Random Forest hasil tuning (notebook Part 2), dataset *Telco Customer Churn* (Kaggle)
- **Backend**: Flask (API `/api/predict`) | **Frontend**: Vue 3 (file lokal, tanpa internet) | **ML**: scikit-learn

## Struktur proyek
```
app.py              Backend Flask + endpoint API
schema.py           Definisi field formulir, validasi input, catatan bisnis
train_model.py      Melatih ulang model dari CSV (pipeline sama dengan notebook)
model/              churn_model.pkl (model) dan metrics.json (metrik untuk tampilan)
data/               Dataset Telco Customer Churn
static/             Antarmuka: index.html, style.css, app.js, vendor/vue.global.prod.js
tests/              Uji API
```

## Menjalankan
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python app.py
```
Buka http://127.0.0.1:5000

Jika file model tidak bisa dimuat (misalnya beda versi scikit-learn), aplikasi otomatis melatih ulang model dari
`data/` saat pertama kali dijalankan.

## Memakai model hasil download dari Google Colab
Jalankan sel "Menyimpan Model" di notebook Part 3, lalu salin dua file yang terunduh ke folder `model/`
(timpa file lama): `churn_model.pkl` dan `metrics.json`. Model scikit-learn disimpan dalam format `.pkl`
(joblib); format `.pth` hanya dipakai oleh PyTorch.

## API
`POST /api/predict` (JSON berisi 18 field pelanggan; `TotalCharges` opsional)
```bash
curl -X POST http://127.0.0.1:5000/api/predict -H "Content-Type: application/json" -d '{
  "gender":"Female","SeniorCitizen":0,"Partner":"No","Dependents":"No","PhoneService":"Yes","MultipleLines":"No",
  "InternetService":"Fiber optic","OnlineSecurity":"No","OnlineBackup":"No","DeviceProtection":"No",
  "TechSupport":"No","StreamingTV":"Yes","StreamingMovies":"Yes","tenure":3,"Contract":"Month-to-month",
  "PaperlessBilling":"Yes","PaymentMethod":"Electronic check","MonthlyCharges":89.5}'
```
Endpoint lain: `GET /api/schema` (daftar field) dan `GET /api/model-info` (metrik model).

## Pengujian
```bash
python -m unittest discover -s tests
```

## Melatih ulang model
```bash
python train_model.py          # parameter terbaik dari Colab
python train_model.py --tune   # ulangi RandomizedSearchCV
```

## Upload ke GitHub
```bash
git init
git add .
git commit -m "Aplikasi prediksi customer churn"
git branch -M main
git remote add origin https://github.com/<username>/<nama-repo>.git
git push -u origin main
```
