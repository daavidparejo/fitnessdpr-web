/* FitnessDPR: compartir y "Subir a story" (lo usan la portada y las fichas) */
(() => {
const SITE = 'https://fitnessdpr.com';
const MES = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'];
const norm = v => String(v ?? '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/\s+/g, '');
const en = () => document.documentElement.lang === 'en';

function toast(m) {
  let t = document.getElementById('fdpr-toast');
  if (!t) { t = document.createElement('div'); t.id = 'fdpr-toast'; document.body.appendChild(t); }
  t.textContent = m; t.className = 'show';
  clearTimeout(toast.t); toast.t = setTimeout(() => t.className = '', 2800);
}

/* ---- compartir enlace ---- */
async function share(p, url) {
  const who = p.jugador || p.equipo || 'FitnessDPR';
  const title = who + (p.tipo ? ' · ' + p.tipo : '');
  const text = en() ? title + ' (FitnessDPR collection)' : title + ' (colección FitnessDPR)';
  if (navigator.share) { try { await navigator.share({title, text, url}); } catch (e) {} return; }
  try { await navigator.clipboard.writeText(url); toast(en() ? 'Link copied' : 'Enlace copiado'); }
  catch (e) { window.open('https://wa.me/?text=' + encodeURIComponent(text + ' ' + url), '_blank', 'noopener'); }
}

/* ---- imagen para story (1080x1920) ---- */
const load = src => new Promise((ok, ko) => { const i = new Image(); i.onload = () => ok(i); i.onerror = ko; i.src = src; });
function cover(ctx, img, x, y, w, h) {
  const k = Math.max(w / img.width, h / img.height), sw = w / k, sh = h / k;
  ctx.drawImage(img, (img.width - sw) / 2, (img.height - sh) / 2, sw, sh, x, y, w, h);
}
function rr(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.roundRect ? ctx.roundRect(x, y, w, h, r) : ctx.rect(x, y, w, h); }
function fit(ctx, text, max, size, weight, family) {
  let s = size; do { ctx.font = `${weight} ${s}px ${family}`; s -= 4; } while (ctx.measureText(text).width > max && s > 28);
  return ctx.font;
}
const fecha = p => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(p.fecha || ''); return m ? `${m[3]}/${m[2]}/${m[1]}` : (p.temporada || ''); };
function division(p) {
  const sec = ['Bufandas', 'Compradas'].includes(p.seccion) ? '' : (p.seccion === 'Otros (fútbol base y regional)' ? 'Fútbol base y regional' : p.seccion || '');
  const comp = p.competicion || '';
  if (!sec) return comp;
  if (!comp || norm(comp) === norm(sec)) return sec;
  return sec + ' · ' + comp;
}

async function story(p, fmt) {
  const post = fmt === 'post';
  const btn = document.activeElement; if (btn && btn.tagName === 'BUTTON') btn.disabled = true;
  try {
    const D = '"Barlow Condensed","Arial Narrow",sans-serif', B = 'Inter,system-ui,sans-serif';
    try { await Promise.all(['800 100px "Barlow Condensed"', '600 50px "Barlow Condensed"', '600 40px Inter'].map(f => document.fonts.load(f))); } catch (e) {}
    // story 9:16 (1080x1920) o post 4:5 (1080x1350)
    const W = 1080, H = post ? 1350 : 1920, c = document.createElement('canvas'); c.width = W; c.height = H;
    const L = post
      ? {logoY: 36, logoH: 60, top: 120, ph: 720, nameGap: 92, name: 92, l1: 52, l2: 44, l3: 38, gap: 16, pillH: 84, pillY: H - 124, url: false}
      : {logoY: 70, logoH: 78, top: 200, ph: 900, nameGap: 130, name: 112, l1: 60, l2: 50, l3: 44, gap: 26, pillH: 104, pillY: H - 230, url: true};
    const ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(W * .85, 0, 50, W * .85, 0, H * .9);
    g.addColorStop(0, '#1d2a0c'); g.addColorStop(.6, '#121518'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // logo
    try { const lg = await load('/assets/wordmark.webp'); const lw = lg.width * L.logoH / lg.height; ctx.drawImage(lg, (W - lw) / 2, L.logoY, lw, L.logoH); } catch (e) {}
    // fotos
    const ids = (p.fotos || []).slice(0, 2), imgs = [];
    for (const id of ids) { try { imgs.push(await load('/fotos/' + encodeURIComponent(id) + '.jpg')); } catch (e) {} }
    const top = L.top, ph = L.ph, one = post ? 580 : 780;
    const boxes = imgs.length >= 2 ? [[40, top, 490, ph], [550, top, 490, ph]] : imgs.length ? [[(W - one) / 2, top, one, ph]] : [];
    boxes.forEach(([x, y, w, h], i) => {
      ctx.save(); rr(ctx, x, y, w, h, 28); ctx.clip(); cover(ctx, imgs[i], x, y, w, h);
      ctx.translate(x + w / 2, y + h / 2); ctx.rotate(-24 * Math.PI / 180);
      ctx.font = `800 ${Math.round(w * .13)}px ${D}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillStyle = 'rgba(255,255,255,.28)'; ctx.fillText('@fitnessdpr', 0, 0); ctx.restore();
    });
    if (!boxes.length) { ctx.fillStyle = '#23272b'; rr(ctx, (W - one) / 2, top, one, ph, 28); ctx.fill(); }
    // textos
    ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    let y = top + ph + L.nameGap;
    const who = (p.jugador || p.equipo || '').toUpperCase();
    ctx.fillStyle = '#f4f5f3'; ctx.font = fit(ctx, who, 980, L.name, 800, D); ctx.fillText(who, W / 2, y);
    const lines = [
      [p.partido || (p.jugador ? p.equipo : ''), L.l1, 600, D, '#f4f5f3'],
      [division(p), L.l2, 600, D, '#9be02a'],
      [fecha(p), L.l3, 500, B, '#a6adb3'],
    ].filter(l => l[0]);
    y += post ? 6 : 30;
    for (const [t, s, w, f, col] of lines) { y += s + L.gap; ctx.fillStyle = col; ctx.font = fit(ctx, t, 980, s, w, f); ctx.fillText(t, W / 2, y); }
    // @fitnessdpr
    ctx.font = `800 ${Math.round(L.pillH * .62)}px ${D}`; const tag = '@fitnessdpr', tw = ctx.measureText(tag).width + 90;
    ctx.fillStyle = '#9be02a'; rr(ctx, (W - tw) / 2, L.pillY, tw, L.pillH, L.pillH / 2); ctx.fill();
    ctx.fillStyle = '#0c0f08'; ctx.textBaseline = 'middle'; ctx.fillText(tag, W / 2, L.pillY + L.pillH / 2 + 3); ctx.textBaseline = 'alphabetic';
    if (L.url) { ctx.fillStyle = '#a6adb3'; ctx.font = `500 34px ${B}`; ctx.fillText('fitnessdpr.com', W / 2, H - 70); }

    const blob = await new Promise(r => c.toBlob(r, 'image/jpeg', .9));
    const name = 'fitnessdpr-' + (post ? 'post-' : '') + (norm(p.jugador || p.equipo || 'story').replace(/[^a-z0-9]+/g, '-') || 'story') + '.jpg';
    const file = new File([blob], name, {type: 'image/jpeg'});
    if (navigator.canShare && navigator.canShare({files: [file]})) {
      try { await navigator.share({files: [file]}); } catch (e) {}
    } else {
      const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name;
      document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 4000);
      toast(en() ? 'Image downloaded: upload it to Instagram' : 'Imagen descargada: súbela a Instagram');
    }
  } catch (e) { toast(en() ? 'Could not create the image' : 'No se ha podido crear la imagen'); }
  finally { if (btn && btn.tagName === 'BUTTON') btn.disabled = false; }
}

window.FDPR = {SITE, share, story, post: p => story(p, 'post'), toast, _division: division, _fecha: fecha};
})();
