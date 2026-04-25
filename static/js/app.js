/* AarogyaNet — Main Application Controller */

const API = '';
let map, markers, currentPage = 1, explorerQuery = '';

// ── Panel Navigation ────────────────────────────────────────────
function showPanel(name) {
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('panel-' + name).classList.add('active');
  document.getElementById('nav-' + name).classList.add('active');
  if (name === 'map' && !map) initMap();
  if (name === 'alerts') loadAlerts();
  if (name === 'explorer') loadExplorer();
}

// ── Init ────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadStats();
  loadAlerts();
});

// ── Dashboard Stats ─────────────────────────────────────────────
async function loadStats() {
  try {
    const res = await fetch(API + '/api/stats');
    const d = await res.json();
    document.getElementById('s-total').textContent = d.total_facilities.toLocaleString();
    document.getElementById('s-states').textContent = d.total_states;
    document.getElementById('s-trust').textContent = d.avg_trust_score + '/100';
    document.getElementById('s-deserts').textContent = d.desert_zones;
    document.getElementById('h-facilities').textContent = d.total_facilities.toLocaleString();
    document.getElementById('h-trust').textContent = d.avg_trust_score;
    document.getElementById('h-alerts').textContent = d.critical_alerts;
    renderCharts(d);
    loadDeserts();
  } catch (e) { console.error('Stats error:', e); }
}

// ── Charts ──────────────────────────────────────────────────────
function renderCharts(d) {
  // Trust Distribution
  const trustCtx = document.getElementById('chart-trust');
  if (trustCtx) {
    new Chart(trustCtx, {
      type: 'bar',
      data: {
        labels: ['0-20', '20-40', '40-60', '60-80', '80-100'],
        datasets: [{
          label: 'Facilities',
          data: [d.trust_distribution['0-20'], d.trust_distribution['20-40'], d.trust_distribution['40-60'], d.trust_distribution['60-80'], d.trust_distribution['80-100']],
          backgroundColor: ['#ef4444', '#f59e0b', '#eab308', '#10b981', '#06b6d4'],
          borderRadius: 6, borderSkipped: false,
        }]
      },
      options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#64748b' } }, x: { grid: { display: false }, ticks: { color: '#64748b' } } } }
    });
  }

  // State Distribution
  const stateCtx = document.getElementById('chart-states');
  if (stateCtx) {
    const states = Object.entries(d.state_distribution).slice(0, 10);
    new Chart(stateCtx, {
      type: 'bar',
      data: {
        labels: states.map(s => s[0].length > 12 ? s[0].substring(0, 12) + '…' : s[0]),
        datasets: [{
          label: 'Facilities',
          data: states.map(s => s[1]),
          backgroundColor: 'rgba(6,182,212,0.6)',
          borderRadius: 6, borderSkipped: false,
        }]
      },
      options: { indexAxis: 'y', responsive: true, plugins: { legend: { display: false } }, scales: { x: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#64748b' } }, y: { grid: { display: false }, ticks: { color: '#94a3b8', font: { size: 11 } } } } }
    });
  }

  // Facility Types
  const typeCtx = document.getElementById('chart-types');
  if (typeCtx) {
    const types = Object.entries(d.facility_types).slice(0, 8);
    new Chart(typeCtx, {
      type: 'doughnut',
      data: {
        labels: types.map(t => t[0]),
        datasets: [{
          data: types.map(t => t[1]),
          backgroundColor: ['#06b6d4', '#8b5cf6', '#10b981', '#f59e0b', '#ef4444', '#ec4899', '#6366f1', '#14b8a6'],
          borderWidth: 0,
        }]
      },
      options: { responsive: true, plugins: { legend: { position: 'right', labels: { color: '#94a3b8', font: { size: 11 }, padding: 8 } } } }
    });
  }
}

// ── Deserts ──────────────────────────────────────────────────────
async function loadDeserts() {
  try {
    const res = await fetch(API + '/api/deserts');
    const d = await res.json();
    const el = document.getElementById('desert-list');
    if (!d.by_state || d.by_state.length === 0) { el.innerHTML = '<div style="color:var(--text-muted)">No desert data</div>'; return; }
    el.innerHTML = d.by_state.slice(0, 8).map(s => `
      <div class="alert-item" style="margin-bottom:8px">
        <div style="flex:1">
          <div style="font-weight:600;font-size:13px">${s.state}</div>
          <div style="font-size:12px;color:var(--text-muted)">${s.total_facilities} facilities | Missing: ${s.missing_specialties.slice(0,3).join(', ') || 'None'}</div>
        </div>
        <div class="trust-badge ${s.desert_severity > 60 ? 'trust-low' : s.desert_severity > 40 ? 'trust-medium' : 'trust-high'}">${Math.round(s.desert_severity)}</div>
      </div>
    `).join('');
  } catch (e) { console.error(e); }
}

// ── Map ─────────────────────────────────────────────────────────
async function initMap() {
  map = L.map('map-container').setView([22.5, 82.0], 5);
  L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; CARTO', maxZoom: 18
  }).addTo(map);

  try {
    const res = await fetch(API + '/api/map-data');
    const d = await res.json();
    markers = L.markerClusterGroup({ maxClusterRadius: 40, spiderfyOnMaxZoom: true });

    d.markers.forEach(m => {
      const [lat, lng, trust, ftype, fid, name] = m;
      const color = trust >= 70 ? '#10b981' : trust >= 40 ? '#f59e0b' : '#ef4444';
      const icon = L.divIcon({
        className: '',
        html: `<div style="width:10px;height:10px;border-radius:50%;background:${color};border:2px solid rgba(255,255,255,0.3);box-shadow:0 0 6px ${color}"></div>`,
        iconSize: [14, 14], iconAnchor: [7, 7]
      });
      const marker = L.marker([lat, lng], { icon });
      marker.bindPopup(`<div style="font-family:Inter;min-width:180px"><strong>${name}</strong><br><small>${ftype}</small><br>Trust: <strong style="color:${color}">${trust}</strong>/100<br><a href="#" onclick="showFacility(${fid});return false" style="color:#06b6d4">View Details →</a></div>`);
      markers.addLayer(marker);
    });

    map.addLayer(markers);
  } catch (e) { console.error('Map error:', e); }

  setTimeout(() => map.invalidateSize(), 100);
}

