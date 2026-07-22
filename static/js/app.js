/* ═══════════════════════════════════════════════════════════
   HomeVal India — app.js
   Handles: predict, EMI calc, city trends, report
═══════════════════════════════════════════════════════════ */

// ── State ─────────────────────────────────────────────────────
let lastResult    = null;
let predictTimer  = null;
let currentBHK    = 2;
let trendWin      = 12;
let emiDonutInst  = null;
let emiAmortInst  = null;
let trendInst     = null;
let cityCompInst  = null;
let yoyInst       = null;
let yieldInst     = null;

// ── Helpers ───────────────────────────────────────────────────
function gv(id)  { return document.getElementById(id).value; }
function gc(id)  { return document.getElementById(id).checked ? 1 : 0; }

function fmtINR(n) {
  if (!n && n !== 0) return '—';
  if (n >= 1e7)  return '₹' + (n / 1e7).toFixed(2) + ' Cr';
  if (n >= 1e5)  return '₹' + (n / 1e5).toFixed(1) + ' L';
  return '₹' + Math.round(n).toLocaleString('en-IN');
}

function fmtINRShort(n) {
  if (n >= 1e7) return (n / 1e7).toFixed(1) + 'Cr';
  if (n >= 1e5) return (n / 1e5).toFixed(0) + 'L';
  return Math.round(n).toLocaleString('en-IN');
}

// ── Tab Switching ─────────────────────────────────────────────
function showTab(id) {
  document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + id).classList.add('active');
  document.querySelector(`[data-tab="${id}"]`)?.classList.add('active');
  if (id === 'emi')     { updateEMIDP(); calcEMI(); }
  if (id === 'trends')  { renderTrends(trendWin); buildCityTable(); }
  if (id === 'report')  { buildReport(); }
}

// ── BHK Selector ─────────────────────────────────────────────
function setBHK(val) {
  currentBHK = val;
  document.querySelectorAll('.bhk-btn').forEach(b => {
    b.classList.toggle('active', parseInt(b.dataset.val) === val);
  });
  // Auto-adjust carpet area suggestion
  const suggestedArea = { 1: 550, 2: 900, 3: 1300, 4: 1800, 5: 2500 }[val] || 900;
  const slider = document.getElementById('f_carpet_area');
  slider.value = suggestedArea;
  document.getElementById('areaLabel').textContent = suggestedArea.toLocaleString('en-IN') + ' sq ft';
  // Auto-set bathrooms
  document.getElementById('f_bathrooms').value = Math.min(val, 4);
  schedulePredict();
}

// ── State → City Filter ───────────────────────────────────────
function filterCitiesByState() {
  const state    = gv('f_state');
  const citySel  = document.getElementById('f_city');
  const allCities = Object.keys(CITY_DATA);
  citySel.innerHTML = '';
  allCities.filter(c => !state || CITY_DATA[c].state === state).forEach(c => {
    const opt = document.createElement('option');
    opt.value = c; opt.textContent = c;
    citySel.appendChild(opt);
  });
  onCityChange();
}

// ── City Change ───────────────────────────────────────────────
function onCityChange() {
  const city = gv('f_city');
  const info = CITY_DATA[city];
  if (!info) return;
  document.getElementById('p_city').textContent  = city;
  document.getElementById('p_psf').textContent   = '₹' + info.base_psf.toLocaleString('en-IN');
  document.getElementById('p_dom').textContent   = info.dom + ' days';
  document.getElementById('p_yoy').textContent   = (info.yoy >= 0 ? '+' : '') + info.yoy + '%';
  document.getElementById('p_yoy').style.color   = info.yoy >= 0 ? 'var(--green)' : 'var(--red)';
  document.getElementById('p_yield').textContent = info.rental_yield + '%';
  schedulePredict();
}

// ── Predict ───────────────────────────────────────────────────
function schedulePredict() {
  clearTimeout(predictTimer);
  predictTimer = setTimeout(runPredict, 400);
}

