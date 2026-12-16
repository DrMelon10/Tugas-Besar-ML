const { createApp } = Vue;
const INTERNET_FIELDS = ['OnlineSecurity', 'OnlineBackup', 'DeviceProtection', 'TechSupport', 'StreamingTV', 'StreamingMovies'];

const EXAMPLES = {
  high: { gender: 'Female', SeniorCitizen: 0, Partner: 'No', Dependents: 'No', PhoneService: 'Yes', MultipleLines: 'No',
          InternetService: 'Fiber optic', OnlineSecurity: 'No', OnlineBackup: 'No', DeviceProtection: 'No', TechSupport: 'No',
          StreamingTV: 'Yes', StreamingMovies: 'Yes', tenure: 3, Contract: 'Month-to-month', PaperlessBilling: 'Yes',
          PaymentMethod: 'Electronic check', MonthlyCharges: 89.5 },
  low:  { gender: 'Male', SeniorCitizen: 0, Partner: 'Yes', Dependents: 'Yes', PhoneService: 'Yes', MultipleLines: 'Yes',
          InternetService: 'DSL', OnlineSecurity: 'Yes', OnlineBackup: 'Yes', DeviceProtection: 'Yes', TechSupport: 'Yes',
          StreamingTV: 'No', StreamingMovies: 'No', tenure: 60, Contract: 'Two year', PaperlessBilling: 'No',
          PaymentMethod: 'Bank transfer (automatic)', MonthlyCharges: 65.2 },
};

createApp({
  data() {
    return { fields: [], form: {}, totalTouched: false, loading: false, ready: false,
             result: null, errors: [], loadError: '', info: null };
  },
  computed: {
    groups() {
      const map = {};
      this.fields.forEach(f => { (map[f.group] = map[f.group] || []).push(f); });
      return Object.keys(map).map(name => ({ name, items: map[name] }));
    },
  },
  watch: {
    'form.tenure': 'syncTotal',
    'form.MonthlyCharges': 'syncTotal',
    'form.InternetService'(v) { if (v === 'No') INTERNET_FIELDS.forEach(k => { this.form[k] = 'No'; }); },
    'form.PhoneService'(v) { if (v === 'No') this.form.MultipleLines = 'No'; },
  },
  methods: {
    pct(x) { return (x * 100).toFixed(1) + '%'; },
    defaults() {
      const d = {};
      this.fields.forEach(f => { d[f.name] = f.default; });
      return d;
    },
    isDisabled(f) {
      return (f.needs === 'InternetService' && this.form.InternetService === 'No') ||
             (f.needs === 'PhoneService' && this.form.PhoneService === 'No');
    },
    syncTotal() {
      if (this.totalTouched) return;
      const t = Number(this.form.tenure), m = Number(this.form.MonthlyCharges);
      if (!isNaN(t) && !isNaN(m)) this.form.TotalCharges = Math.round(t * m * 100) / 100;
    },
    fillExample(kind) {
      this.totalTouched = false;
      this.form = Object.assign(this.defaults(), EXAMPLES[kind]);
      this.syncTotal();
      this.result = null; this.errors = [];
    },
    reset() {
      this.totalTouched = false;
      this.form = this.defaults();
      this.result = null; this.errors = [];
    },
    async load() {
      try {
        const [s, i] = await Promise.all([fetch('/api/schema'), fetch('/api/model-info')]);
        this.fields = (await s.json()).fields;
        this.info = await i.json();
        this.form = this.defaults();
        this.ready = true;
      } catch (e) {
        this.loadError = 'Gagal memuat data dari server. Pastikan aplikasi Flask sedang berjalan.';
      }
    },
    async predict() {
      this.loading = true; this.errors = []; this.result = null;
      try {
        const r = await fetch('/api/predict', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                                body: JSON.stringify(this.form) });
        const data = await r.json();
        if (!r.ok) this.errors = data.errors || ['Terjadi kesalahan pada server.'];
        else this.result = data;
      } catch (e) {
        this.errors = ['Tidak dapat menghubungi server.'];
      } finally {
        this.loading = false;
      }
    },
  },
  mounted() { this.load(); },
}).mount('#app');