// ── Routing ─────────────────────────────────────────────────────
async function findRoute() {
  const lat = parseFloat(document.getElementById('r-lat').value);
  const lng = parseFloat(document.getElementById('r-lng').value);
  const spec = document.getElementById('r-spec').value;
  const emergency = document.getElementById('r-emergency').checked;

  if (isNaN(lat) || isNaN(lng)) { alert('Enter valid coordinates'); return; }

  // Add patient marker
  L.marker([lat, lng], {
    icon: L.divIcon({ className: '', html: '<div style="width:16px;height:16px;border-radius:50%;background:#8b5cf6;border:3px solid #fff;box-shadow:0 0 12px #8b5cf6"></div>', iconSize: [22, 22], iconAnchor: [11, 11] })
  }).addTo(map).bindPopup('<strong>📍 Your Location</strong>').openPopup();

  try {
    const res = await fetch(API + '/api/agents/route', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ latitude: lat, longitude: lng, specialty: spec || null, emergency })
    });
    const d = await res.json();

    d.results.forEach((r, i) => {
      if (r.latitude && r.longitude) {
        L.marker([r.latitude, r.longitude], {
          icon: L.divIcon({ className: '', html: `<div style="width:24px;height:24px;border-radius:50%;background:var(--gradient);display:flex;align-items:center;justify-content:center;color:#fff;font-weight:bold;font-size:12px;border:2px solid #fff;box-shadow:0 0 12px rgba(6,182,212,0.5)">${i + 1}</div>`, iconSize: [28, 28], iconAnchor: [14, 14] })
        }).addTo(map).bindPopup(`<div style="font-family:Inter"><strong>#${i + 1} ${r.name}</strong><br>${r.city}, ${r.state}<br>📏 ${r.distance_km} km | 🛡️ Trust: ${r.trust_score}<br>🛏️ ${r.beds_free} beds free<br><small>${r.reasoning}</small></div>`);

        L.polyline([[lat, lng], [r.latitude, r.longitude]], { color: '#06b6d4', weight: 2, opacity: 0.5, dashArray: '5,10' }).addTo(map);
      }
    });

    if (d.results.length > 0 && d.results[0].latitude) {
      map.fitBounds([[lat, lng], [d.results[0].latitude, d.results[0].longitude]], { padding: [50, 50] });
    }
  } catch (e) { console.error('Route error:', e); alert('Routing failed'); }
}