function collectForm() {
  return {
    city:          gv('f_city'),
    locality_tier: gv('f_locality_tier'),
    bhk:           currentBHK,
    carpet_area:   parseInt(gv('f_carpet_area')),
    bathrooms:     parseInt(gv('f_bathrooms')),
    balconies:     parseInt(gv('f_balconies')),
    parking:       parseInt(gv('f_parking')),
    year_built:    parseInt(gv('f_year_built')),
    prop_type:     gv('f_prop_type'),
    condition:     gv('f_condition'),
    furnishing:    gv('f_furnishing'),
    floor_cat:     gv('f_floor_cat'),
    total_floors:  parseInt(gv('f_total_floors')),
    near_metro:    parseInt(gv('f_near_metro')),
    has_lift:          gc('f_has_lift'),
    has_security:      gc('f_has_security'),
    has_gym:           gc('f_has_gym'),
    has_pool:          gc('f_has_pool'),
    has_clubhouse:     gc('f_has_clubhouse'),
    is_gated:          gc('f_is_gated'),
    has_power_backup:  gc('f_has_power_backup'),
    vastu_compliant:   gc('f_vastu_compliant'),
    near_highway:      gc('f_near_highway'),
  };
}

async function runPredict() {
  const panel = document.getElementById('resultPanel');
  panel.innerHTML = `<div style="text-align:center;padding:2.5rem 1rem;color:var(--muted)">
    <span class="spinner"></span>Calculating…</div>`;

  const data = collectForm();
  try {
    const res  = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    const json = await res.json();
    if (!json.success) throw new Error(json.error);
    lastResult = { ...json, formData: data };
    renderResult(json, data);
    // Sync EMI tab
    document.getElementById('e_price').value = Math.round(json.estimate / 100000) * 100000;
    updateEMIDP();
  } catch (e) {
    panel.innerHTML = `<div class="placeholder-card"><div class="ph-icon">⚠️</div><p>${e.message}</p></div>`;
  }
}

function renderResult(r, data) {
  const panel = document.getElementById('resultPanel');
  panel.innerHTML = `
    <div class="price-card">
      <div class="pc-lbl">Estimated Market Value</div>
      <div class="pc-val" id="pcVal">${r.estimate_fmt}</div>
      <div class="pc-sub">≈ <span>₹${r.psf.toLocaleString('en-IN')}/sq ft (carpet)</span></div>
      <div class="pc-range">
        <div class="pcr-item"><div class="pcr-val">${r.low_fmt}</div><div class="pcr-lbl">Conservative</div></div>
        <div class="pcr-item"><div class="pcr-val">${r.mid_fmt}</div><div class="pcr-lbl">Likely</div></div>
        <div class="pcr-item"><div class="pcr-val">${r.high_fmt}</div><div class="pcr-lbl">Optimistic</div></div>
      </div>
      <div class="conf-row">
        <span class="conf-lbl">Model Confidence</span>
        <span class="conf-pct">${r.confidence}%</span>
      </div>
      <div class="conf-track"><div class="conf-fill" style="width:${r.confidence}%"></div></div>
    </div>

    <div class="card">
      <div class="card-hdr"><h2>Value Drivers</h2></div>
      <div class="card-body" style="padding-bottom:.5rem">${buildFactors(r, data)}</div>
    </div>

    <div class="card">
      <div class="card-hdr"><h2>Comparable Listings</h2></div>
      <div id="compsBody"><div style="padding:1rem 1.25rem;font-size:.8rem;color:var(--muted)">Loading…</div></div>
      <div class="disc">Statistical estimate only. Not a registered valuation. Consult a RERA-registered agent for official valuation.</div>
    </div>
  `;

  // Fetch comps async
  fetch('/api/comps', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ price: r.estimate, carpet_area: data.carpet_area, city: data.city, bhk: data.bhk }),
  })
  .then(res => res.json())
  .then(comps => {
    document.getElementById('compsBody').innerHTML = comps.map(c => {
      const up = c.diff_pct >= 0;
      return `<div class="comp-row">
        <div>
          <div class="comp-addr">${c.address}</div>
          <div class="comp-meta">${c.area.toLocaleString('en-IN')} sq ft · ${c.floor} · ${c.days_ago}d ago</div>
        </div>
        <div>
          <div class="comp-price">${c.price_fmt}</div>
          <div class="comp-diff ${up ? 'up' : 'down'}">${up ? '▲' : '▼'} ${Math.abs(c.diff_pct)}%</div>
        </div>
      </div>`;
    }).join('');
  });
}

