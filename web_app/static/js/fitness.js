// Body & Fuel page (served as a file: the app CSP blocks inline scripts)
(() => {
    const PRESETS = JSON.parse(document.getElementById('presetData').textContent);
    const DEFAULT_TARGET = 68;
    const SAFE_RATE_KG_WEEK = 0.5;
    const $ = (id) => document.getElementById(id);
    const el = (tag, attrs = {}, ...kids) => {
        const n = document.createElement(tag);
        for (const [k, v] of Object.entries(attrs)) {
            if (k === 'class') n.className = v; else if (k === 'text') n.textContent = v; else n.setAttribute(k, v);
        }
        kids.flat().forEach(k => k != null && n.append(k));
        return n;
    };
    const fmt = (v, d = 1) => (v == null || isNaN(v)) ? '–' : Number(v).toLocaleString('id-ID', { minimumFractionDigits: d, maximumFractionDigits: d });
    const iso = (d) => { const z = new Date(d.getTime() - d.getTimezoneOffset() * 60000); return z.toISOString().slice(0, 10); };
    const addDays = (s, n) => { const d = new Date(s + 'T00:00:00'); d.setDate(d.getDate() + n); return iso(d); };
    const nice = (s) => new Date(s + 'T00:00:00').toLocaleDateString('id-ID', { weekday: 'long', day: 'numeric', month: 'long' });
    const short = (s) => new Date(s + 'T00:00:00').toLocaleDateString('id-ID', { day: 'numeric', month: 'short' });
    const TODAY = iso(new Date());

    let state = { goal: null, body: [], food: [], workout: [] };
    let day = TODAY;

    function toast(msg) { const t = $('toast'); t.textContent = msg; t.classList.add('show'); clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove('show'), 2200); }

    async function api(method, url, body) {
        const r = await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
        const data = await r.json().catch(() => ({}));
        if (!r.ok || data.status !== 'success') throw new Error(data.error || ('Gagal (' + r.status + ')'));
        return data;
    }
    async function load() { state = await api('GET', '/api/fitness'); render(); }

    // ---------- derived numbers ----------
    function derived() {
        const body = state.body;
        const latest = body[body.length - 1] || null;
        const first = body[0] || null;
        const target = state.goal ? state.goal.target_weight_kg : DEFAULT_TARGET;
        const bmr = [...body].reverse().find(b => b.bmr_kcal)?.bmr_kcal || null;
        const kcalTarget = state.goal?.calorie_target || (bmr ? Math.round((bmr * 1.375 - 500) / 10) * 10 : null);
        const protTarget = state.goal?.protein_target_g || Math.round(1.6 * target);
        // trend: least-squares slope over scans in the last 60 days, needs >=7 day span
        let slope = null;
        if (latest) {
            const cutoff = addDays(latest.date, -60);
            const pts = body.filter(b => b.date >= cutoff).map(b => [new Date(b.date).getTime() / 864e5, b.weight_kg]);
            if (pts.length >= 2 && pts[pts.length - 1][0] - pts[0][0] >= 7) {
                const mx = pts.reduce((s, p) => s + p[0], 0) / pts.length, my = pts.reduce((s, p) => s + p[1], 0) / pts.length;
                const num = pts.reduce((s, p) => s + (p[0] - mx) * (p[1] - my), 0), den = pts.reduce((s, p) => s + (p[0] - mx) ** 2, 0);
                slope = den ? num / den : null; // kg per day
            }
        }
        return { latest, first, target, bmr, kcalTarget, protTarget, slope, isDefaultKcal: !state.goal?.calorie_target, isDefaultTarget: !state.goal };
    }
    const dayTotals = (d) => state.food.filter(f => f.date === d).reduce((a, f) => ({ kcal: a.kcal + (f.calories || 0), prot: a.prot + (f.protein_g || 0) }), { kcal: 0, prot: 0 });

    // ---------- render ----------
    function render() {
        const D = derived();
        renderGoal(D); renderFuel(D); renderKpis(D);
        renderWeightChart(D); renderKcalChart(D);
        renderFood(); renderWorkout(); renderScans();
    }

    function renderGoal(D) {
        const box = $('goalBody'); box.replaceChildren();
        if (!D.latest) {
            box.append(
                el('div', { class: 'goal-row' }, el('span', { class: 'goal-target', text: fmt(D.target) + ' kg' }), el('span', { class: 'goal-unit', text: 'target Anda' })),
                el('p', { class: 'goal-meta', text: 'Tambahkan hasil scan tubuh pertama Anda di bagian bawah untuk mulai melacak progres.' }),
                el('div', { class: 'pills' }, el('button', { class: 'fbtn', type: 'button', id: 'firstScanBtn', text: 'Tambah scan pertama' })));
            $('firstScanBtn').onclick = () => { $('scanDetails').open = true; $('scanDetails').scrollIntoView({ behavior: 'smooth' }); };
            return;
        }
        const cur = D.latest.weight_kg, start = D.first.weight_kg, tgt = D.target;
        const remaining = cur - tgt;
        const total = start - tgt;
        const pct = total > 0 ? Math.max(0, Math.min(1, (start - cur) / total)) : (remaining <= 0 ? 1 : 0);
        const bar = el('div', { class: 'bar', role: 'progressbar', 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(Math.round(pct * 100)), 'aria-label': 'Progres menuju target' }, el('span'));
        box.append(
            el('div', { class: 'goal-row' },
                el('span', { class: 'goal-now', text: fmt(cur) }), el('span', { class: 'goal-unit', text: 'kg' }),
                el('span', { class: 'goal-arrow', 'aria-hidden': 'true', text: '→' }),
                el('span', { class: 'goal-target', text: fmt(tgt) + ' kg' })),
            el('p', { class: 'goal-meta', text: remaining > 0 ? `Tinggal ${fmt(remaining)} kg lagi · scan terakhir ${short(D.latest.date)}` : `Target tercapai! ${fmt(-remaining)} kg di bawah target.` }),
            bar,
            el('div', { class: 'bar-legend' }, el('span', { text: `Awal ${fmt(start)} kg (${short(D.first.date)})` }), el('span', { text: `${Math.round(pct * 100)}%` }), el('span', { text: `Target ${fmt(tgt)} kg` })));
        requestAnimationFrame(() => bar.firstChild.style.width = (pct * 100) + '%');

        const pills = el('div', { class: 'pills' });
        if (remaining > 0) {
            const weeks = Math.ceil(remaining / SAFE_RATE_KG_WEEK);
            pills.append(el('span', { class: 'pill' }, 'Laju aman 0,5 kg/minggu: ', el('b', { text: `±${weeks} minggu` })));
            if (D.slope != null) {
                const perWeek = D.slope * 7;
                if (perWeek < -0.02) {
                    const eta = addDays(D.latest.date, Math.round(remaining / -D.slope));
                    pills.append(el('span', { class: 'pill' }, 'Tren Anda: ', el('b', { text: `${fmt(perWeek, 2)} kg/minggu` })),
                                 el('span', { class: 'pill' }, 'Perkiraan tercapai: ', el('b', { text: new Date(eta + 'T00:00:00').toLocaleDateString('id-ID', { day: 'numeric', month: 'long', year: 'numeric' }) })));
                } else {
                    pills.append(el('span', { class: 'pill' }, 'Tren Anda: ', el('b', { text: `${perWeek >= 0 ? '+' : ''}${fmt(perWeek, 2)} kg/minggu` })));
                }
            } else {
                pills.append(el('span', { class: 'pill', text: 'Tren muncul setelah 2 scan berjarak ≥ 7 hari' }));
            }
        }
        box.append(pills);
    }

    function renderFuel(D) {
        const t = dayTotals(day);
        $('fuelDayLabel').textContent = day === TODAY ? 'hari ini' : short(day);
        $('fuelHint').textContent = D.isDefaultKcal && D.kcalTarget ? 'target perkiraan' : '';
        const box = $('fuelBody'); box.replaceChildren();
        const item = (label, val, target, unit, cls) => {
            const pct = target ? Math.min(1, val / target) : 0;
            const over = target && val > target;
            const b = el('div', { class: `bullet ${cls}${over ? ' over' : ''}`, role: 'progressbar', 'aria-label': label, 'aria-valuenow': String(Math.round(val)), 'aria-valuemax': String(Math.round(target || 0)) }, el('span'));
            requestAnimationFrame(() => b.firstChild.style.width = (pct * 100) + '%');
            let note;
            if (!target) note = 'Isi BMR pada scan atau atur target untuk melihat sisa.';
            else if (cls === 'kcal') note = over ? `${fmt(val - target, 0)} ${unit} di atas target` : `Sisa ${fmt(target - val, 0)} ${unit}`;
            else note = val >= target ? 'Target protein tercapai' : `Kurang ${fmt(target - val, 0)} ${unit}`;
            return el('div', { class: 'fuel-item' },
                el('div', { class: 'fuel-head' }, el('div', {}, el('div', { class: 'kpi-label', text: label }), el('b', { text: fmt(val, 0) })), el('span', { text: target ? `/ ${fmt(target, 0)} ${unit}` : unit })),
                b, el('div', { class: 'fuel-note', text: note }));
        };
        box.append(item('Kalori', t.kcal, D.kcalTarget, 'kkal', 'kcal'), item('Protein', t.prot, D.protTarget, 'g', 'prot'));
    }

    function renderKpis(D) {
        const box = $('kpis'); box.replaceChildren();
        const L = D.latest, F = D.first;
        const pct = (b) => b && b.fat_mass_kg != null ? b.fat_mass_kg / b.weight_kg * 100 : null;
        const card = (label, value, unit, delta, lowerIsBetter, deltaUnit) => {
            let d = el('div', { class: 'delta', text: 'belum ada pembanding' });
            if (delta != null && F && L && F.id !== L.id) {
                const good = lowerIsBetter ? delta < 0 : delta > 0;
                const tone = lowerIsBetter == null || Math.abs(delta) < 0.05 ? '' : good ? 'good' : 'bad';
                d = el('div', { class: 'delta ' + tone, text: `${delta > 0 ? '+' : ''}${fmt(delta)}${deltaUnit} sejak scan pertama` });
            }
            return el('div', { class: 'fcard' }, el('div', { class: 'kpi-label', text: label }), el('div', { class: 'kpi-value' }, value, el('small', { text: unit })), d);
        };
        const diff = (k) => (L && F && L[k] != null && F[k] != null) ? L[k] - F[k] : null;
        box.append(
            card('Lemak tubuh', fmt(pct(L)), ' %', (pct(L) != null && pct(F) != null) ? pct(L) - pct(F) : null, true, ' poin'),
            card('Massa otot', fmt(L?.muscle_mass_kg), ' kg', diff('muscle_mass_kg'), false, ' kg'),
            card('Visceral fat', fmt(L?.visceral_fat, 0), '', diff('visceral_fat'), true, ''),
            card('BMR', fmt(L?.bmr_kcal, 0), ' kkal', diff('bmr_kcal'), null, ' kkal'));
    }

    // ---------- SVG charts ----------
    const NS = 'http://www.w3.org/2000/svg';
    const s = (tag, attrs = {}) => { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); return n; };

    function renderWeightChart(D) {
        const box = $('weightChart'); box.replaceChildren();
        const pts = state.body;
        $('weightChartNote').textContent = pts.length ? `${pts.length} scan` : '';
        if (pts.length < 2) {
            box.append(el('div', { class: 'empty', text: pts.length ? `Baru 1 scan (${fmt(pts[0].weight_kg)} kg). Grafik muncul setelah scan kedua.` : 'Belum ada data berat.' }));
            return;
        }
        const W = 560, H = 240, P = { l: 40, r: 56, t: 14, b: 26 };
        const xs = pts.map(p => new Date(p.date).getTime());
        const x0 = Math.min(...xs), x1 = Math.max(...xs) || x0 + 1;
        const vals = pts.map(p => p.weight_kg).concat([D.target]);
        const y0 = Math.floor(Math.min(...vals) - 1), y1 = Math.ceil(Math.max(...vals) + 1);
        const X = t => P.l + (t - x0) / ((x1 - x0) || 1) * (W - P.l - P.r);
        const Y = v => P.t + (y1 - v) / (y1 - y0) * (H - P.t - P.b);
        const svg = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart', role: 'img', 'aria-label': `Grafik berat dari ${fmt(pts[0].weight_kg)} ke ${fmt(pts[pts.length - 1].weight_kg)} kg, target ${fmt(D.target)} kg` });
        for (let i = 0; i <= 4; i++) {
            const v = y0 + (y1 - y0) * i / 4;
            svg.append(s('line', { x1: P.l, x2: W - P.r, y1: Y(v), y2: Y(v), class: 'grid-line' }));
            const t = s('text', { x: P.l - 6, y: Y(v) + 4, 'text-anchor': 'end' }); t.textContent = fmt(v, 0); svg.append(t);
        }
        // goal line (dashed) with direct label
        svg.append(s('line', { x1: P.l, x2: W - P.r, y1: Y(D.target), y2: Y(D.target), stroke: '#10B981', 'stroke-width': 1.5, 'stroke-dasharray': '6 5' }));
        const gl = s('text', { x: W - P.r + 6, y: Y(D.target) + 4 }); gl.textContent = `Target ${fmt(D.target, 0)}`; gl.setAttribute('class', 'lbl-goal'); svg.append(gl);
        const grad = s('linearGradient', { id: 'wfill', x1: 0, y1: 0, x2: 0, y2: 1 });
        grad.append(s('stop', { offset: '0', 'stop-color': '#06B6D4', 'stop-opacity': '.28' }), s('stop', { offset: '1', 'stop-color': '#06B6D4', 'stop-opacity': '0' }));
        const defs = s('defs'); defs.append(grad); svg.append(defs);
        const line = pts.map((p, i) => `${i ? 'L' : 'M'}${X(xs[i]).toFixed(1)},${Y(p.weight_kg).toFixed(1)}`).join(' ');
        svg.append(s('path', { d: `${line} L${X(x1)},${H - P.b} L${X(x0)},${H - P.b} Z`, fill: 'url(#wfill)' }));
        svg.append(s('path', { d: line, fill: 'none', stroke: '#06B6D4', 'stroke-width': 2.5, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }));
        pts.forEach((p, i) => {
            const c = s('circle', { cx: X(xs[i]), cy: Y(p.weight_kg), r: 4, fill: '#0D1526', stroke: '#06B6D4', 'stroke-width': 2 });
            const tt = s('title'); tt.textContent = `${short(p.date)}: ${fmt(p.weight_kg)} kg`; c.append(tt); svg.append(c);
        });
        const last = pts[pts.length - 1];
        const ll = s('text', { x: X(x1) + 6, y: Y(last.weight_kg) + 4 }); ll.textContent = fmt(last.weight_kg); ll.setAttribute('class', 'lbl-last'); svg.append(ll);
        [[x0, pts[0].date], [x1, last.date]].forEach(([t, d], i) => { const tx = s('text', { x: X(t), y: H - 6, 'text-anchor': i ? 'end' : 'start' }); tx.textContent = short(d); svg.append(tx); });
        box.append(svg);
    }

    function renderKcalChart(D) {
        const box = $('kcalChart'); box.replaceChildren();
        const days = Array.from({ length: 14 }, (_, i) => addDays(day, i - 13));
        const totals = days.map(d => dayTotals(d).kcal);
        if (!totals.some(v => v > 0)) { box.append(el('div', { class: 'empty', text: 'Belum ada catatan makanan dalam 14 hari ini.' })); return; }
        const W = 560, H = 240, P = { l: 40, r: 12, t: 14, b: 26 };
        const max = Math.max(...totals, D.kcalTarget || 0) * 1.12;
        const bw = (W - P.l - P.r) / days.length;
        const Y = v => P.t + (1 - v / max) * (H - P.t - P.b);
        const svg = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart', role: 'img', 'aria-label': 'Grafik kalori harian 14 hari' });
        for (let i = 0; i <= 4; i++) {
            const v = max * i / 4;
            svg.append(s('line', { x1: P.l, x2: W - P.r, y1: Y(v), y2: Y(v), class: 'grid-line' }));
            const t = s('text', { x: P.l - 6, y: Y(v) + 4, 'text-anchor': 'end' }); t.textContent = Math.round(v); svg.append(t);
        }
        days.forEach((d, i) => {
            const v = totals[i], over = D.kcalTarget && v > D.kcalTarget;
            const r = s('rect', { x: P.l + i * bw + bw * .18, y: Y(v), width: bw * .64, height: Math.max(0, H - P.b - Y(v)), rx: 4,
                fill: d === day ? '#22D3EE' : over ? '#EF4444' : '#F59E0B', opacity: v ? 1 : .2 });
            const tt = s('title'); tt.textContent = `${short(d)}: ${Math.round(v)} kkal`; r.append(tt); svg.append(r);
            if (i % 2 === 1 || i === 13) { const tx = s('text', { x: P.l + i * bw + bw / 2, y: H - 6, 'text-anchor': 'middle' }); tx.textContent = new Date(d + 'T00:00:00').getDate(); svg.append(tx); }
        });
        if (D.kcalTarget) svg.append(s('line', { x1: P.l, x2: W - P.r, y1: Y(D.kcalTarget), y2: Y(D.kcalTarget), stroke: '#10B981', 'stroke-width': 1.5, 'stroke-dasharray': '6 5' }));
        box.append(svg);
    }

    // ---------- lists ----------
    const trash = () => { const v = s('svg', { viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': 2 }); v.append(s('polyline', { points: '3 6 5 6 21 6' }), s('path', { d: 'M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2' })); return v; };
    function delBtn(kind, id, label) {
        const b = el('button', { class: 'del', type: 'button', 'aria-label': 'Hapus ' + label }, trash());
        b.onclick = async () => {
            if (!confirm(`Hapus "${label}"?`)) return;
            try { await api('DELETE', `/api/fitness/${kind}/${id}`); await load(); toast('Dihapus'); } catch (e) { alert(e.message); }
        };
        return b;
    }

    function renderFood() {
        $('foodDayLabel').textContent = day === TODAY ? 'hari ini' : nice(day);
        const box = $('foodList'); box.replaceChildren();
        const items = state.food.filter(f => f.date === day);
        if (!items.length) { box.append(el('div', { class: 'empty spaced', text: 'Belum ada catatan untuk hari ini.' })); return; }
        ['Sarapan', 'Makan siang', 'Makan malam', 'Camilan', 'Minuman'].forEach(meal => {
            const rows = items.filter(f => f.meal === meal);
            if (!rows.length) return;
            const kcal = rows.reduce((a, r) => a + (r.calories || 0), 0);
            box.append(el('div', { class: 'meal' },
                el('div', { class: 'meal-title' }, el('span', { text: meal }), el('span', { text: `${fmt(kcal, 0)} kkal` })),
                rows.map(r => el('div', { class: 'row' },
                    el('div', { class: 'row-main' }, el('b', { text: r.item }), r.portion ? el('div', { text: r.portion }) : null),
                    el('div', { class: 'row-num' }, `${fmt(r.calories, 0)} kkal`, el('small', { text: `${fmt(r.protein_g)} g protein` })),
                    delBtn('food', r.id, r.item)))));
        });
    }

    function renderWorkout() {
        $('workoutDayLabel').textContent = day === TODAY ? 'hari ini' : nice(day);
        const box = $('workoutList'); box.replaceChildren();
        const items = state.workout.filter(w => w.date === day);
        if (!items.length) box.append(el('div', { class: 'empty spaced', text: 'Belum ada latihan tercatat. Hari istirahat juga penting.' }));
        items.forEach(w => {
            const parts = [];
            if (w.sets) parts.push(`${w.sets} set`); if (w.reps) parts.push(`${w.reps} reps`); if (w.weight_kg) parts.push(`${fmt(w.weight_kg)} kg`); if (w.duration_min) parts.push(`${fmt(w.duration_min, 0)} menit`);
            box.append(el('div', { class: 'row' },
                el('div', { class: 'row-main' }, el('b', { text: w.exercise }), el('div', { text: [parts.join(' · '), w.notes].filter(Boolean).join(' — ') })),
                w.sets && w.reps && w.weight_kg ? el('div', { class: 'row-num' }, `${fmt(w.sets * w.reps * w.weight_kg, 0)} kg`, el('small', { text: 'volume' })) : null,
                delBtn('workout', w.id, w.exercise)));
        });
        const weekStart = addDays(day, -6);
        const weekDays = new Set(state.workout.filter(w => w.date >= weekStart && w.date <= day).map(w => w.date));
        const lastBest = {};
        state.workout.forEach(w => { if (w.weight_kg && (!lastBest[w.exercise] || w.weight_kg > lastBest[w.exercise])) lastBest[w.exercise] = w.weight_kg; });
        const stats = $('workoutStats'); stats.replaceChildren(el('span', { class: 'pill' }, 'Hari latihan 7 hari terakhir: ', el('b', { text: `${weekDays.size}` })));
        items.filter(w => w.weight_kg && lastBest[w.exercise] === w.weight_kg).slice(0, 2)
            .forEach(w => stats.append(el('span', { class: 'pill' }, `Beban terberat ${w.exercise}: `, el('b', { text: `${fmt(w.weight_kg)} kg` }))));
        const ex = $('exerciseList'); ex.replaceChildren(...[...new Set(state.workout.map(w => w.exercise))].map(n => el('option', { value: n })));
    }

    function renderScans() {
        const box = $('scanTable'); box.replaceChildren();
        if (!state.body.length) { box.append(el('div', { class: 'empty spaced', text: 'Belum ada scan. Klik "Tambah hasil scan" di atas.' })); return; }
        const cols = [['Tanggal', b => short(b.date)], ['Berat', b => fmt(b.weight_kg)], ['Lemak %', b => b.fat_mass_kg != null ? fmt(b.fat_mass_kg / b.weight_kg * 100) : '–'],
            ['Lemak kg', b => fmt(b.fat_mass_kg)], ['Otot kg', b => fmt(b.muscle_mass_kg)], ['Visceral', b => fmt(b.visceral_fat, 0)], ['Air kg', b => fmt(b.water_kg)],
            ['Tulang', b => fmt(b.bone_kg)], ['BMR', b => fmt(b.bmr_kcal, 0)], ['Usia met.', b => fmt(b.metabolic_age, 0)], ['Protein %', b => fmt(b.protein_pct)]];
        box.append(el('table', { class: 'scans' },
            el('thead', {}, el('tr', {}, cols.map(c => el('th', { scope: 'col', text: c[0] })), el('th', { text: '' }))),
            el('tbody', {}, [...state.body].reverse().map(b => el('tr', {}, cols.map(c => el('td', { text: c[1](b) })), el('td', {}, delBtn('body', b.id, `scan ${short(b.date)}`)))))));
    }

    // ---------- forms ----------
    const formData = (f) => Object.fromEntries([...new FormData(f).entries()].map(([k, v]) => [k, typeof v === 'string' ? v.trim() : v]));

    $('presetList').replaceChildren(...PRESETS.map(p => el('option', { value: `${p.item} — ${p.portion}` })));
    const foodForm = $('foodForm');
    foodForm.item.addEventListener('input', () => {
        const p = PRESETS.find(p => `${p.item} — ${p.portion}` === foodForm.item.value);
        if (p) { foodForm.item.value = p.item; foodForm.portion.value = p.portion; foodForm.calories.value = p.calories; foodForm.protein_g.value = p.protein_g; if (/air|kopi|teh|susu/i.test(p.item)) foodForm.meal.value = 'Minuman'; }
    });
    foodForm.addEventListener('submit', async (e) => {
        e.preventDefault(); $('foodErr').textContent = '';
        try { await api('POST', '/api/fitness/food', { ...formData(foodForm), date: day }); const meal = foodForm.meal.value; foodForm.reset(); foodForm.meal.value = meal; foodForm.item.focus(); await load(); toast('Makanan dicatat'); }
        catch (err) { $('foodErr').textContent = err.message; }
    });
    const workoutForm = $('workoutForm');
    workoutForm.addEventListener('submit', async (e) => {
        e.preventDefault(); $('workoutErr').textContent = '';
        try { await api('POST', '/api/fitness/workout', { ...formData(workoutForm), date: day }); workoutForm.reset(); workoutForm.exercise.focus(); await load(); toast('Latihan dicatat'); }
        catch (err) { $('workoutErr').textContent = err.message; }
    });
    const bodyForm = $('bodyForm');
    bodyForm.addEventListener('submit', async (e) => {
        e.preventDefault(); $('bodyErr').textContent = '';
        try { await api('POST', '/api/fitness/body', formData(bodyForm)); bodyForm.reset(); bodyForm.date.value = day; $('scanDetails').open = false; await load(); toast('Scan disimpan'); }
        catch (err) { $('bodyErr').textContent = err.message; }
    });

    // goal dialog
    const dlg = $('goalDialog'), goalForm = $('goalForm');
    $('editGoal').onclick = () => {
        const D = derived();
        goalForm.target_weight_kg.value = D.target;
        goalForm.calorie_target.value = state.goal?.calorie_target ?? '';
        goalForm.protein_target_g.value = state.goal?.protein_target_g ?? '';
        $('goalErr').textContent = ''; dlg.showModal();
    };
    $('goalCancel').onclick = () => dlg.close();
    goalForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        try { await api('POST', '/api/fitness/goal', formData(goalForm)); dlg.close(); await load(); toast('Target disimpan'); }
        catch (err) { $('goalErr').textContent = err.message; }
    });

    // day navigation
    const setDay = (d) => { day = d > TODAY ? TODAY : d; $('day').value = day; bodyForm.date.value = day; render(); };
    $('day').max = TODAY;
    $('day').addEventListener('change', () => $('day').value && setDay($('day').value));
    $('prevDay').onclick = () => setDay(addDays(day, -1));
    $('nextDay').onclick = () => setDay(addDays(day, 1));
    $('todayBtn').onclick = () => setDay(TODAY);

    setDay(TODAY);
    load().catch(e => toast('Gagal memuat data: ' + e.message));
})();