// ── Chat ────────────────────────────────────────────────────────
async function sendChat() {
  const input = document.getElementById('chat-input');
  const msg = input.value.trim();
  if (!msg) return;
  input.value = '';

  const container = document.getElementById('chat-messages');
  container.innerHTML += `<div class="chat-msg user">${escapeHtml(msg)}</div>`;
  container.innerHTML += `<div class="chat-msg bot" id="chat-loading"><div class="spinner" style="display:inline-block;width:16px;height:16px;margin-right:8px;vertical-align:middle"></div>Thinking...</div>`;
  container.scrollTop = container.scrollHeight;

  try {
    const res = await fetch(API + '/api/chat', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: msg })
    });
    const d = await res.json();

    const loadingEl = document.getElementById('chat-loading');
    if (loadingEl) loadingEl.remove();

    let cotHtml = '';
    if (d.chain_of_thought && d.chain_of_thought.length > 0) {
      cotHtml = `<div class="cot"><div style="font-size:11px;font-weight:600;color:var(--accent2);margin-bottom:4px">🧠 Chain of Thought</div>${d.chain_of_thought.map(c => `<div class="cot-step">→ [${c.agent}] ${c.action}</div>`).join('')}</div>`;
    }

    const formatted = d.response.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br>');
    container.innerHTML += `<div class="chat-msg bot">${formatted}${cotHtml}</div>`;
    container.scrollTop = container.scrollHeight;
  } catch (e) {
    const loadingEl = document.getElementById('chat-loading');
    if (loadingEl) loadingEl.remove();
    container.innerHTML += `<div class="chat-msg bot" style="border-color:var(--danger)">❌ Error: Could not reach the server.</div>`;
  }
}

// ── Alerts ──────────────────────────────────────────────────────
async function loadAlerts(severity) {
  const el = document.getElementById('alerts-list');
  try {
    let url = API + '/api/agents/alerts?limit=50';
    if (severity) url += '&severity=' + severity;
    const res = await fetch(url);
    const d = await res.json();

    if (d.alerts.length === 0) { el.innerHTML = '<div style="color:var(--text-muted);padding:20px">No alerts found.</div>'; return; }

    el.innerHTML = d.alerts.map(a => `
      <div class="alert-item ${a.severity}" style="margin-bottom:8px">
        <span class="alert-badge ${a.severity}">${a.severity}</span>
        <div style="flex:1">
          <div class="alert-msg">${a.message}</div>
          <div class="alert-action">${a.action}</div>
          <div style="font-size:11px;color:var(--text-muted);margin-top:2px">${a.city}, ${a.state}</div>
        </div>
      </div>
    `).join('');
  } catch (e) { el.innerHTML = '<div style="color:var(--danger);padding:20px">Failed to load alerts</div>'; }
}

function filterAlerts(severity) { loadAlerts(severity); }

// ── Explorer ────────────────────────────────────────────────────
async function loadExplorer() {
  const el = document.getElementById('explorer-table');
  try {
    let url = API + `/api/facilities?page=${currentPage}&per_page=25`;
    const query = document.getElementById('explorer-search').value.trim();

    let data;
    if (query) {
      const res = await fetch(API + '/api/search', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, top_n: 25 })
      });
      data = await res.json();
      data = { facilities: data.results, total: data.total_matches };
    } else {
      const res = await fetch(url);
      data = await res.json();
    }

    if (!data.facilities || data.facilities.length === 0) {
      el.innerHTML = '<tr><td colspan="7" style="color:var(--text-muted);padding:20px">No facilities found</td></tr>';
      return;
    }

    el.innerHTML = data.facilities.map(f => {
      const trust = f.trust_score || 0;
      const trustClass = trust >= 70 ? 'trust-high' : trust >= 40 ? 'trust-medium' : 'trust-low';
      const specs = (f.specialties || []).slice(0, 3).map(s => `<span class="pill">${s}</span>`).join('');
      return `<tr onclick="showFacility(${f.facility_id})" style="cursor:pointer">
        <td style="font-weight:500">${f.name}</td>
        <td>${f.city || ''}</td>
        <td>${f.state || ''}</td>
        <td>${f.facility_type || ''}</td>
        <td><span class="trust-badge ${trustClass}">${Math.round(trust)}</span></td>
        <td>${f.beds_free || 0}</td>
        <td>${specs}</td>
      </tr>`;
    }).join('');

    document.getElementById('page-info').textContent = `Page ${currentPage}` + (data.total ? ` of ${Math.ceil(data.total / 25)}` : '');
  } catch (e) { el.innerHTML = '<tr><td colspan="7" style="color:var(--danger)">Error loading</td></tr>'; }
}