function buildFactors(r, data) {
  const cityInfo   = CITY_DATA[data.city] || {};
  const basePSF    = cityInfo.base_psf || 6000;
  const nearMetro  = parseInt(data.near_metro) || 0;
  const furnMult   = { 'Fully Furnished': 20, 'Semi-Furnished': 8, 'Unfurnished': 0 };
  const floorMult  = { 'High Floor (10+)': 6, 'Mid Floor (4–9)': 2, 'Low Floor (1–3)': -2, 'Ground Floor': -6 };
  const condMult   = { 'Brand New': 18, 'Like New': 10, 'Good': 0, 'Fair': -12, 'Needs Work': -26 };
  const localMult  = { 'Prime / Luxury': 50, 'Good / Central': 15, 'Suburban': -8, 'Outskirts': -28, 'Industrial Belt': -40 };

  const factors = [
    { l: 'City / Market',     v: (basePSF / 7000 - 1) * 100 },
    { l: 'Locality Tier',     v: localMult[data.locality_tier] || 0 },
    { l: 'Area / Size',       v: (data.carpet_area / 900 - 1) * 20 },
    { l: 'Property Condition',v: condMult[data.condition] || 0 },
    { l: 'Furnishing',        v: furnMult[data.furnishing] || 0 },
    { l: 'Floor Level',       v: floorMult[data.floor_cat] || 0 },
    { l: 'Metro Proximity',   v: nearMetro * 8 },
    { l: 'Society Amenities', v: (gc('f_has_pool') * 5 + gc('f_has_gym') * 2 + gc('f_has_clubhouse') * 2.5 + gc('f_is_gated') * 3) },
  ];

  const mx = Math.max(...factors.map(f => Math.abs(f.v)), 1);
  return factors.map(f => {
    const p   = Math.round(f.v * 10) / 10;
    const w   = Math.round(Math.abs(p) / mx * 100);
    const cls = p >= 0 ? 'pos' : 'neg';
    return `<div class="factor-row">
      <span class="fl">${f.l}</span>
      <div class="ft"><div class="ff ${cls}" style="width:${w}%"></div></div>
      <span class="fp ${cls}">${p >= 0 ? '+' : ''}${p.toFixed(1)}%</span>
    </div>`;
  }).join('');
}

// ── EMI Calculator ────────────────────────────────────────────
function updateEMIDP() {
  const price = parseFloat(document.getElementById('e_price').value) || 0;
  const dpPct = parseFloat(document.getElementById('e_dp').value) || 20;
  const dpAmt = Math.round(price * dpPct / 100);
  document.getElementById('e_dpLbl').textContent = dpPct + '% · ' + fmtINR(dpAmt);
}

