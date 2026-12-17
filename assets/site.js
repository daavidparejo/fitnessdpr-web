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
function contain(ctx, img, x, y, w, h) {
  // foto entera, sin recortar (mangas incluidas)
  const k = Math.min(w / img.width, h / img.height), dw = img.width * k, dh = img.height * k;
  ctx.drawImage(img, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh);
}
function rr(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.roundRect ? ctx.roundRect(x, y, w, h, r) : ctx.rect(x, y, w, h); }
function fit(ctx, text, max, size, weight, family) {
  let s = size; do { ctx.font = `${weight} ${s}px ${family}`; s -= 4; } while (ctx.measureText(text).width > max && s > 28);
  return ctx.font;
}
const fecha = p => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(p.fecha || ''); return m ? `${m[3]}/${m[2]}/${m[1]}` : (p.temporada || ''); };
function division(p) {
  const sec = ['Bufandas', 'Compradas'].includes(p.seccion) ? '' : (p.seccion === 'Otros (fútbol base y regional)' ? 'Amateur' : p.seccion || '');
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
      : {logoY: 190, logoH: 74, top: 300, ph: 800, nameGap: 108, name: 104, l1: 56, l2: 48, l3: 42, gap: 20, pillH: 96, pillY: 1500, url: true};
    const ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(W * .85, 0, 50, W * .85, 0, H * .9);
    g.addColorStop(0, '#1d2a0c'); g.addColorStop(.6, '#121518'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // logo
    try { const lg = await load((window.FDPR_LOGO && FDPR_LOGO()) || '/assets/wordmark.webp'); const lw = lg.width * L.logoH / lg.height; ctx.drawImage(lg, (W - lw) / 2, L.logoY, lw, L.logoH); } catch (e) {}
    // fotos
    const ids = (p.fotos || []).slice(0, 2), imgs = [];
    for (const id of ids) { try { imgs.push(await load(window.FDPR_PHOTO ? FDPR_PHOTO(id) : '/fotos/' + encodeURIComponent(id) + '.jpg')); } catch (e) {} }
    const top = L.top, ph = L.ph, one = post ? 580 : 780;
    const boxes = imgs.length >= 2 ? [[40, top, 490, ph], [550, top, 490, ph]] : imgs.length ? [[(W - one) / 2, top, one, ph]] : [];
    let bottom = boxes.length ? 0 : L.top + L.ph;
    boxes.forEach(([x, y, w, h], i) => {
      const im = imgs[i], k = Math.min(w / im.width, h / im.height), dw = im.width * k, dh = im.height * k;
      x += (w - dw) / 2; y += (h - dh) / 2; w = dw; h = dh; bottom = Math.max(bottom, y + h);
      ctx.save(); rr(ctx, x, y, w, h, 24); ctx.clip(); ctx.drawImage(im, x, y, w, h);
      ctx.translate(x + w / 2, y + h / 2); ctx.rotate(-24 * Math.PI / 180);
      ctx.font = `800 ${Math.round(w * .13)}px ${D}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillStyle = 'rgba(255,255,255,.28)'; ctx.fillText('@fitnessdpr', 0, 0); ctx.restore();
    });
    if (!boxes.length) { ctx.fillStyle = '#23272b'; rr(ctx, (W - one) / 2, top, one, ph, 28); ctx.fill(); }
    // textos
    ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    let y = (bottom || top + ph) + L.nameGap;
    const who = (p.jugador || p.equipo || '').toUpperCase();
    ctx.fillStyle = '#f4f5f3'; ctx.font = fit(ctx, who, 980, L.name, 800, D); ctx.fillText(who, W / 2, y);
    const lines = [
      [p.partido || (p.jugador ? p.equipo : ''), L.l1, 600, D, '#f4f5f3'],
      [division(p), L.l2, 600, D, '#9be02a'],
      [fecha(p), L.l3, 500, B, '#a6adb3'],
    ].filter(l => l[0]);
    y += post ? 6 : 14;
    for (const [t, s, w, f, col] of lines) { y += s + L.gap; ctx.fillStyle = col; ctx.font = fit(ctx, t, 980, s, w, f); ctx.fillText(t, W / 2, y); }
    // @fitnessdpr
    ctx.font = `800 ${Math.round(L.pillH * .62)}px ${D}`; const tag = '@fitnessdpr', tw = ctx.measureText(tag).width + 90;
    ctx.fillStyle = '#9be02a'; rr(ctx, (W - tw) / 2, L.pillY, tw, L.pillH, L.pillH / 2); ctx.fill();
    ctx.fillStyle = '#0c0f08'; ctx.textBaseline = 'middle'; ctx.fillText(tag, W / 2, L.pillY + L.pillH / 2 + 3); ctx.textBaseline = 'alphabetic';
    if (L.url) { ctx.fillStyle = '#a6adb3'; ctx.font = `500 34px ${B}`; ctx.fillText('fitnessdpr.com', W / 2, H - 200); }

    const blob = await new Promise(r => c.toBlob(r, 'image/jpeg', .9));
    const name = 'fitnessdpr-' + (post ? 'post-' : '') + (String(p.jugador || p.equipo || 'story').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'story') + '.jpg';
    const file = new File([blob], name, {type: 'image/jpeg'});
    if (window.FDPR_SAVE && await window.FDPR_SAVE(blob, name)) {
      // la vitrina de Claude guarda o comparte la imagen a su manera
    } else if (navigator.canShare && navigator.canShare({files: [file]})) {
      try { await navigator.share({files: [file]}); } catch (e) {}
    } else {
      const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name;
      document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 4000);
      toast(en() ? 'Image downloaded: upload it to Instagram' : 'Imagen descargada: súbela a Instagram');
    }
  } catch (e) { toast(en() ? 'Could not create the image' : 'No se ha podido crear la imagen'); }
  finally { if (btn && btn.tagName === 'BUTTON') btn.disabled = false; }
}

/* ---- botón único "Subir a Instagram" con desplegable Story / Post ---- */
let menuLock = 0;
function igMenu(btn, p) {
  if (Date.now() < menuLock) return;
  const old = document.getElementById('fdpr-menu');
  if (old) { old.remove(); if (old.dataset.for === btn.id) return; }
  const m = document.createElement('div');
  m.id = 'fdpr-menu'; m.dataset.for = btn.id; m.setAttribute('role', 'menu');
  const opt = (fmt, t, d) => `<button type="button" role="menuitem" data-f="${fmt}"><b>${t}</b><span>${d}</span></button>`;
  m.innerHTML = en()
    ? opt('story', 'Story', 'Vertical 9:16') + opt('post', 'Post', 'Feed 4:5')
    : opt('story', 'Story', 'Vertical 9:16') + opt('post', 'Post', 'Para el feed, 4:5');
  (btn.closest('dialog') || document.body).appendChild(m);
  const r = btn.getBoundingClientRect(), host = m.parentElement === document.body ? {left: -scrollX, top: -scrollY} : m.parentElement.getBoundingClientRect();
  m.style.left = Math.max(8, Math.min(r.left - host.left, (m.parentElement.clientWidth || innerWidth) - 228)) + 'px';
  m.style.top = (r.bottom - host.top + 6 + (m.parentElement === document.body ? 0 : m.parentElement.scrollTop)) + 'px';
  m.querySelectorAll('[data-f]').forEach(b => b.onclick = e => { e.stopPropagation(); m.remove(); menuLock = Date.now() + 2500; btn.blur(); story(p, b.dataset.f).finally(() => { menuLock = Date.now() + 800; }); });
  setTimeout(() => document.addEventListener('click', function off(e) { if (!m.contains(e.target)) { m.remove(); document.removeEventListener('click', off, true); } }, true));
}

// el botón "Colabora" de la cabecera lleva a la pestaña Colabora (el bloque de abajo no se ve en Tienda ni en Colabora)
document.addEventListener('click', e => {
  const b = e.target.closest && e.target.closest('button.social.hl');
  if (!b || !/Colabora/.test(b.textContent)) return;
  e.stopImmediatePropagation(); e.preventDefault(); location.hash = 'marcas';
}, true);

window.FDPR = {SITE, share, story, igMenu, post: p => story(p, 'post'), toast, _division: division, _fecha: fecha};
})();
