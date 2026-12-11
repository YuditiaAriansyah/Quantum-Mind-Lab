// Life Wheel page (served as a file: the app CSP blocks inline scripts)
(() => {
    const $ = (id) => document.getElementById(id);
    const AREAS = JSON.parse($('areaData').textContent);
    const SVG_NS = 'http://www.w3.org/2000/svg';
    const DANGER = '#EF4444';
    const ROPE = '#C8A165';

    const el = (tag, attrs = {}, ...kids) => {
        const n = document.createElement(tag);
        for (const [k, v] of Object.entries(attrs)) {
            if (k === 'class') n.className = v; else if (k === 'text') n.textContent = v; else n.setAttribute(k, v);
        }
        kids.flat().forEach(k => k != null && n.append(k));
        return n;
    };
    const svg = (tag, attrs = {}, text) => {
        const n = document.createElementNS(SVG_NS, tag);
        for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
        if (text != null) n.textContent = text;
        return n;
    };
    const fmt = (v, d = 1) => (v == null || isNaN(v)) ? '–' : Number(v).toLocaleString('id-ID', { minimumFractionDigits: d, maximumFractionDigits: d });
    const iso = (d) => { const z = new Date(d.getTime() - d.getTimezoneOffset() * 60000); return z.toISOString().slice(0, 10); };
    const addDays = (s, n) => { const d = new Date(s + 'T00:00:00'); d.setDate(d.getDate() + n); return iso(d); };
    const nice = (s) => new Date(s + 'T00:00:00').toLocaleDateString('id-ID', { weekday: 'long', day: 'numeric', month: 'long' });
    const TODAY = iso(new Date());

    let byDay = {};          // date -> { area: {score, note} }
    let fitness = null;      // /api/fitness payload, for the Health hint
    let day = TODAY;
    let form = {};           // area -> {score, set, note} for the day being edited

    function toast(msg) { const t = $('toast'); t.textContent = msg; t.classList.add('show'); clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove('show'), 2200); }

    async function api(method, url, body) {
        const r = await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
        const data = await r.json().catch(() => ({}));
        if (!r.ok || data.status !== 'success') throw new Error(data.error || ('Gagal (' + r.status + ')'));
        return data;
    }

    async function load() {
        const [lw, fit] = await Promise.all([api('GET', '/api/life-wheel'), api('GET', '/api/fitness').catch(() => null)]);
        byDay = {};
        for (const s of lw.scores) (byDay[s.date] = byDay[s.date] || {})[s.area] = s;
        fitness = fit;
        resetForm();
        render();
    }

    function resetForm() {
        const saved = byDay[day] || {};
        form = {};
        for (const a of AREAS) {
            const s = saved[a.key];
            form[a.key] = s ? { score: s.score, set: true, note: s.note || '' } : { score: 5, set: false, note: '' };
        }
    }

    // scores shown in the wheel and bars: the form, so moving a slider previews immediately
    const current = () => Object.fromEntries(AREAS.map(a => [a.key, form[a.key].set ? form[a.key].score : null]));

    function lowestKeys(vals) {
        const set = Object.values(vals).filter(v => v != null);
        if (set.length < 2) return new Set();
        const min = Math.min(...set);
        if (min === Math.max(...set)) return new Set();
        return new Set(Object.keys(vals).filter(k => vals[k] === min));
    }

    // ---------- wheel ----------
    function drawWheel(vals) {
        const w = $('wheel'); w.replaceChildren();
        const cx = 200, cy = 200, R = 104, n = AREAS.length, step = 2 * Math.PI / n, start = -Math.PI / 2;
        const pt = (a, r) => [cx + r * Math.cos(a), cy + r * Math.sin(a)];
        const wedge = (a0, a1, r) => {
            const [x0, y0] = pt(a0, r), [x1, y1] = pt(a1, r);
            return `M${cx} ${cy}L${x0.toFixed(1)} ${y0.toFixed(1)}A${r} ${r} 0 0 1 ${x1.toFixed(1)} ${y1.toFixed(1)}Z`;
        };
        const low = lowestKeys(vals);
        AREAS.forEach((a, i) => {
            const a0 = start + i * step, a1 = a0 + step, mid = a0 + step / 2, v = vals[a.key];
            w.append(svg('path', { d: wedge(a0, a1, R), fill: 'rgba(255,255,255,0.03)', stroke: 'rgba(255,255,255,0.14)', 'stroke-width': 1 }));
            if (v != null) w.append(svg('path', { d: wedge(a0, a1, R * v / 10), fill: a.color, 'fill-opacity': 0.85, stroke: low.has(a.key) ? DANGER : 'none', 'stroke-width': 2 }));
            const [lx, ly] = pt(mid, R + 18), c = Math.cos(mid);
            const anchor = c > 0.25 ? 'start' : c < -0.25 ? 'end' : 'middle';
            const dy = Math.sin(mid) > 0.6 ? 12 : Math.sin(mid) < -0.6 ? -20 : 0;
            w.append(svg('text', { x: lx.toFixed(1), y: (ly + dy).toFixed(1), 'text-anchor': anchor, class: 'lbl' }, a.label));
            w.append(svg('text', { x: lx.toFixed(1), y: (ly + dy + 22).toFixed(1), 'text-anchor': anchor, class: 'num' + (low.has(a.key) ? ' low' : '') }, v == null ? '–' : String(v)));
        });
        const set = Object.values(vals).filter(v => v != null);
        w.append(svg('circle', { cx, cy, r: 38, fill: 'var(--bg-card)', stroke: 'rgba(255,255,255,0.14)' }));
        w.append(svg('text', { x: cx, y: cy + 6, 'text-anchor': 'middle', class: 'center' }, set.length ? fmt(set.reduce((s, v) => s + v, 0) / set.length) : '–'));
        w.append(svg('text', { x: cx, y: cy + 24, 'text-anchor': 'middle', class: 'center-sub' }, 'rata-rata'));
        $('wheelDate').textContent = nice(day);
        $('wheelAvg').textContent = set.length === AREAS.length ? 'Semua elemen sudah diberi skor.'
            : set.length ? `${AREAS.length - set.length} elemen belum diberi skor.` : 'Belum ada skor untuk hari ini. Geser slider di sebelah kanan.';
    }

    // ---------- bars ("a low score is contagious") ----------
    function drawBars(vals) {
        const b = $('bars'); b.replaceChildren();
        const base = 196, top = 34, H = base - top, slot = 440 / AREAS.length, bw = 36;
        const low = lowestKeys(vals);
        const rope = [];
        AREAS.forEach((a, i) => {
            const x = 20 + i * slot + (slot - bw) / 2, v = vals[a.key];
            b.append(svg('rect', { x, y: top, width: bw, height: H, rx: 4, fill: 'none', stroke: 'rgba(255,255,255,0.18)', 'stroke-dasharray': '4 4' }));
            if (v != null) {
                const h = H * v / 10;
                b.append(svg('rect', { x, y: base - h, width: bw, height: h, rx: 4, fill: a.color, 'fill-opacity': 0.9, stroke: low.has(a.key) ? DANGER : 'none', 'stroke-width': 2 }));
                rope.push([x + bw / 2, base - h]);
                b.append(svg('text', { x: x + bw / 2, y: base - h - 8, 'text-anchor': 'middle', class: 'v' + (low.has(a.key) ? ' low' : '') }, String(v)));
                if (low.has(a.key)) {
                    const ax = x + bw / 2;
                    b.append(svg('path', { d: `M${ax} ${top + 4}V${base - h - 26}M${ax - 6} ${base - h - 32}L${ax} ${base - h - 24}L${ax + 6} ${base - h - 32}`, fill: 'none', stroke: DANGER, 'stroke-width': 2, 'stroke-linecap': 'round' }));
                }
            } else {
                b.append(svg('text', { x: x + bw / 2, y: base - 8, 'text-anchor': 'middle' }, '–'));
            }
            b.append(svg('text', { x: x + bw / 2, y: base + 18, 'text-anchor': 'middle' }, a.id));
        });
        if (rope.length > 1) b.append(svg('polyline', { points: rope.map(p => p.map(n => n.toFixed(1)).join(',')).join(' '), fill: 'none', stroke: ROPE, 'stroke-width': 2, 'stroke-dasharray': '6 3' }));
        b.append(svg('line', { x1: 14, x2: 466, y1: base, y2: base, stroke: 'rgba(255,255,255,0.2)' }));

        const ft = $('focusText'); ft.replaceChildren();
        if (low.size) {
            const names = AREAS.filter(a => low.has(a.key)).map(a => `${a.label} (${a.id})`).join(', ');
            ft.append('Fokus: ', el('b', { text: names }), ` dengan skor ${vals[[...low][0]]}. Perbaiki ini dulu, karena skor terendah ikut menarik elemen lain.`);
        } else {
            ft.textContent = Object.values(vals).some(v => v != null) ? 'Belum ada elemen yang tertinggal.' : 'Beri skor untuk melihat elemen yang perlu perhatian.';
        }
    }

    // ---------- 7-day averages ----------
    function avgOver(area, from, to) {
        const xs = [];
        for (let d = from; d <= to; d = addDays(d, 1)) { const s = byDay[d] && byDay[d][area]; if (s) xs.push(s.score); }
        return xs.length ? xs.reduce((s, v) => s + v, 0) / xs.length : null;
    }
    function drawAverages() {
        const box = $('avgList'); box.replaceChildren();
        const from = addDays(day, -6), pFrom = addDays(day, -13), pTo = addDays(day, -7);
        for (const a of AREAS) {
            const now = avgOver(a.key, from, day), prev = avgOver(a.key, pFrom, pTo);
            const d = now != null && prev != null ? now - prev : null;
            const fill = el('span'); fill.style.width = now != null ? (now * 10) + '%' : '0'; fill.style.background = a.color;
            box.append(el('div', { class: 'lw-avg-row' },
                el('span', { class: 'lw-avg-name', text: a.label }),
                el('div', { class: 'lw-avg-bar' }, fill),
                el('span', { class: 'lw-avg-num', text: fmt(now) }),
                el('span', { class: 'lw-avg-delta' + (d == null || Math.abs(d) < 0.05 ? '' : d > 0 ? ' good' : ' bad'), text: d == null ? '' : (d > 0 ? '+' : '') + fmt(d) })));
        }
    }

    // ---------- 30-day trends ----------
    function drawTrends() {
        const box = $('trends'); box.replaceChildren();
        const days = Array.from({ length: 30 }, (_, i) => addDays(day, i - 29));
        const W = 220, Hh = 64, padY = 6;
        const X = (i) => 4 + i * (W - 8) / 29, Y = (v) => Hh - padY - (v - 1) / 9 * (Hh - 2 * padY);
        for (const a of AREAS) {
            const s = svg('svg', { viewBox: `0 0 ${W} ${Hh}`, preserveAspectRatio: 'none', role: 'img', 'aria-label': `Tren 30 hari ${a.label}` });
            [1, 5, 10].forEach(v => s.append(svg('line', { x1: 0, x2: W, y1: Y(v), y2: Y(v), class: 'grid-line' })));
            let d = '', pen = false, last = null;
            days.forEach((dd, i) => {
                const sc = byDay[dd] && byDay[dd][a.key];
                if (!sc) { pen = false; return; }
                d += (pen ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(sc.score).toFixed(1);
                pen = true; last = sc.score;
                s.append(svg('circle', { cx: X(i).toFixed(1), cy: Y(sc.score).toFixed(1), r: 2.2, fill: a.color }));
            });
            if (d) s.prepend(svg('path', { d, fill: 'none', stroke: a.color, 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke' }));
            box.append(el('div', { class: 'lw-trend' },
                el('div', { class: 'lw-trend-head' }, el('span', { text: `${a.label} · ${a.id}` }), el('b', { text: last == null ? '–' : String(last) })),
                s));
        }
    }

    // ---------- form ----------
    function healthHint() {
        if (!fitness) return null;
        const kcal = fitness.food.filter(f => f.date === day).reduce((s, f) => s + (f.calories || 0), 0);
        const wo = fitness.workout.filter(w => w.date === day).length;
        if (!kcal && !wo) return 'Body & Fuel: belum ada catatan makanan atau latihan untuk hari ini.';
        return `Body & Fuel: ${fmt(kcal, 0)} kkal tercatat · ${wo} latihan`;
    }
    function drawForm() {
        const rows = $('scoreRows'); rows.replaceChildren();
        for (const a of AREAS) {
            const f = form[a.key];
            const val = el('span', { class: 'lw-val' + (f.set ? '' : ' unset'), text: f.set ? String(f.score) : '–' });
            const range = el('input', { class: f.set ? '' : 'unset', type: 'range', min: '1', max: '10', step: '1', value: String(f.score), 'aria-label': `Skor ${a.label} (${a.id}), 1 sampai 10` });
            range.addEventListener('input', () => {
                f.score = Number(range.value); f.set = true;
                val.textContent = range.value; val.classList.remove('unset'); range.classList.remove('unset');
                $('scoreErr').textContent = '';
                drawWheel(current()); drawBars(current());
            });
            const note = el('input', { type: 'text', class: 'lw-note', maxlength: '200', placeholder: 'Catatan singkat (opsional)', 'aria-label': `Catatan ${a.label}` });
            note.value = f.note;
            note.addEventListener('input', () => { f.note = note.value; });
            const dot = el('span', { class: 'lw-dot' }); dot.style.background = a.color;
            const row = el('div', { class: 'lw-row' },
                el('div', { class: 'lw-row-head' }, dot, el('span', { class: 'lw-name' }, a.label, el('small', { text: a.id })), val),
                range);
            if (a.key === 'health') { const h = healthHint(); if (h) row.append(el('div', { class: 'lw-hint', text: h })); }
            row.append(note);
            rows.append(row);
        }
        const saved = byDay[day];
        $('formState').textContent = saved ? `tersimpan · ${Object.keys(saved).length}/${AREAS.length} elemen` : 'belum diisi';
    }

    $('scoreForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const scores = {};
        for (const a of AREAS) if (form[a.key].set) scores[a.key] = { score: form[a.key].score, note: form[a.key].note.trim() };
        if (!Object.keys(scores).length) { $('scoreErr').textContent = 'Geser minimal satu slider untuk memberi skor.'; return; }
        const btn = e.submitter; if (btn) btn.disabled = true;
        try {
            await api('POST', '/api/life-wheel', { date: day, scores });
            toast('Skor tersimpan');
            await load();
        } catch (err) { $('scoreErr').textContent = err.message; }
        finally { if (btn) btn.disabled = false; }
    });

    // ---------- day navigation ----------
    function setDay(d) {
        if (!d || d > TODAY) d = TODAY;
        day = d; resetForm(); render();
    }
    $('day').max = TODAY;
    $('day').addEventListener('change', () => setDay($('day').value));
    $('prevDay').addEventListener('click', () => setDay(addDays(day, -1)));
    $('nextDay').addEventListener('click', () => setDay(addDays(day, 1)));
    $('todayBtn').addEventListener('click', () => setDay(TODAY));

    function render() {
        $('day').value = day;
        $('nextDay').disabled = day >= TODAY;
        drawForm();
        drawWheel(current());
        drawBars(current());
        drawAverages();
        drawTrends();
    }

    load().catch(err => toast(err.message));
})();