function searchExplorer() { currentPage = 1; loadExplorer(); }
function changePage(delta) { currentPage = Math.max(1, currentPage + delta); loadExplorer(); }

// ── Facility Detail ─────────────────────────────────────────────
async function showFacility(fid) {
  const overlay = document.getElementById('facility-modal');
  const content = document.getElementById('modal-content');
  content.innerHTML = '<div class="loading"><div class="spinner"></div>Loading...</div>';
  overlay.classList.add('active');

  try {
    const res = await fetch(API + `/api/facility/${fid}`);
    const f = await res.json();
    const trust = f.trust_score || 0;
    const trustClass = trust >= 70 ? 'trust-high' : trust >= 40 ? 'trust-medium' : 'trust-low';

    content.innerHTML = `
      <h2 style="font-family:Outfit;font-size:20px;margin-bottom:4px">${f.name}</h2>
      <div style="color:var(--text-muted);font-size:13px;margin-bottom:16px">${f.city}, ${f.state} ${f.pin_code ? '— ' + f.pin_code : ''}</div>
      
      <div class="card-grid card-grid-3" style="margin-bottom:16px">
        <div class="stat-card"><div class="stat-value" style="font-size:20px">${Math.round(trust)}</div><div class="stat-label">Trust Score</div></div>
        <div class="stat-card"><div class="stat-value" style="font-size:20px">${f.beds_free || 0}/${f.beds_total || 0}</div><div class="stat-label">Beds Free</div></div>
        <div class="stat-card"><div class="stat-value" style="font-size:20px">${Math.round(f.availability_score || 0)}</div><div class="stat-label">Availability</div></div>
      </div>

      <div style="margin-bottom:12px"><strong>Type:</strong> ${f.facility_type} | <strong>Operator:</strong> ${f.operator_type}</div>
      ${f.description ? `<div style="margin-bottom:12px;color:var(--text-secondary);font-size:13px;line-height:1.6">${f.description}</div>` : ''}
      ${f.phone ? `<div style="margin-bottom:8px">📞 <a href="tel:${f.phone}" style="color:var(--accent)">${f.phone}</a></div>` : ''}
      ${f.email ? `<div style="margin-bottom:8px">📧 ${f.email}</div>` : ''}
      ${f.website ? `<div style="margin-bottom:12px">🌐 <a href="https://${f.website}" target="_blank" style="color:var(--accent)">${f.website}</a></div>` : ''}

      ${f.specialties && f.specialties.length ? `<div style="margin-bottom:12px"><strong>Specialties:</strong><br>${f.specialties.map(s => `<span class="pill">${s}</span>`).join('')}</div>` : ''}
      ${f.procedures && f.procedures.length ? `<div style="margin-bottom:12px"><strong>Procedures:</strong><br>${f.procedures.slice(0, 10).map(p => `<span class="pill">${p}</span>`).join('')}</div>` : ''}
      ${f.capabilities && f.capabilities.length ? `<div style="margin-bottom:12px"><strong>Capabilities:</strong><br>${f.capabilities.slice(0, 8).map(c => `<span class="pill">${c}</span>`).join('')}</div>` : ''}

      ${f.contradictions && f.contradictions.length ? `
        <div style="background:rgba(239,68,68,0.1);border:1px solid rgba(239,68,68,0.3);border-radius:8px;padding:12px;margin-top:12px">
          <strong style="color:var(--danger)">⚠️ Contradictions Found:</strong>
          ${f.contradictions.map(c => `<div style="font-size:12px;color:var(--danger);margin-top:4px">• ${c}</div>`).join('')}
        </div>` : '<div style="background:rgba(16,185,129,0.1);border:1px solid rgba(16,185,129,0.3);border-radius:8px;padding:12px;margin-top:12px"><strong style="color:var(--success)">✅ No contradictions detected</strong></div>'}
    `;
  } catch (e) { content.innerHTML = '<div style="color:var(--danger)">Failed to load facility</div>'; }
}

function closeModal() { document.getElementById('facility-modal').classList.remove('active'); }
document.getElementById('facility-modal').addEventListener('click', e => { if (e.target.classList.contains('modal-overlay')) closeModal(); });

// ── Helpers ─────────────────────────────────────────────────────
function escapeHtml(t) { const d = document.createElement('div'); d.textContent = t; return d.innerHTML; }