function calcEMI() {
  updateEMIDP();
  const price   = parseFloat(document.getElementById('e_price').value)  || 0;
  const dpPct   = parseFloat(document.getElementById('e_dp').value)     || 20;
  const rate    = parseFloat(document.getElementById('e_rate').value)   || 8.5;
  const tenure  = parseInt(document.getElementById('e_tenure').value)   || 20;
  const feePct  = parseFloat(document.getElementById('e_fee').value)    || 0.5;
  const income  = parseFloat(document.getElementById('e_income').value) || 1500000;

  const dp      = price * dpPct / 100;
  const loan    = price - dp;
  const mr      = rate / 100 / 12;
  const n       = tenure * 12;
  const emi     = loan * (mr * Math.pow(1 + mr, n)) / (Math.pow(1 + mr, n) - 1);
  const totInt  = emi * n - loan;
  const fee     = loan * feePct / 100;

  // Section 24(b) tax benefit: up to ₹2L deduction on interest per year
  const annualInterestYr1 = loan * rate / 100;
  const taxDeduction      = Math.min(annualInterestYr1, 200000);
  // Assume 30% tax bracket
  const taxBenefit        = taxDeduction * 0.30;
  const effectiveCost     = emi - taxBenefit / 12;

  document.getElementById('e_emi').textContent       = fmtINR(emi);
  document.getElementById('e_loan').textContent      = fmtINR(loan);
  document.getElementById('e_totint').textContent    = fmtINR(totInt);
  document.getElementById('e_total').textContent     = fmtINR(loan + totInt);
  document.getElementById('e_procfee').textContent   = fmtINR(fee);
  document.getElementById('e_taxbenefit').textContent= fmtINR(taxBenefit) + '/yr';
  document.getElementById('e_effcost').textContent   = fmtINR(effectiveCost) + '/mo';

  // Doughnut
  if (emiDonutInst) emiDonutInst.destroy();
  emiDonutInst = new Chart(document.getElementById('emiDonut').getContext('2d'), {
    type: 'doughnut',
    data: {
      labels: ['Principal', 'Total Interest'],
      datasets: [{ data: [Math.round(loan), Math.round(totInt)],
        backgroundColor: ['#1C1A17', '#D4762A'], borderWidth: 0, hoverOffset: 5 }],
    },
    options: {
      cutout: '66%',
      plugins: { legend: { position: 'bottom', labels: { font: { size: 11 }, padding: 14 } } },
      responsive: true, maintainAspectRatio: false,
    },
  });

  // Amortization
  if (emiAmortInst) emiAmortInst.destroy();
  const yrs = [], pArr = [], iArr = [];
  let bal = loan;
  for (let y = 1; y <= tenure; y++) {
    let yP = 0, yI = 0;
    for (let m = 0; m < 12; m++) {
      const iP = bal * mr;
      const pP = Math.min(emi - iP, bal);
      yI += iP; yP += pP; bal = Math.max(0, bal - pP);
    }
    yrs.push('Y' + y);
    pArr.push(Math.round(yP));
    iArr.push(Math.round(yI));
  }
  emiAmortInst = new Chart(document.getElementById('emiAmort').getContext('2d'), {
    type: 'bar',
    data: {
      labels: yrs,
      datasets: [
        { label: 'Principal', data: pArr, backgroundColor: '#2A7D4F', stack: 'a' },
        { label: 'Interest',  data: iArr, backgroundColor: '#D4762A', stack: 'a' },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { position: 'top', labels: { font: { size: 11 } } } },
      scales: {
        x: { stacked: true, ticks: { font: { size: 9 }, maxTicksLimit: 16 } },
        y: { stacked: true, ticks: { font: { size: 10 }, callback: v => fmtINRShort(v) } },
      },
    },
  });
}

// ── Market Trends ─────────────────────────────────────────────
function setWindow(months, btn) {
  document.querySelectorAll('.tw-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  trendWin = months;
  renderTrends(months);
}

function seededRand(seed) {
  let s = seed | 0;
  return () => { s = (s * 1664525 + 1013904223) & 0xffffffff; return (s >>> 0) / 0xffffffff; };
}

function renderTrends(months) {
  const city = gv('f_city');
  const info = CITY_DATA[city] || {};
  drawTrendChart(info, months, city);
  drawCityComp();
  drawYOY();
  drawYield();
}

function drawTrendChart(info, months, city) {
  if (trendInst) trendInst.destroy();
  const rng = seededRand((info.base_psf || 5000) * 17 + months);
  const labels = [], data = [];
  const now = new Date();
  const basePriceRef = info.avg_price_2bhk || 5000000;
  for (let i = months - 1; i >= 0; i--) {
    const d = new Date(now.getFullYear(), now.getMonth() - i, 1);
    labels.push(d.toLocaleString('default', { month: 'short', year: '2-digit' }));
    const trend = (info.yoy / 100 / 12) * i;
    const noise = (rng() - 0.5) * 0.03;
    data.push(Math.round(basePriceRef * (1 + trend + noise) / 1000) * 1000);
  }
  trendInst = new Chart(document.getElementById('trendChart').getContext('2d'), {
    type: 'line',
    data: {
      labels,
      datasets: [{
        label: `${city} — 2BHK Median Price`,
        data,
        borderColor: '#D4762A',
        backgroundColor: 'rgba(212,118,42,0.08)',
        borderWidth: 2, fill: true, tension: 0.35, pointRadius: 0,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { font: { size: 10 }, maxTicksLimit: 14 } },
        y: { ticks: { font: { size: 10 }, callback: v => fmtINRShort(v) } },
      },
    },
  });
}

function drawCityComp() {
  if (cityCompInst) cityCompInst.destroy();
  const sorted = Object.entries(CITY_DATA)
    .sort((a, b) => b[1].base_psf - a[1].base_psf)
    .slice(0, 12);
  const labels = sorted.map(([c]) => c);
  const vals   = sorted.map(([, i]) => i.base_psf);
  const colors = sorted.map(([, i]) => i.tier === 1 ? '#D4762A' : '#2A7D4F');

  cityCompInst = new Chart(document.getElementById('cityCompChart').getContext('2d'), {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: '₹/sq ft',
        data: vals,
        backgroundColor: colors,
        borderRadius: 5,
        borderSkipped: false,
      }],
    },
    options: {
      indexAxis: 'y',
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { font: { size: 9 }, callback: v => '₹' + v.toLocaleString('en-IN') } },
        y: { ticks: { font: { size: 9 } } },
      },
    },
  });
}

function drawYOY() {
  if (yoyInst) yoyInst.destroy();
  const sorted = Object.entries(CITY_DATA)
    .sort((a, b) => b[1].yoy - a[1].yoy);
  const labels = sorted.map(([c]) => c);
  const vals   = sorted.map(([, i]) => i.yoy);
  const colors = vals.map(v => v >= 0 ? 'rgba(42,125,79,0.85)' : 'rgba(192,58,58,0.85)');

  yoyInst = new Chart(document.getElementById('yoyChart').getContext('2d'), {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'YoY Growth %',
        data: vals,
        backgroundColor: colors,
        borderRadius: 4,
        borderSkipped: false,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { font: { size: 8 }, maxRotation: 45 } },
        y: { ticks: { font: { size: 9 }, callback: v => v + '%' } },
      },
    },
  });
}

function drawYield() {
  if (yieldInst) yieldInst.destroy();
  const sorted = Object.entries(CITY_DATA)
    .sort((a, b) => b[1].rental_yield - a[1].rental_yield);
  const labels = sorted.map(([c]) => c);
  const vals   = sorted.map(([, i]) => i.rental_yield);

  yieldInst = new Chart(document.getElementById('yieldChart').getContext('2d'), {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Rental Yield %',
        data: vals,
        backgroundColor: 'rgba(42,93,168,0.8)',
        borderRadius: 4,
        borderSkipped: false,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { font: { size: 8 }, maxRotation: 45 } },
        y: { ticks: { font: { size: 9 }, callback: v => v + '%' } },
      },
    },
  });
}

function buildCityTable() {
  const rows = Object.entries(CITY_DATA)
    .sort((a, b) => b[1].base_psf - a[1].base_psf)
    .map(([city, info]) => {
      const yoyClass = info.yoy >= 0 ? 'yoy-pos' : 'yoy-neg';
      const tierCls  = info.tier === 1 ? 'tier-1' : 'tier-2';
      return `<tr>
        <td><strong>${city}</strong></td>
        <td>${info.state}</td>
        <td>₹${info.base_psf.toLocaleString('en-IN')}</td>
        <td>${fmtINR(info.avg_price_2bhk)}</td>
        <td class="${yoyClass}">${info.yoy >= 0 ? '+' : ''}${info.yoy}%</td>
        <td>${info.rental_yield}%</td>
        <td>${info.dom} days</td>
        <td><span class="tier-badge ${tierCls}">Tier ${info.tier}</span></td>
      </tr>`;
    }).join('');
  document.getElementById('cityTableBody').innerHTML = rows;
}

// ── Report ────────────────────────────────────────────────────
function buildReport() {
  document.getElementById('r_date').textContent =
    'Generated: ' + new Date().toLocaleDateString('en-IN', {
      weekday: 'long', year: 'numeric', month: 'long', day: 'numeric',
    });

  if (!lastResult) return;

  const r  = lastResult;
  const d  = r.formData;
  const ci = r.city_info || {};

  document.getElementById('r_price').textContent = r.estimate_fmt;

  const propLbl = d.prop_type;
  const condLbl = d.condition;
  const furnLbl = d.furnishing;
  const localLbl = d.locality_tier;
  const parkLbl  = { 0: 'None', 1: '1 covered', 2: '2 covered' }[d.parking] || d.parking;
  const amenities = [
    d.is_gated          && 'Gated Society',
    d.has_lift          && 'Lift',
    d.has_security      && '24/7 Security',
    d.has_power_backup  && 'Power Backup',
    d.has_gym           && 'Gym',
    d.has_pool          && 'Swimming Pool',
    d.has_clubhouse     && 'Clubhouse',
    d.vastu_compliant   && 'Vastu Compliant',
    d.near_metro        && 'Near Metro',
    d.near_highway      && 'Near Highway',
  ].filter(Boolean);

  document.getElementById('reportBody').innerHTML = `
    <div class="report-section">
      <h3>Property Details</h3>
      <div class="rr"><span>City</span><span>${d.city}, ${ci.state || ''}</span></div>
      <div class="rr"><span>Locality Tier</span><span>${localLbl}</span></div>
      <div class="rr"><span>Property Type</span><span>${propLbl}</span></div>
      <div class="rr"><span>BHK Configuration</span><span>${d.bhk} BHK</span></div>
      <div class="rr"><span>Carpet Area</span><span>${d.carpet_area.toLocaleString('en-IN')} sq ft</span></div>
      <div class="rr"><span>Bathrooms</span><span>${d.bathrooms}</span></div>
      <div class="rr"><span>Balconies</span><span>${d.balconies}</span></div>
      <div class="rr"><span>Parking</span><span>${parkLbl}</span></div>
      <div class="rr"><span>Floor</span><span>${d.floor_cat}</span></div>
      <div class="rr"><span>Total Floors in Building</span><span>${d.total_floors}</span></div>
      <div class="rr"><span>Year Built / Possession</span><span>${d.year_built}</span></div>
    </div>

    <div class="report-section">
      <h3>Condition &amp; Amenities</h3>
      <div class="rr"><span>Property Condition</span><span>${condLbl}</span></div>
      <div class="rr"><span>Furnishing Status</span><span>${furnLbl}</span></div>
      <div class="rr"><span>Society Amenities</span><span>${amenities.length ? amenities.join(', ') : 'Basic'}</span></div>
      <div class="rr"><span>Near Metro Station</span><span>${d.near_metro ? 'Yes (within 1 km)' : 'No'}</span></div>
    </div>

    <div class="report-section">
      <h3>Valuation Summary</h3>
      <div class="rr"><span>Estimated Value</span><span><strong>${r.estimate_fmt}</strong></span></div>
      <div class="rr"><span>Conservative (−10%)</span><span>${r.low_fmt}</span></div>
      <div class="rr"><span>Likely Sale Price</span><span>${r.mid_fmt}</span></div>
      <div class="rr"><span>Optimistic (+14%)</span><span>${r.high_fmt}</span></div>
      <div class="rr"><span>Rate per Sq Ft (Carpet)</span><span>₹${r.psf.toLocaleString('en-IN')}/sq ft</span></div>
      <div class="rr"><span>Model Confidence</span><span>${r.confidence}%</span></div>
    </div>

    <div class="report-section">
      <h3>Market Context — ${d.city}</h3>
      <div class="rr"><span>State</span><span>${ci.state || '—'}</span></div>
      <div class="rr"><span>City Tier</span><span>Tier ${ci.tier || '—'}</span></div>
      <div class="rr"><span>Market Avg ₹/sq ft</span><span>₹${(ci.base_psf || '—').toLocaleString('en-IN')}</span></div>
      <div class="rr"><span>Avg 2BHK Price</span><span>${fmtINR(ci.avg_price_2bhk)}</span></div>
      <div class="rr"><span>YoY Price Growth</span><span>${ci.yoy >= 0 ? '+' : ''}${ci.yoy}%</span></div>
      <div class="rr"><span>Rental Yield</span><span>${ci.rental_yield}%</span></div>
      <div class="rr"><span>Avg Days on Market</span><span>${ci.dom} days</span></div>
    </div>

    <div class="report-section">
      <h3>Disclaimer</h3>
      <p style="font-size:.78rem;color:var(--muted);line-height:1.7">
        This report is generated by an ML model trained on synthetic data patterns derived from
        Indian real estate market aggregates (Magicbricks, 99acres, Housing.com — 2024).
        It is not a registered property valuation under the RERA Act or any legal instrument.
        Actual transaction prices may vary. Consult a RERA-registered agent or certified valuer
        for official valuations.
      </p>
    </div>
  `;
}

// ── Boot ──────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  onCityChange();
});
