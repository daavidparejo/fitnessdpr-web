#!/usr/bin/env python3
"""Genera fitnessdpr.com a partir de la vitrina exportada (src/vitrina.html).

Uso:  python3 -I tools/build.py

Crea o actualiza, en la raíz del repo:
  index.html               portada (la vitrina con enlaces por camiseta, compartir, story, colabora...)
  camiseta/<slug>/         una página por pieza pública (para Google y para compartir)
  thumbs/<foto>.jpg        miniaturas de 600 px para la cuadrícula y las vistas previas
  assets/wordmark.*, assets/avatar.*  logo y foto sacados del HTML
  sitemap.xml, robots.txt
Necesita Pillow (pip install pillow). Las fotos grandes tienen que estar en fotos/<id>.jpg.
"""
import base64, datetime, hashlib, html, json, re, shutil, sys, unicodedata
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'src' / 'vitrina.html'
SITE = 'https://fitnessdpr.com'
FONTS = 'https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700;800&family=Inter:wght@400;500;600&display=swap'
THUMB_W = 600

E = lambda v: html.escape(str(v if v is not None else ''), quote=True)


def die(msg):
    sys.exit('build.py: ' + msg)


def grab(src, pattern, what):
    m = re.search(pattern, src, re.S)
    if not m:
        die('no encuentro ' + what + ' en src/vitrina.html')
    return m.group(1)


def slugify(s):
    s = unicodedata.normalize('NFD', str(s).lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def short_t(t):
    m = re.match(r'^(\d{4})/(\d{4})$', t or '')
    return f'{m[1][2:]}/{m[2][2:]}' if m else (t or '')


MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']


def fmt_date(iso):
    m = re.match(r'^(\d{4})-(\d\d)-(\d\d)$', iso or '')
    return f'{int(m[3])} {MESES[int(m[2]) - 1]} {m[1]}' if m else (iso or '')


def tipo_lbl(t):
    return re.sub('comprada', 'de tienda', str(t or ''), flags=re.I)


TIPO_EN = {'Camiseta de partido': 'Match shirt', 'Camiseta de entreno': 'Training shirt', 'Pantalón': 'Shorts', 'Botas': 'Boots',
           'Zapatillas': 'Trainers', 'Guantes': 'Gloves', 'Espinilleras': 'Shin pads', 'Tarjeta': 'Card',
           'Camiseta de árbitro': 'Referee shirt', 'Camiseta (edición especial)': 'Shirt (special edition)', 'Bufanda': 'Scarf',
           'Camiseta de tienda': 'Retail shirt', 'Camiseta de tienda (réplica)': 'Retail shirt (replica)', 'Otro': 'Item'}
SHEET_LBL = {'Otros (fútbol base y regional)': 'Amateur', 'Compradas': 'De tienda'}


def tab_of(p):
    return 'bufandas' if p.get('seccion') == 'Bufandas' else 'compradas' if p.get('seccion') == 'Compradas' else 'coleccion'


def year_key(p):
    m = re.search(r'(\d{4})', p.get('temporada') or '')
    return m[1] if m else (p.get('fecha') or '')[:4]


def recent_first(L):
    # mismo orden que la portada: año de temporada, fecha, id (lo más reciente primero)
    return sorted(L, key=lambda p: (year_key(p), p.get('fecha') or '', str(p.get('id') or '')), reverse=True)


def id_key(p):
    i = str(p.get('id') or '')
    m = re.match(r'^p(\d+)$', i)
    return (0, int(m[1]), '') if m else (1, 0, i)


def make_slugs(pieces):
    """jugador -> nombre-jugador; sin jugador -> tipo-equipo. Si se repite, la pieza más antigua
    se queda el nombre corto y las demás añaden equipo, tipo, temporada o un número."""
    used, out = set(), {}
    for p in sorted(pieces, key=id_key):
        eq, tp, te = slugify(p.get('equipo') or ''), slugify(tipo_lbl(p.get('tipo') or 'pieza')), slugify(p.get('temporada') or '')
        if p.get('jugador'):
            base = slugify(p['jugador'])
            if base.isdigit():
                base = f'{eq}-{base}'
            cands = [base, f'{base}-{eq}', f'{base}-{eq}-{te}']
        else:
            base = f'{tp}-{eq}'.strip('-') or 'pieza'
            cands = [base, f'{base}-{te}', f"{base}-{te}-{slugify(p.get('partido') or p.get('info') or '')}"]
        cands = [re.sub(r'-+', '-', c).strip('-') for c in cands]
        s = next((c for c in cands if c and c not in used), None)
        n = 2
        while not s:
            if f'{base}-{n}' not in used:
                s = f'{base}-{n}'
            n += 1
        used.add(s)
        out[p['id']] = s
    return out


def patch(code, old, new, what, regex=False):
    if regex:
        code2, n = re.subn(old, lambda m: new, code, count=1)
    else:
        if new in code:  # ya aplicado (la vitrina de Claude ya lleva este cambio)
            return code
        n = code.count(old)
        code2 = code.replace(old, new, 1)
    if n != 1:
        die(f'no puedo aplicar el cambio "{what}" (encontrado {n} veces). ¿Ha cambiado el código de la vitrina?')
    return code2


EXTRA_CSS = r'''
#fdpr-menu{position:absolute;z-index:1001;width:220px;background:#191c1f;color:#f4f5f3;border:1px solid #2e3337;border-radius:12px;padding:6px;box-shadow:0 12px 36px rgba(0,0,0,.35);display:grid;gap:4px}
#fdpr-menu button{all:unset;cursor:pointer;display:grid;gap:2px;padding:10px 12px;border-radius:8px;font-family:Inter,system-ui,sans-serif}
#fdpr-menu button:hover,#fdpr-menu button:focus-visible{background:#2a3036}
#fdpr-menu b{font-size:16px;font-weight:700}
#fdpr-menu span{font-size:13px;color:#a6adb3}
.ftoggle{display:none}
.geo-also{display:block;width:100%;margin:0 0 12px;font:600 15px var(--body);padding:11px 14px;border-radius:10px;border:1px solid var(--accent);background:transparent;color:var(--fg);cursor:pointer;text-align:left}
footer{text-align:center}
footer .socials{justify-content:center}
@media (max-width:600px){footer .socials{display:grid;grid-template-columns:1fr 1fr;gap:8px}footer .socials .social{justify-content:center}footer .socials .social:first-child{grid-column:1/-1;justify-self:center}}
.dha{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}
.dha .btn{padding:8px 12px}
@media (max-width:600px){.dh{flex-wrap:wrap}.dh h2{flex-basis:100%;font-size:24px}.dha{width:100%}.dha .btn{flex:1 1 auto}}
.colab{margin:34px 0 0;padding:0}
.colab-in{background:radial-gradient(120% 120% at 100% 0%,#1d2a0c 0%,var(--ink) 65%);color:var(--ink-fg);border-radius:16px;padding:26px 24px;display:grid;gap:18px;grid-template-columns:1.6fr 1fr;align-items:center}
.colab h2{font:800 34px/1 var(--display);margin:0 0 6px;text-transform:uppercase;letter-spacing:.01em}
.colab h2 span{color:var(--accent)}
.colab .q{font-weight:600;margin:0 0 8px;color:var(--accent)}
.colab p{margin:0 0 10px;color:var(--ink-muted);line-height:1.5;max-width:62ch}
.colab ul{display:flex;gap:8px;flex-wrap:wrap;list-style:none;margin:6px 0 0;padding:0}
.colab li{border:1px solid var(--ink-line);border-radius:999px;padding:5px 12px;font-size:13px;color:var(--ink-fg)}
.colab-btns{display:grid;gap:10px}
.colab-btns .btn{text-align:center;text-decoration:none;padding:12px 16px;font-size:15px;color:var(--ink-fg);border-color:var(--ink-line);background:transparent}
.colab-btns .btn.primary{color:var(--accent-fg);background:var(--accent)}
@media (max-width:720px){.colab-in{grid-template-columns:1fr;padding:22px 18px}}
button.social{cursor:pointer}
#fdpr-toast{position:fixed;left:50%;bottom:calc(24px + env(safe-area-inset-bottom,0px));transform:translate(-50%,20px);background:#121518;color:#f4f5f3;padding:10px 16px;border-radius:10px;font:500 14px Inter,system-ui,sans-serif;opacity:0;pointer-events:none;transition:.2s;z-index:1000;box-shadow:0 8px 30px rgba(0,0,0,.3)}
#fdpr-toast.show{opacity:1;transform:translate(-50%,0)}
#fdpr-lang{position:absolute;top:calc(12px + env(safe-area-inset-top,0px));right:calc(12px + env(safe-area-inset-right,0px));z-index:50;font:700 12px Inter,system-ui,sans-serif;letter-spacing:.06em;padding:6px 10px;border-radius:999px;border:1px solid rgba(255,255,255,.25);background:rgba(18,21,24,.75);color:#f4f5f3;cursor:pointer;backdrop-filter:blur(6px)}
#fdpr-lang:hover{border-color:#9be02a}
.noscript-list{padding:20px}
/* lectura fácil: botones de la ficha claros y ligas a la vista, sin agrandar la portada */
dl.facts dt{font-size:13px}
dl.facts dd{font-size:16px}
.sports{flex-wrap:wrap}
/* fila Matchworn / Bufandas / De tienda / Mapa dentro de Colección */
.kinds{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;margin:14px 0 8px}
.kinds .kind{font:700 15px/1 var(--display);text-transform:uppercase;letter-spacing:.04em;padding:8px 6px;border-radius:10px;border:2px solid var(--line);background:var(--surface);color:var(--fg);cursor:pointer;display:flex;align-items:baseline;justify-content:center;gap:6px}
.kinds .kind span{font:600 11px var(--body);opacity:.6}
.kinds .kind[aria-pressed="true"]{background:var(--ink);color:var(--ink-fg);border-color:var(--ink)}
.kinds .kind[aria-pressed="true"] span{color:var(--accent);opacity:1}
@media (max-width:600px){.kinds{gap:5px;margin:10px 0 4px}.kinds .kind{font-size:11px;padding:7px 2px;border-radius:8px;flex-direction:column;align-items:center;gap:1px}.kinds .kind span{font-size:10px}
  nav.tabs .wrap{justify-content:space-around}}
/* subcategorías de Matchworn en una sola fila */
#sheets.sheets{display:flex!important;flex-wrap:nowrap!important;overflow-x:auto!important;scrollbar-width:none;gap:5px!important}
#sheets.sheets::-webkit-scrollbar{display:none}
#sheets .sheet{flex:none!important;padding:5px 10px!important;border-radius:999px!important;display:flex!important;align-items:baseline;gap:5px!important}
#sheets .sheet .y{font-size:15px!important;white-space:nowrap}
#sheets .sheet .c{font-size:11.5px!important}
@media (max-width:600px){#sheets.sheets{margin:0 -16px 10px!important;padding:0 16px 2px!important}#sheets .sheet{padding:4px 9px!important}#sheets .sheet .y{font-size:13px!important}#sheets .sheet .c{font-size:10.5px!important}}
/* pestaña Marcas */
body:has(#marcas:not([hidden])) #colab{display:none}
.marcas{padding:10px 0 20px}
.mk-hero{background:radial-gradient(120% 120% at 100% 0%,#1d2a0c 0%,var(--ink) 65%);color:var(--ink-fg);border-radius:16px;padding:28px 26px;margin-top:16px}
.mk-hero .k{font:700 14px var(--display);letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}
.mk-hero h2{font:800 44px/1 var(--display);text-transform:uppercase;margin:6px 0 10px}.mk-hero h2 span{color:var(--accent)}
.mk-hero p{margin:0;color:var(--ink-muted);max-width:60ch;line-height:1.5}
.mk-live{display:inline-flex;align-items:center;gap:8px;margin-top:16px;padding:7px 13px;border-radius:999px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);font-size:13px;font-weight:600;color:var(--ink-fg)}
.mk-live i{width:8px;height:8px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 0 var(--accent);animation:mkp 2s infinite}
@keyframes mkp{0%{box-shadow:0 0 0 0 rgba(118,193,26,.6)}70%{box-shadow:0 0 0 9px rgba(118,193,26,0)}100%{box-shadow:0 0 0 0 rgba(118,193,26,0)}}
.mk-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:12px}
.mk-stats > div{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:14px 16px}
.mk-stats b{display:block;font:800 36px/1 var(--display);color:var(--accent-text)}.mk-stats span{font-size:12.5px;color:var(--muted)}
.mk-t{display:flex;align-items:baseline;gap:10px;font:800 24px var(--display);text-transform:uppercase;margin:26px 0 10px}.mk-t small{font:700 11px var(--display);letter-spacing:.14em;color:var(--muted)}
.mk-list{display:grid;grid-template-columns:minmax(0,1fr);gap:10px}
.mk-row{display:flex;align-items:center;gap:16px;padding:16px 18px;border-radius:var(--r);background:var(--surface);border:1px solid var(--line);color:inherit;text-decoration:none;transition:transform .15s,border-color .15s}
.mk-row:hover{transform:translateY(-2px);border-color:var(--accent-text)}
.mk-row .n{font:800 26px/1 var(--display);color:var(--muted);min-width:34px}
.mk-row .tx{flex:1;min-width:0}.mk-row h4{overflow-wrap:anywhere;margin:0 0 3px;font-size:16.5px;font-weight:700}.mk-row p{margin:0;font-size:13.5px;color:var(--muted);line-height:1.4}
.mk-row .go{flex:none;width:36px;height:36px;border-radius:50%;display:grid;place-items:center;background:var(--ink);color:var(--ink-fg);font-size:17px}
.mk-row.dark{background:var(--ink);border-color:rgba(118,193,26,.45);color:var(--ink-fg)}.mk-row.dark p{color:var(--ink-muted)}.mk-row.dark .n{color:var(--accent)}.mk-row.dark .go{background:var(--accent);color:var(--accent-fg)}
.mk-row.mail h4{overflow-wrap:normal;word-break:normal}
.mk-row.lime{background:rgba(118,193,26,.14);border-color:rgba(118,193,26,.5)}.mk-row.lime .go{background:var(--accent);color:var(--accent-fg)}
.mk-row{font:inherit;text-align:left;width:100%;cursor:pointer}
.mk-form{display:grid;gap:12px;padding:20px;border-radius:var(--r);background:var(--surface);border:1px solid var(--accent-text)}
.mk-form h4{margin:0;font:800 22px var(--display);text-transform:uppercase}
.mk-form label{display:grid;gap:6px;font-size:13.5px;font-weight:600}
.mk-form input,.mk-form select,.mk-form textarea{font:inherit;font-weight:400;font-size:15px;padding:11px 13px;border-radius:10px;border:1px solid var(--line);background:var(--bg,transparent);color:inherit;width:100%;box-sizing:border-box}
.mk-f2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.mk-send{font:inherit;font-weight:700;font-size:16px;padding:14px;border:0;border-radius:999px;background:var(--ink);color:var(--ink-fg);cursor:pointer}.mk-send:hover{background:var(--accent);color:var(--accent-fg)}
.mk-fnote{margin:0;text-align:center;font-size:12.5px;color:var(--muted)}
@media (max-width:600px){.mk-f2{grid-template-columns:1fr}}
.mk-back{justify-self:start;font:inherit;font-weight:600;font-size:14px;padding:8px 14px;border-radius:999px;border:1px solid var(--line);background:transparent;color:inherit;cursor:pointer}
.mk-fk{font:700 13px var(--display);letter-spacing:.14em;text-transform:uppercase;color:var(--accent-text)}.mk-fi{margin:-6px 0 4px;color:var(--muted)}
body.mk-page #marcas > :not(#mk-form){display:none!important}
body.mk-page .mk-form{margin-top:16px;max-width:760px;padding:26px}
body.mk-page .mk-form h4{font-size:34px}
.tn-gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
.tn-gal figure{margin:0;border-radius:var(--r);overflow:hidden;background:var(--surface);border:1px solid var(--line)}.tn-gal img{display:block;width:100%;aspect-ratio:4/5;object-fit:cover}.tn-gal figcaption{padding:10px 12px;font-weight:600;font-size:14px}
.tn-subs{margin:6px 0 4px;grid-template-columns:repeat(3,minmax(0,1fr))!important;max-width:560px}.tn-sub-txt{margin:6px 0 12px;color:var(--muted)}
.tn-grid .tn-gal{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;max-width:820px}
.tn-more{display:block;margin:14px auto 0;font-family:inherit;font-weight:700;font-size:15px;padding:12px 22px;border-radius:999px;border:0;background:var(--ink);color:var(--ink-fg);cursor:pointer}.tn-more:hover{background:var(--accent);color:var(--accent-fg)}
.tn-lb{position:fixed;inset:0;z-index:1000;background:rgba(0,0,0,.88);display:grid;place-items:center;align-content:center;gap:10px;padding:20px;cursor:zoom-out}.tn-lb img{max-width:100%;max-height:82vh;border-radius:10px}.tn-lb p{margin:0;color:#fff;font-weight:700}
@media (max-width:600px){.tn-grid .tn-gal{gap:6px}.tn-grid .tn-gal figcaption{font-size:11.5px;padding:6px 7px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.tn-gal figcaption{font-size:12.5px;padding:7px 9px}}
.tn-soon{padding:28px 18px;border-radius:var(--r);border:1px dashed var(--line);text-align:center;color:var(--muted);font-weight:600}
.mk-fsub{font-size:12.5px;font-weight:400;opacity:.7}.mk-form input[type=file]{padding:9px}.in-hero h2{font-size:40px}.in-hero .mk-live{margin-bottom:14px}
.in-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:16px 0 8px}
.in-card{all:unset;box-sizing:border-box;cursor:pointer;display:flex;flex-direction:column;background:var(--card,#fff);border:1px solid var(--line);border-radius:16px;overflow:hidden;transition:transform .15s,box-shadow .15s}
.in-card:hover{transform:translateY(-2px);box-shadow:0 10px 28px rgba(0,0,0,.10)}.in-card:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.in-img{display:block;aspect-ratio:4/3;overflow:hidden;background:#ddd}.in-img img{width:100%;height:100%;object-fit:cover;display:block}
.in-tx{display:flex;flex-direction:column;gap:6px;padding:16px 18px 18px;flex:1}.in-tx .n{font:800 15px var(--display);color:var(--accent-text)}
.in-tx h3{font:800 26px/1 var(--display);text-transform:uppercase;margin:0}.in-tx p{margin:0;font-size:14.5px;opacity:.8;line-height:1.45}
.in-btn{margin-top:auto;padding-top:10px;font-weight:700;font-size:15px;color:var(--accent-text)}
.in-card.dark{background:radial-gradient(120% 120% at 100% 0%,#1d2a0c 0%,var(--ink) 65%);color:var(--ink-fg);border-color:transparent}.in-card.dark .in-tx{justify-content:flex-start;padding-top:22px}.in-card.dark .n,.in-card.dark .in-btn{color:var(--accent)}
.in-st{display:block;font-size:14px;line-height:1.7;margin-top:8px;opacity:.95}.in-st b{font:800 22px var(--display);color:var(--accent);margin-right:4px}
@media (max-width:760px){.in-grid{grid-template-columns:1fr}.in-img{aspect-ratio:16/10}.in-hero h2{font-size:34px}}
body:has(#col-teaser:not([hidden])) #board,body:has(#col-teaser:not([hidden])) #colab{display:none}
body.mk-page main > section:not(:has(.mk-form:not([hidden]), #tn-pd:not([hidden]))){display:none!important}
.in-jump{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}.in-jump button{all:unset;cursor:pointer;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.18);border-radius:999px;padding:9px 14px;font-weight:600;font-size:14.5px}.in-jump button:hover{background:rgba(255,255,255,.16)}
#inicio,#tienda,#col-teaser,#marcas,#contacto{scroll-margin-top:60px}#contacto{margin-top:28px}#tienda .mk-hero:first-child{margin-top:28px}#col-teaser{margin-top:28px}
.in-col{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.4fr);gap:0;background:var(--card,#fff);border:1px solid var(--line);border-radius:16px;overflow:hidden}
.in-col-img{position:relative;min-height:240px;background:#ddd}.in-col-img img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 30%;display:block}.in-col-tx{padding:20px 22px;display:flex;flex-direction:column;gap:14px}.in-col-tx p{margin:0;opacity:.8;line-height:1.5}
.in-nums{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}@media (max-width:600px){.in-nums{grid-template-columns:repeat(2,1fr)}}.in-nums div{border:1px solid var(--line);border-radius:12px;padding:10px 12px}.in-nums b{display:block;font:800 28px/1 var(--display);color:var(--accent-text)}.in-nums span{font-size:12.5px;opacity:.75}
.in-kinds{display:flex;flex-wrap:wrap;gap:6px}.in-kinds button{all:unset;cursor:pointer;border:1px solid var(--line);border-radius:999px;padding:7px 12px;font-size:14px;font-weight:600}.in-kinds button:hover{border-color:var(--accent)}
.in-all{align-self:flex-start}
@media (max-width:760px){.in-col{grid-template-columns:1fr}.in-col-img{min-height:0;aspect-ratio:16/10}}
.tn-merch{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:0;background:var(--surface,#fff);border:1px solid var(--line);border-radius:16px;overflow:hidden;margin-bottom:8px}
.tn-merch-img{display:grid;grid-template-columns:1fr 1fr;background:#fff}.tn-merch-img img{width:100%;aspect-ratio:1;object-fit:contain;display:block}
.tn-merch-tx{padding:20px 22px;display:flex;flex-direction:column;gap:8px;justify-content:center}.tn-merch-tx h4{font:800 26px/1 var(--display);text-transform:uppercase;margin:0}.tn-merch-tx p{margin:0;opacity:.8;line-height:1.5}
.tn-new{align-self:flex-start;background:var(--accent);color:#111;font:800 12px var(--display);letter-spacing:.1em;text-transform:uppercase;padding:4px 9px;border-radius:999px}
@media (max-width:760px){.tn-merch{grid-template-columns:1fr}}
.tn-trust{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 4px}.tn-trust span{border:1px solid var(--line);background:var(--surface,#fff);border-radius:999px;padding:7px 12px;font-size:13.5px;font-weight:600}
.tn-shop{display:grid;grid-template-columns:repeat(auto-fill,minmax(165px,1fr));gap:12px;max-width:900px}
.tn-prod{all:unset;box-sizing:border-box;cursor:pointer;background:var(--surface,#fff);border:1px solid var(--line);border-radius:14px;overflow:hidden;display:flex;flex-direction:column;transition:box-shadow .15s,transform .15s}.tn-prod:hover{box-shadow:0 10px 28px rgba(0,0,0,.1);transform:translateY(-2px)}.tn-prod:focus-visible{outline:3px solid var(--accent)}
.tn-prod-img{position:relative;display:block;aspect-ratio:1;background:#fff;overflow:hidden}.tn-prod-img img,.tn-pd-main img,.tn-pd-th img{width:100%;height:100%;object-fit:cover;display:block}img.tn-contain{object-fit:contain!important}
.tn-badge{position:absolute;top:10px;left:10px;background:var(--accent);color:#111;font:800 11px var(--display);letter-spacing:.1em;text-transform:uppercase;padding:4px 9px;border-radius:999px}
.tn-prod-tx{display:flex;flex-direction:column;gap:2px;padding:9px 11px 11px}.tn-prod-tx b{font:800 15.5px/1.05 var(--display);text-transform:uppercase}.tn-prod-tx small{font-size:13px;opacity:.75}
.tn-price{font-weight:700;font-size:13.5px;color:var(--accent-text)}.tn-see{font-size:13px;font-weight:700;margin-top:4px}
.tn-pd{margin-top:16px}.tn-pd-grid{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:26px;margin-top:14px}
.tn-pd-main{aspect-ratio:1;border-radius:16px;overflow:hidden;background:#fff;border:1px solid var(--line)}
.tn-pd-th{display:flex;gap:8px;margin-top:10px}.tn-pd-th button{all:unset;cursor:pointer;width:68px;height:68px;border-radius:10px;overflow:hidden;border:2px solid transparent;background:#fff}.tn-pd-th button[aria-pressed=true]{border-color:var(--accent)}
.tn-pd-info{display:flex;flex-direction:column;gap:12px}.tn-pd-info .tn-badge{position:static;align-self:flex-start}.tn-pd-info h2{font:800 38px/1 var(--display);text-transform:uppercase;margin:0}.tn-pd-info .tn-price{font-size:16px}.tn-pd-info p{margin:0;line-height:1.55;opacity:.85}
.tn-specs{margin:4px 0;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:var(--surface,#fff)}.tn-specs div{display:grid;grid-template-columns:130px 1fr;gap:10px;padding:10px 14px;border-top:1px solid var(--line)}.tn-specs div:first-child{border-top:0}.tn-specs dt{font-weight:700;font-size:13.5px}.tn-specs dd{margin:0;font-size:14px;opacity:.85}
@media (max-width:600px){.tn-shop{grid-template-columns:1fr 1fr 1fr;gap:7px}.tn-prod-tx{padding:7px 8px 9px}.tn-prod-tx b{font-size:12.5px}.tn-prod-tx small,.tn-see{display:none}.tn-price{font-size:11px}.tn-badge{font-size:9px!important;padding:2px 6px!important;top:5px!important;left:5px!important}.tn-pd-grid{grid-template-columns:1fr;gap:16px}.tn-pd-info h2{font-size:30px}.tn-specs div{grid-template-columns:105px 1fr}}
.tn-help{display:block;margin:14px 0 6px;padding:14px 16px;border-radius:12px;background:#e5f5d0;color:#173d00;text-decoration:none;font-size:14.5px}
.mk-more{border:1px solid var(--line);background:var(--surface,#fff);border-radius:14px;margin:0 0 10px;overflow:hidden}
.mk-more summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:auto 1fr auto;grid-template-rows:auto auto;column-gap:12px;align-items:center;padding:14px 16px}
.mk-more summary::-webkit-details-marker{display:none}.mk-more summary>span{grid-row:1/3;font-size:22px}.mk-more summary b{font-size:15.5px}.mk-more summary small{grid-column:2;opacity:.7;font-size:13px}
.mk-more summary::after{content:'+';grid-column:3;grid-row:1/3;font:700 22px var(--display);width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:var(--ink,#111);color:var(--accent)}
.mk-more[open] summary::after{content:'–'}.mk-more>div{padding:0 14px 14px}.mk-more .eq-h{display:none}.mk-more .mk-list{margin:0}
#h-links{display:none!important}
@media (max-width:600px){.hero{padding-bottom:12px!important}.hero p{margin-top:8px!important}}
.mk-hero{padding:20px 22px!important}.mk-hero h2{font-size:30px!important;margin:4px 0 8px!important}.mk-hero p{font-size:14.5px}.mk-hero .k{font-size:12.5px}.mk-travel h3{font-size:28px!important}
@media (max-width:600px){.mk-hero{padding:16px 18px!important}.mk-hero h2{font-size:25px!important}.mk-hero p{font-size:14px}.mk-travel h3{font-size:24px!important}}
.hero .avatar{width:64px!important;height:64px!important}.hero .wordmark{max-width:250px!important}.hero p{font-size:14px!important;max-width:62ch}.hero{padding-bottom:16px!important}
@media (max-width:600px){.hero .avatar{width:40px!important;height:40px!important;margin:0 9px 0 0!important}.hero .wordmark{max-width:175px!important}.hero p{font-size:12.5px!important;line-height:1.45!important;margin-top:6px!important}.hero .social.ico{width:32px!important;height:32px!important}.hero .social.ico svg{width:16px!important;height:16px!important}.hero{padding-top:calc(env(safe-area-inset-top,0px) + 10px)!important;padding-bottom:10px!important}}
#tienda > #tn-works{display:none}#tn-pd #tn-works{margin-top:28px}
.mk-gear{margin-top:12px}.mk-gear summary b{font-size:14.5px;line-height:1.3}.mk-gear .mk-eq{margin-top:4px}.mk-gear .eq-h{display:none!important}
.eq-has-foto{flex-direction:column;align-items:stretch}.eq-foto{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:10px;margin-bottom:10px}
.mk-reels{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;max-width:760px}
.mk-reel{position:relative;display:block;border-radius:14px;overflow:hidden;aspect-ratio:9/16;background:#111;color:#fff;text-decoration:none}
.mk-reel img{width:100%;height:100%;object-fit:cover;display:block}.mk-reel::after{content:'';position:absolute;inset:0;background:linear-gradient(transparent 55%,rgba(0,0,0,.85))}
.mk-reel b{position:absolute;left:10px;right:10px;bottom:10px;z-index:1;font-size:13px;line-height:1.3}
.mk-play{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);z-index:1;width:46px;height:46px;border-radius:50%;background:var(--accent);color:#111;display:grid;place-items:center;font-size:17px;padding-left:3px;box-sizing:border-box}
@media (max-width:600px){.mk-reels{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:10px;margin:0 -16px;padding:0 16px 4px}.mk-reel{flex:0 0 44%;scroll-snap-align:start}}
#marcas,#tienda,#col-teaser,#contacto{padding-top:4px!important;padding-bottom:6px!important;margin-top:8px!important}
section > .mk-hero:first-child{margin-top:4px!important}
.mk-t{margin:18px 0 8px!important}.mk-tape{margin-top:18px!important}.mk-travel{margin-top:16px!important}
.mk-allvid{display:inline-block;margin-top:10px;font-weight:700;color:var(--accent-text);text-decoration:none}
#contacto{display:none!important}.mk-row .n span{font-size:22px}
.mk-travel{padding:14px 16px!important;border-radius:14px!important}.mk-travel .k{font-size:11px!important}.mk-travel h3{font-size:22px!important;margin:2px 0 4px!important}.mk-travel p{font-size:13px!important;line-height:1.4!important;margin:0 0 8px!important}
.mk-trip{display:flex!important;flex-wrap:nowrap!important;overflow-x:auto;gap:6px!important;scrollbar-width:none}.mk-trip::-webkit-scrollbar{display:none}.mk-trip span{flex:none;padding:5px 10px!important;font-size:12.5px!important;white-space:nowrap}.mk-trip i{font-size:14px!important}
#tienda:not([hidden]){background:#e9f2da;box-shadow:0 0 0 100vmax #e9f2da;clip-path:inset(0 -100vmax);padding-top:22px!important;padding-bottom:24px!important;margin-top:22px!important}
body.mk-page #tienda{background:none;box-shadow:none;border-top:0;padding-top:4px!important;margin-top:0!important}
#col-teaser{margin-top:16px!important}
@media (max-width:600px){#kinds{flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:none}#kinds::-webkit-scrollbar{display:none}#kinds .kind{flex:none!important}}
@media (min-width:601px){.wrap{padding-left:max(32px,4vw,env(safe-area-inset-left,0px))!important;padding-right:max(32px,4vw,env(safe-area-inset-right,0px))!important;max-width:1680px!important}.tn-shop{max-width:none!important;grid-template-columns:repeat(auto-fill,minmax(170px,1fr))!important}}
.cr-int{font-size:14.5px;color:var(--muted);margin:4px 0 12px;max-width:62ch}.cr-dm{margin-bottom:14px}
.cr-items{padding:0 16px 14px}.cr-items p{margin:0 0 8px;font-size:13.5px;line-height:1.5}.cr-items b{font-weight:700}
.tn-sent{background:#e5f5d0;border:1px solid #9bd35a;color:#173d00;border-radius:12px;padding:12px 14px;margin:0 0 14px;font-size:14.5px}
.mk-ok{display:grid;gap:10px;justify-items:start}.mk-ok b{font:800 28px var(--display);text-transform:uppercase;color:var(--accent-text)}.mk-ok p{margin:0}
body:has(#tienda:not([hidden])) #colab{display:none}
body.mk-page #tienda > :not(#tn-form):not(#tn-pd){display:none!important}
.mk-send:disabled{opacity:.6;cursor:wait}
.mk-tape{overflow:hidden;margin:28px -4px 4px;background:var(--ink);color:var(--accent);transform:rotate(-1.2deg);border-radius:4px}
.mk-tape div{display:flex;width:max-content;animation:mkt 28s linear infinite}
.mk-tape span{padding:11px 0;font:800 15px var(--display);letter-spacing:.16em;text-transform:uppercase;white-space:nowrap}
@keyframes mkt{to{transform:translateX(-50%)}}
@media (prefers-reduced-motion:reduce){.mk-tape div,.mk-live i{animation:none}}
.mk-travel{display:block;margin-top:26px;padding:24px 22px;border-radius:16px;background:radial-gradient(120% 120% at 0% 100%,#1d2a0c 0%,var(--ink) 70%);color:var(--ink-fg);text-decoration:none;border:1px solid rgba(118,193,26,.35)}
.mk-travel .k{font:700 13px var(--display);letter-spacing:.14em;text-transform:uppercase;color:var(--accent)}
.mk-travel h3{font:800 38px/1 var(--display);text-transform:uppercase;margin:6px 0 8px}.mk-travel h3 span{color:var(--accent)}
.mk-travel p{margin:0 0 14px;color:var(--ink-muted);line-height:1.5;max-width:60ch}
.mk-trip{display:flex;flex-wrap:wrap;gap:8px}
.mk-trip span{display:inline-flex;align-items:center;gap:7px;padding:8px 13px;border-radius:999px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);font-weight:600;font-size:14px}.mk-trip i{font-style:normal;font-size:18px}
.mk-tbtn{display:flex;justify-content:space-between;align-items:center;margin-top:16px;padding:13px 16px;border-radius:12px;background:#fff;color:#111;font-weight:700;font-size:15px}
.mk-travel:hover .mk-tbtn{background:var(--accent);color:var(--accent-fg)}
.mk-soc{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.mk-soc a{display:flex;flex-direction:column;align-items:center;gap:6px;padding:18px 10px;border-radius:var(--r);background:var(--surface);border:1px solid var(--line);color:inherit;text-decoration:none;text-align:center}
.mk-soc a:hover{border-color:var(--accent-text)}
.mk-soc .ic{width:46px;height:46px;border-radius:13px;display:grid;place-items:center;color:#fff}.mk-soc .ic svg{width:24px;height:24px}
.mk-soc b{font-size:15px}.mk-soc span{font-size:12.5px;color:var(--muted)}
.mk-eq{margin-top:26px}.mk-eq .sec-h h2{font-size:24px}
.mk-btns{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
.mk-btns button,.mk-btns a{font-family:inherit;font-weight:600;font-size:14px;padding:13px;border-radius:var(--r);background:var(--surface);border:1px solid var(--line);color:inherit;cursor:pointer;text-align:center;text-decoration:none}
.mk-btns button:hover,.mk-btns a:hover{border-color:var(--accent-text)}
@media (max-width:760px){.mk-stats{grid-template-columns:1fr 1fr}.mk-hero{padding:20px 18px}.mk-hero h2{font-size:34px}.mk-stats b{font-size:28px}.mk-row{padding:14px;gap:12px}.mk-row .n{font-size:22px;min-width:26px}.mk-row h4{font-size:15.5px}.mk-row p{font-size:12.5px}.mk-row.mail h4{font-size:13px}.mk-soc{gap:8px}.mk-soc a{padding:14px 6px}}
/* pestaña Mi equipo */
.equipo{padding-bottom:10px}
.eq-h{display:flex!important}
.eq-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.eq-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:16px;display:flex;gap:14px;align-items:flex-start}
.eq-ico{flex:none;width:56px;height:56px;border-radius:14px;background:var(--ink);display:grid;place-items:center;font-size:30px;box-shadow:inset 0 0 0 1px var(--ink-line)}
.eq-tipo{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--accent-text);font-weight:600}
.eq-card h3{font:800 22px/1.05 var(--display);text-transform:uppercase;margin:2px 0 4px}
.eq-card p{margin:0;color:var(--muted);font-size:13.5px;line-height:1.4}
.eq-link{display:inline-block;margin-top:10px;text-decoration:none}
@media (max-width:600px){.eq-grid{grid-template-columns:1fr;gap:8px}.eq-card{padding:12px}.eq-ico{width:48px;height:48px;font-size:26px}.eq-card h3{font-size:19px}}
/* ordenador: la misma cabecera compacta que en el móvil */
@media (min-width:601px){
  .hero{padding-top:calc(env(safe-area-inset-top,0px) + 20px);padding-bottom:16px}
  .brandrow .avatar{width:88px;height:88px}
  .wordmark{max-width:340px}
  .hero p{margin-top:8px}
  .board{margin-top:14px}
  .board div{padding:8px 14px;display:flex;align-items:center;gap:10px}
  .board b{font-size:28px;flex:none}
  .board b small{font-size:14px!important}
  .board span{font-size:11px;margin-top:0;line-height:1.2}
  #v-list .sec-h{display:none}
  main.wrap{padding-top:16px}
  .summary .lead{display:none}
  .ftoggle{display:block;width:100%;margin:0 0 12px;font:600 15px var(--body);padding:10px 14px;border-radius:10px;border:1px solid var(--line);background:var(--surface);color:var(--fg);cursor:pointer;text-align:left}
  .ftoggle::after{content:"▾";float:right}
  #v-list.showf .ftoggle::after{content:"▴"}
  #v-list:not(.showf) .summary,#v-list:not(.showf) .filters{display:none}
  .sheets{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}
  .sheet{flex:none;padding:6px 14px;border-radius:999px;display:flex;align-items:baseline;gap:6px}
  .sheet .y{font-size:17px;white-space:nowrap}
  .sheet .c{font-size:13px}
  .sheet .c .w{display:none}
}
@media (max-width:600px){
  .sheets{flex-wrap:wrap;overflow:visible;margin:0 0 10px;padding:0;gap:6px}
  .sports{flex-wrap:wrap;overflow:visible;margin:0 0 10px;padding:0}
  /* cabecera compacta para que la colección se vea antes */
  .hero{padding-top:calc(env(safe-area-inset-top,0px) + 14px);padding-bottom:12px}
  .brandrow .avatar{width:46px;height:46px;margin:0 10px 0 0}
  .wordmark{max-width:230px}
  .hero p{font-size:13px;margin-top:8px;line-height:1.35}
  .socials{margin-top:8px}
  .hero .social.ico{width:34px;height:34px}
  .hero .social{font-size:13px;padding:6px 11px}
  .links{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
  .links .row{display:contents}
  .links h4{display:none}
  .links .social{font-size:13px;padding:6px 11px}
  .board{margin-top:10px}
  .board div{padding:6px 7px;display:flex;align-items:center;gap:5px}
  .board b{font-size:18px;flex:none}
  .board b small{font-size:10px!important}
  .board span{font-size:8.5px;margin-top:0;line-height:1.15}
  #v-list .sec-h{display:none}
  main.wrap{padding-top:10px}
  .summary .lead{display:none}
  .ftoggle{display:block;width:100%;margin:0 0 10px;font:600 15px var(--body);padding:10px 14px;border-radius:10px;border:1px solid var(--line);background:var(--surface);color:var(--fg);cursor:pointer;text-align:left}
  .ftoggle::after{content:"▾";float:right}
  #v-list.showf .ftoggle::after{content:"▴"}
  #v-list:not(.showf) .summary,#v-list:not(.showf) .filters{display:none}
  .sheets{gap:5px}
  .sheet{padding:4px 9px;gap:4px}
  .sheet .y{font-size:12.5px}
  .sheet .c{font-size:11px}
  .filters input,.filters select{font-size:15px}
  .hero .brandrow{padding-right:38px}
  #fdpr-lang{top:calc(8px + env(safe-area-inset-top,0px));right:8px;padding:5px 8px;font-size:11px}
}
'''

# código ISO numérico ("C" + código) o provincia INE (2 cifras), clave = equipo normalizado
EXTRA_COUNTRY = {"132": "Cabo Verde"}
EXTRA_TEAM_GEO = {
    "cabo verde": "C132", "hellas verona": "C380",
    "barca vs leverkusen": "08", "barca vs valencia": "08", "lleida": "25", "sevilla": "41",
    "malaga": "29", "madrid": "28", "bilbao": "48", "tenerife": "38",
    "deportivo de la coruna": "15", "espana": "C724", "laliga": "C724",
    "galatasaray": "C792", "sparta praga": "C203", "panathinaikos": "C300", "oporto": "C620",
    "ajax": "C528", "holanda": "C528", "england": "C826", "chelsea": "C826",
    "manchester": "C826", "tottenham": "C826", "sampdoria": "C380", "inter de milan": "C380",
    "milan": "C380", "napoli": "C380", "roma": "C380", "osterreich": "C040",
    "river vs boca": "C032", "colombia": "C170",
}

# pestaña "Mi equipo": lo que David usa para grabar. Para añadir algo, una línea más aquí.
EQUIPO = [
    {"icono": "📱", "nombre": "iPhone 17 Pro Max", "tipo": "Móvil", "uso": "Con él grabo todos los vídeos"},
    {"icono": "💻", "nombre": "MacBook Air 15\"", "tipo": "Portátil", "uso": "Donde edito los vídeos"},
    {"icono": "🎥", "nombre": "Hohem iSteady X3 SE+", "tipo": "Estabilizador", "uso": "Para que las tomas salgan estables"},
    {"icono": "🎙️", "nombre": "Hollyland Lark M2", "tipo": "Micrófono inalámbrico", "uso": "Para que se me oiga bien"},
    {"icono": "🎧", "nombre": "Mi rincón de grabación", "tipo": "Espacio para podcast y entrevistas", "uso": "Un sitio preparado para grabar podcasts, entrevistas y charlas con invitados"},
]

# cromos Adrenalyn que le faltan a David (29 dic 2026, de su lista CROMOS.pages): t = álbum, f = cuántos faltan, l = [grupo, cromos]
CROMOS = [
 {
  "t": "Adrenalyn LaLiga 2009/2010",
  "f": "28",
  "l": [
   [
    "Barça",
    "Abidal 62, Ibrahimovic 71"
   ],
   [
    "Villareal",
    "Cazorla 319"
   ],
   [
    "Idolos",
    "Valdes 384, Puyol 385, Lopo 386, Casquero 389, Raul 390, Higuain 391, Jesus Gamez 392, Nekounam 394, Palop 396, Canella 397, Albelda 399, Alvaro Rubio 401, Gonzalo 403, Ponzio 405 (medio)"
   ],
   [
    "Supercrack",
    "Iniesta 410, Xavi 411"
   ],
   [
    "Balon de oro",
    "Cristiano 422"
   ],
   [
    "Nuevo Idolo",
    "Banega 466"
   ],
   [
    "Edición Especial",
    "Pique, Capdevila, Kanoute, Ibrahimovic, Xabi Alonso, Ramos"
   ],
   [
    "Edición Especial Firma",
    "Iniesta"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2010/2011",
  "f": "12",
  "l": [
   [
    "Sporting",
    "Ivan Hernandez 292."
   ],
   [
    "Villareal",
    "Matilla 334"
   ],
   [
    "Supercrack",
    "Luis Fabiano 422, Mata 423"
   ],
   [
    "Nuevo Supercrack",
    "Rossi 489"
   ],
   [
    "Edición Especial",
    "Busquets, Villa, Navas, Di Maria"
   ],
   [
    "Edición Especial Firma",
    "Forlan, Fernando Llorente, Nilmar"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2011/2012",
  "f": "16",
  "l": [
   [
    "",
    "433, 500, 506, 507, 509, 511, 518, 526"
   ],
   [
    "Edición Limitada",
    "Valdes, Coentrao, Rami, Diego, Alexis, Pedro Rodriguez, Marcelo"
   ],
   [
    "Edición Especial Firma",
    "Xavi"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2012/2013",
  "f": "album",
  "l": []
 },
 {
  "t": "Adrenalyn LaLiga 2013/2014",
  "f": "100",
  "l": [
   [
    "",
    "7B, 36B, 67B, 69B, 78B, 126B, 144B, 146B, 176B, 193B, 195B, 205, 212B, 213B, 232B, 234B, 251B, 283B, 286B, 290B, 316B, 317B, 358B, 373, 427, 444, 447, 453, 454, 456, 459, 460, 461, 462, 463, 464, 466, 467, 468, 469, 470, 472, 474, 475, 476, 477, 478, 479, 480, 481, 483, 484, 485, 486, 489, 490, 491, 492, 493, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528"
   ],
   [
    "Edición limitada",
    "Banega, Benzema, Iñigo, Modrić, Ramos"
   ],
   [
    "Promo",
    "Atlético, Barça, Madrid"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2014/2015",
  "f": "36",
  "l": [
   [
    "",
    "33, 235, 244, 255C, 399, 410C, 442, 448, 449, 454, 456, 458, 459, 463, 464, 465, 466, 467, 496, 521, 525"
   ],
   [
    "Edición limitada",
    "Bacca, Bale, Pique, Hervias, Juanpi, Juanfran, Leo Baptistao, Mandzukic, Ter Stegen-Bravo, Robert, Varane, Busquets, Sergio Marcos, Kross-Modric"
   ],
   [
    "Premio Premium",
    "Premio C"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2015/2016",
  "f": "30",
  "l": [
   [
    "",
    "49B, 54, 173, 217, 219, 437, 440, 442, 443, 454, 455, 457, 518, 519"
   ],
   [
    "Edición limitada",
    "Alves, Fornals, Gayá, Goitom, Isco, Jackson, James, Laporte, Lekue, Modric, Oyarzabal, Ramos, Vitolo"
   ],
   [
    "Premio Premium",
    "Premio A, Premio B, Premio C"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2016/2017",
  "f": "24",
  "l": [
   [
    "",
    "9, 63, 227, 231, 446, 450, 457, 466, 467, 468, 469, 470"
   ],
   [
    "Edición limitada",
    "Laporte, Arda Turan/Raphinha, Bruno, Carvajal, Parejo, Alba, Iñigo Martínez, Boateng, Busquets, Nasri, Kroos"
   ],
   [
    "Premio Premium",
    "Premio A"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2017/2018",
  "f": "18",
  "l": [
   [
    "",
    "460, 463, 465, 467"
   ],
   [
    "Premio premium",
    "Victor, Varane, Sergi Roberto"
   ],
   [
    "Ediciones limitadas",
    "Bakambu, Godin, Banega, Bale, Iago, Iñigo, Iñigo, Rakitic, Joaquin, Ramos, Simone"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2018/2019",
  "f": "17",
  "l": [
   [
    "",
    "463, 475B, 483B, 484B, 486B, 515, 520, 521, 522, 523, 524"
   ],
   [
    "Edición limitada",
    "David Lopez, Koke, Varane"
   ],
   [
    "Edición limitada firmada",
    "Alba, Koke, Marcelo"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2019/2020",
  "f": "16",
  "l": [
   [
    "",
    "276B, 458, 470, 509, 516, 517"
   ],
   [
    "Edición limitada",
    "Isco, Iñigo Martínez, Morales, Messi, Monreal, William C"
   ],
   [
    "Edición limitada firmada",
    "Rodrigo, Varane, Saul"
   ],
   [
    "Premio Premium",
    "Premio B"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2020/2021",
  "f": "104",
  "l": [
   [
    "",
    "5, 20, 23, 31, 31b, 41b, 43, 45, 46, 49, 51, 54b, 59b, 60, 61, 61b, 66b, 70, 72, 75, 79, 80, 89, 94, 111, 136b, 141, 177, 202, 222, 224, 239b, 240, 244, 245, 248b, 249, 250, 251, 286b, 291, 294, 301b, 309, 318b, 322, 323, 329, 329b, 341, 354, 356b, 408, 410, 412, 416, 420, 422, 424, 429, 430, 431, 435, 448, 449, 450, 458, 459, 461, 464, 466, 467, 468, 469, 472, 478, 497, 498, 500, 502, 503, 504, 505, 507, 509, 510, 511, 512, 513"
   ],
   [
    "",
    "Card Online"
   ],
   [
    "Edición Limitada",
    "Griezmann, Diego Carlos, Parejo, Jordi Alba, Gayá, Ter Stegen"
   ],
   [
    "Edición LimitadaSuper Héroes",
    "Fuoriclase"
   ],
   [
    "Edición Limitada Premium Oro",
    "Gerard Moreno, Saúl, Ramos"
   ],
   [
    "Edición Limitada Platinum 2021",
    "Joaquin"
   ],
   [
    "Edición Limitada Rookie",
    "Milla, Pedri, Guti"
   ],
   [
    "Edición limitada firmada",
    "Griezmann, Parejo, Odegaard, Ter Stegen"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2021/2022",
  "f": "11",
  "l": [
   [
    "Momentum",
    "Unai Simón, Modric"
   ],
   [
    "Edición limitada",
    "Coquelin, Calero, Herrera, Marcelo, Kang in Lee"
   ],
   [
    "Edición limitada firmada",
    "Joao Félix, Courtois, Pau Torres"
   ],
   [
    "Premio Premium",
    "Premio B"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2022/2023",
  "f": "24",
  "l": [
   [
    "",
    "469, 510"
   ],
   [
    "Ediciones limitadas",
    "Alvaro Rodriguez, De Jong, David Silva, Fran Perez, Gavi, Hongla, Marcos Llorente, Terrats"
   ],
   [
    "Edición limitada firmada",
    "Griezeman"
   ],
   [
    "Momentum",
    "Nico Williams, Lewandowski, Iago, Joselu, Vinicius"
   ],
   [
    "Mitos Balon de oro",
    "Benzema, Lewandowski"
   ],
   [
    "",
    "Miticos invencible"
   ],
   [
    "Autografo original",
    "Gavi, Busquets, Silva"
   ],
   [
    "Premio Premium",
    "Premio B, Premio C"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2023/2024",
  "f": "70",
  "l": [
   [
    "",
    "82B, 88B, 263B, 323, 347B, 417, 426, 458, 463, 464, 465, 466, 467, 468, 469, 483, 485, 490, 492, 496, 502, 503, 504, 506, 508, 509, 510, 511"
   ],
   [
    "Ediciones limitadas",
    "Bakambu, Budimir, Viera, Kounde, Lamine, Modric, Nico Williams, Oyarzabal, Tchouameni, Traore, Unai Gomez, Geremy, Savinho"
   ],
   [
    "Edición limitada firmada",
    "Lamine, Muriqi, Saul, Tchouameni"
   ],
   [
    "Autografo original",
    "Todos"
   ],
   [
    "Platinum",
    "Lamine"
   ],
   [
    "Premium Oro",
    "Card online 1000000 toques, Gavi, Iago, Pedri"
   ],
   [
    "Revelacion Oro",
    "Balde"
   ],
   [
    "Momentum",
    "Griezeman, Marc Guiu, Bryan Zaragoza, Bellingham, Remiro, Rodrygo"
   ],
   [
    "Momentum Oro",
    "Girona"
   ],
   [
    "Memory Balon de Oro",
    "Messi, Joaquin, Ronaldo"
   ],
   [
    "Miticos invencible",
    "Madrid"
   ],
   [
    "Premio Premium",
    "Premio A, Premio B, Premio C"
   ],
   [
    "Card Unica",
    "15 aniversario"
   ],
   [
    "Balon de oro edición limitada",
    "Lamine"
   ],
   [
    "Energy edición limitada",
    "Brahim, Bailly"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2024/2025",
  "f": "21",
  "l": [
   [
    "",
    "380"
   ],
   [
    "Miticos invencible",
    "Madrid"
   ],
   [
    "Momentum",
    "Gazzaniga, Lewandowski, Momentum online"
   ],
   [
    "Panini extra gold",
    "Lamine"
   ],
   [
    "Ediciones limitadas",
    "Pepe, Budimir, Raba, Herrando, Zakharyan, Diakhaby, Gerard Martin, Carreira, Olasagasti, Kambwala, Arthur"
   ],
   [
    "Edición limitada firmada",
    "Mamardashvili"
   ],
   [
    "Premio Premium",
    "Premio A, Premio C"
   ]
  ]
 },
 {
  "t": "Adrenalyn LaLiga 2025/2026",
  "f": "32",
  "l": [
   [
    "",
    "89, 201, 468, 469, 470, 472, 473, 474, 476, 478B, 509, 512, 513, 514, 516, 517, 520, 522"
   ],
   [
    "Edición Limitada",
    "Cubarsi, Ounahi"
   ],
   [
    "Momentum",
    "Iago Aspas, Etta Eyong, Momentum Online, maximomentum"
   ],
   [
    "Premio Premium",
    "Premio B"
   ],
   [
    "Miticos Invencibles",
    "Oro puro, Atleti Atleti"
   ],
   [
    "Panini extra gold",
    "Lamine Yamal, Mbappe"
   ],
   [
    "Nuevo Momentum",
    "Joan Garcia, Gonzalo"
   ],
   [
    "Autografo original",
    "Todos"
   ]
  ]
 }
]

CROMOS_JS = """function renderCromos(){
  const CROMOS = __CROMOS__;
  const n = CROMOS.reduce((a, x) => a + (+x.f || 0), 0);
  $('#cromos').innerHTML = `<div class="sec-h"><h2>Mis cromos</h2><span class="hint">Adrenalyn LaLiga · ${CROMOS.length} álbumes</span></div>
  <p class="cr-int">Colecciono los cromos de Adrenalyn de LaLiga desde 2009. Estos son los que me faltan (${n} en total). Si tienes alguno para cambiar o vender, escríbeme.</p>
  <a class="mk-row lime cr-dm" href="${LINKS.dm}" target="_blank" rel="noopener"><span class="n">💬</span><span class="tx"><h4>¿Tienes alguno?</h4><p>Escríbeme por Instagram y lo hablamos.</p></span><span class="go" aria-hidden="true">→</span></a>
  <div class="cr-list">${CROMOS.map((a, i) => `<details class="mk-more cr-al"${i === 0 ? ' open' : ''}><summary><span>🃏</span><b>${esc(a.t)}</b><small>${/^\\d+$/.test(a.f) ? 'Me faltan ' + a.f : 'Me falta el álbum'}</small></summary>${a.l.length ? `<div class="cr-items">${a.l.map(([k, v]) => `<p>${k ? `<b>${esc(k)}:</b> ` : ''}${esc(v)}</p>`).join('')}</div>` : ''}</details>`).join('')}</div>`;
}"""

# vídeos destacados en Colabora (David, 28 dic 2026): id del reel, título y portada en assets/reels/<id>.jpg
REELS = [
    {"id": "DbqpipgqDMA", "t": "Empieza el reto: 98 equipos en 1 temporada"},
    {"id": "DS-114SisIT", "t": "Cómo enmarcar una camiseta usada en partido"},
]

EQUIPO_JS = """const EQUIPO = __EQUIPO__;
function renderEquipo(){
  (arguments[0] || $('#equipo')).innerHTML = `<div class="sec-h eq-h"><h2>Mi equipo</h2><span class="hint">Lo que uso para grabar y editar los vídeos</span></div>
  <div class="eq-grid">${EQUIPO.map(e => `<div class="eq-card${e.foto ? ' eq-has-foto' : ''}">${e.foto ? `<img class="eq-foto" src="${esc(e.foto)}" alt="${esc(e.nombre)}" loading="lazy">` : `<div class="eq-ico" aria-hidden="true">${esc(e.icono||'')}</div>`}<div class="eq-txt"><div class="eq-tipo">${esc(e.tipo||'')}</div><h3>${esc(e.nombre)}</h3>${e.uso ? `<p>${esc(e.uso)}</p>` : ''}${/^https:\\/\\//.test(e.link||'') ? `<a class="btn eq-link" href="${esc(e.link)}" target="_blank" rel="noopener sponsored">Ver en tienda</a>` : ''}</div></div>`).join('')}</div>`;
}"""

KINDS_JS = """  const KINDS = [['coleccion','Matchworn'],['bufandas','Bufandas'],['compradas','De tienda'],['cromos','Cromos']];
  const inCol = KINDS.some(x => x[0]===S.tab);
  $('#tabs').innerHTML = (S.tab === 'inicio' ? [['#marcas','__COLAB_TAB__'],['#tienda','Tienda'],['#col-teaser','Colección'],['#mk-contacto','Contacto']] : [['inicio','← Inicio'],['coleccion','Colección']]).map(([k,l]) => `<button role="tab" data-t="${k}" aria-selected="${k==='coleccion' && inCol}">${l}</button>`).join('');
  $('#tabs').querySelectorAll('button').forEach(b => b.onclick = () => { const t = b.dataset.t; if (t[0] !== '#') { setTab(t); return window.scrollTo(0, 0); } const e = $(t); if (e) window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top + scrollY - 60)); });
  $('#kinds').hidden = !inCol;
  $('#kinds').innerHTML = KINDS.map(([k,l]) => `<button class="kind" data-t="${k}" aria-pressed="${k===S.tab}">${l}${k!=='mapa' && k!=='reto' && k!=='cromos' ? `<span>${V.filter(p => inTab(p,k)).length}</span>` : ''}</button>`).join('');
  $('#kinds').querySelectorAll('button').forEach(b => b.onclick = () => setTab(b.dataset.t));
"""

COLAB_TAB = 'Colabora'  # nombre de la pestaña para marcas

MARCAS_JS = """function renderMarcas(){
  const REELS = __REELS__;
  const ig = (S.cfg.instagram||'fitnessdpr').replace(/^@/,''), tt = (S.cfg.tiktok||'fitnessdpr').replace(/^@/,''), yt = (S.cfg.youtube||'fitnessdpr').replace(/^@/,'');
  const IGU = 'https://www.instagram.com/' + encodeURIComponent(ig) + '/';
  const MAIL = s => 'mailto:' + LINKS.email + '?subject=' + encodeURIComponent(s);
  const st = [['198K','visualizaciones en un solo reel'],['1.425','seguidores en Instagram'],['+100','piezas en la colección'],['15','países visitados']];
  const row = (n, t, d, h, c) => `<a class="mk-row ${c||''}" href="${h}" ${/^http/.test(h) ? 'target="_blank" rel="noopener"' : ''}><span class="n">${n}</span><span class="tx"><h4>${t}</h4><p>${d}</p></span><span class="go" aria-hidden="true">→</span></a>`;
  const SV = {ig:['Instagram','linear-gradient(45deg,#f9a03f,#e1306c 55%,#8a3ab9)','<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></svg>'],
    tt:['TikTok','#111','<svg viewBox="0 0 24 24" fill="currentColor"><path d="M16.5 3c.4 2.3 1.9 3.9 4.1 4.1v3.2c-1.5 0-2.9-.4-4.1-1.2v6.4a5.6 5.6 0 1 1-5.6-5.6c.3 0 .6 0 .9.1v3.3a2.4 2.4 0 1 0 1.5 2.2V3h3.2z"/></svg>'],
    yt:['YouTube','#e62117','<svg viewBox="0 0 24 24" fill="currentColor"><path d="M23 7.2a3 3 0 0 0-2.1-2.1C19 4.6 12 4.6 12 4.6s-7 0-8.9.5A3 3 0 0 0 1 7.2 31 31 0 0 0 .5 12a31 31 0 0 0 .5 4.8 3 3 0 0 0 2.1 2.1c1.9.5 8.9.5 8.9.5s7 0 8.9-.5a3 3 0 0 0 2.1-2.1 31 31 0 0 0 .5-4.8 31 31 0 0 0-.5-4.8zM9.8 15.1V8.9l5.4 3.1-5.4 3.1z"/></svg>']};
  const soc = (k, h, sub) => `<a href="${h}" target="_blank" rel="noopener"><span class="ic" style="background:${SV[k][1]}" aria-hidden="true">${SV[k][2]}</span><b>${SV[k][0]}</b><span>${sub}</span></a>`;
  const trips = [['🇲🇻','Maldivas'],['🇨🇻','Cabo Verde'],['🇦🇪','Dubái'],['🇺🇸','Las Vegas'],['🇺🇸','Los Ángeles']];
  const tape = ['Matchworn','Fútbol','Reels','UGC','Camisetas','Estadios','Viajes','Colección'].map(w => `<span>&nbsp;${w}&nbsp; ✦</span>`).join('');
  const vcf = 'data:text/vcard;charset=utf-8,' + encodeURIComponent(['BEGIN:VCARD','VERSION:3.0','FN:FitnessDPR','ORG:FitnessDPR','EMAIL:' + LINKS.email,'URL:https://fitnessdpr.com','X-SOCIALPROFILE;type=instagram:' + IGU,'END:VCARD'].join(String.fromCharCode(13,10)));
  $('#marcas').innerHTML = `<div class="mk-hero"><div class="k">Para marcas y clubes</div><h2>Trabajemos <span>juntos</span></h2><p>Soy de Barcelona y creo contenido sobre fútbol, camisetas matchworn y la vida de coleccionista. También me encanta viajar.</p><div class="mk-live"><i aria-hidden="true"></i>Disponible para colaboraciones</div></div>
  <div class="mk-stats">${st.map(([n,l]) => `<div><b>${n}</b><span>${l}</span></div>`).join('')}</div>
  <details class="mk-more mk-gear"><summary><span>🎥</span><b>Grabo con iPhone 17 Pro Max, estabilizador Hohem y micro Hollyland</b><small>Más detalles de mi equipo</small></summary><div class="mk-eq" id="mk-eq"></div></details>
  ${REELS.length ? `<h3 class="mk-t"><small>Instagram</small>Mis mejores vídeos</h3><div class="mk-reels">${REELS.map(v => `<a class="mk-reel" href="https://www.instagram.com/reel/${esc(v.id)}/" target="_blank" rel="noopener"><img src="assets/reels/${esc(v.id)}.jpg" alt="${esc(v.t)}" loading="lazy"><span class="mk-play" aria-hidden="true">▶</span><b>${esc(v.t)}</b></a>`).join('')}</div><a class="mk-allvid" href="${IGU}" target="_blank" rel="noopener">Ver todo mi contenido en Instagram →</a>` : ''}
  <h3 class="mk-t"><small>Prensa</small>Me han entrevistado</h3><div class="mk-list">${LINKS.entrevistas.map(([t,h]) => row('🎙', t, 'Entrevista sobre mi colección.', h)).join('')}</div>
  <h3 class="mk-t" id="mk-contacto"><small>Para marcas y clubes</small>Hablemos</h3>
  <div class="mk-list">${row('<span aria-hidden="true">💬</span>','Escríbeme por Instagram','Te contesto yo, es la vía más rápida.',LINKS.dm,'lime')}${row('<span aria-hidden="true">✉️</span>','Escríbeme al correo',esc(LINKS.email) + ' · se abre tu correo en un clic',MAIL('Colaboración con FitnessDPR'),'dark')}<button type="button" class="mk-row" id="mk-open" aria-expanded="false" aria-controls="mk-form"><span class="n"><span aria-hidden="true">📝</span></span><span class="tx"><h4>Cuéntame tu proyecto</h4><p>Reels patrocinados, UGC, anuncios, clubes o eventos: rellena el formulario y te contesto.</p></span><span class="go" aria-hidden="true">→</span></button></div>
  <div class="mk-btns"><a href="${vcf}" download="FitnessDPR.vcf">👤 Guardar contacto</a><button type="button" id="mk-copy">✉️ Copiar email</button></div>
  <div class="mk-tape" aria-hidden="true"><div>${tape}${tape}${tape}${tape}</div></div>
  <div class="mk-travel"><div class="k">✈ Viajes y fútbol</div><h3>15 países <span>y contando</span></h3><p>Grabo en primera persona hoteles, experiencias, ciudades y estadios, con planos que dan ganas de ir.</p>
  <div class="mk-trip">${trips.map(([f,t]) => `<span><i aria-hidden="true">${f}</i>${t}</span>`).join('')}<span>y más…</span></div></div>
  <form class="mk-form" id="mk-form" name="marcas" hidden><p hidden><input name="bot-field"></p><button type="button" class="mk-back" id="mk-back">← Volver a Colabora</button><div class="mk-fk">Para marcas y agencias</div><h4>Cuéntame tu proyecto</h4><p class="mk-fi">Rellena esto y te contesto yo con ideas y presupuesto.</p>
    <div class="mk-f2"><label>Nombre<input name="nombre" required autocomplete="name"></label><label>Email<input name="email" type="email" required autocomplete="email"></label></div>
    <label>Marca o web<input name="marca" placeholder="Opcional"></label>
    <div class="mk-f2"><label>Tipo de contenido<select name="tipo"><option>Aún no lo sé</option><option>Reel patrocinado</option><option>Contenido UGC</option><option>Anuncio o mención</option><option>Club o evento</option></select></label><label>Nº de vídeos<select name="num"><option>1-2</option><option>3-5</option><option>Más de 5</option></select></label></div>
    <label>¿Qué necesitas?<textarea name="msg" rows="4" placeholder="Producto, objetivo, fechas…"></textarea></label>
    <button type="submit" class="mk-send">Enviar mensaje →</button><p class="mk-fnote">${FORM_NOTE()}</p></form>`;
  $('#mk-copy').onclick = e => { const b = e.currentTarget; (navigator.clipboard ? navigator.clipboard.writeText(LINKS.email) : Promise.reject()).then(() => { b.textContent = '✓ Email copiado'; }, () => { b.textContent = LINKS.email; }); };
  const fm = $('#mk-form'), ob = $('#mk-open');
  const page = on => { document.body.classList.toggle('mk-page', on); fm.hidden = !on; window.scrollTo(0, on ? Math.max(0, $('#marcas').getBoundingClientRect().top + scrollY - 70) : 0); };
  ob.onclick = () => { history.pushState({mkf:1}, ''); page(true); };
  $('#mk-back').onclick = () => history.state && history.state.mkf ? history.back() : page(false);
  window.onpopstate = () => { if (document.body.classList.contains('mk-page')) page(false); };
  document.body.classList.remove('mk-page');
  fm.onsubmit = e => { e.preventDefault(); const v = Object.fromEntries(new FormData(fm));
    sendForm(fm, 'marcas', v, 'Proyecto con FitnessDPR' + (v.marca ? ' · ' + v.marca : ''), [v.msg || '', '', 'Nombre: ' + v.nombre, 'Email: ' + v.email, 'Marca o web: ' + (v.marca || '-'), 'Tipo de contenido: ' + v.tipo, 'Nº de vídeos: ' + v.num]); };
  renderEquipo($('#mk-eq'));
}"""

SEND_JS = """function sendForm(fm, name, v, subject, lines){
  const ok = () => { fm.innerHTML = `<div class="mk-ok"><b>✓ ¡Mensaje enviado!</b><p>Gracias, ${esc(v.nombre || '')}. Te contesto lo antes posible a ${esc(v.email || 'tu email')}.</p><button type="button" class="mk-back" onclick="history.back()">← Volver</button></div>`; };
  const mail = () => { location.href = 'mailto:' + LINKS.email + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(['Hola David,', ''].concat(lines).join(String.fromCharCode(10))); };
  if (!FORM_DIRECT()) return mail();
  const b = fm.querySelector('[type=submit]'); if (b) { b.disabled = true; b.textContent = 'Enviando…'; }
  const d = Object.assign({}, v); delete d['bot-field']; if (v['bot-field']) return ok();
  fetch('https://formsubmit.co/ajax/' + LINKS.email, {method: 'POST', headers: {'Content-Type': 'application/json', Accept: 'application/json'}, body: JSON.stringify(Object.assign({_subject: subject, _template: 'table', _captcha: 'false', _replyto: v.email, formulario: name}, d))})
    .then(r => r.json()).then(j => { if (String(j.success) !== 'true') throw 0; ok(); }).catch(() => { if (b) { b.disabled = false; b.textContent = 'Enviar →'; } mail(); });
}
const FORM_DIRECT = () => true;
const FORM_NOTE = () => FORM_DIRECT() ? 'Me llega directamente. Te contesto lo antes posible.' : 'Se abrirá tu app de correo con el mensaje listo para enviar.';"""

# fotos de la Tienda (assets/cuadros/): tipo "cuadro" = solo el cuadro, "jugador" = entrega al jugador, "valoracion" = captura de chat
CUADROS = [
    {"tipo": "cuadro", "foto": "assets/cuadros/antonio.jpg", "titulo": "Antonio"},
    {"tipo": "cuadro", "foto": "assets/cuadros/jonathan.jpg", "titulo": "Jonathan"},
    {"tipo": "cuadro", "foto": "assets/cuadros/bourama.jpg", "titulo": "Bourama"},
    {"tipo": "cuadro", "foto": "assets/cuadros/dylan.jpg", "titulo": "Dylan"},
    {"tipo": "cuadro", "foto": "assets/cuadros/mario-de-luis.jpg", "titulo": "Mario de Luis"},
    {"tipo": "cuadro", "foto": "assets/cuadros/cesar-gelabert.jpg", "titulo": "César Gelabert"},
    {"tipo": "cuadro", "foto": "assets/cuadros/sidibe.jpg", "titulo": "Sidibé"},
    {"tipo": "cuadro", "foto": "assets/cuadros/maty.jpg", "titulo": "Maty"},
    {"tipo": "cuadro", "foto": "assets/cuadros/nzanza.jpg", "titulo": "Nzanza"},
    {"tipo": "cuadro", "foto": "assets/cuadros/jorge-castillo.jpg", "titulo": "Jorge Castillo"},
    {"tipo": "cuadro", "foto": "assets/cuadros/llorenc-busquets.jpg", "titulo": "Llorenç Busquets"},
    {"tipo": "cuadro", "foto": "assets/cuadros/saidu.jpg", "titulo": "Saidu"},
    {"tipo": "cuadro", "foto": "assets/cuadros/diego-fuoli.jpg", "titulo": "Diego Fuoli"},
    {"tipo": "cuadro", "foto": "assets/cuadros/yasmine-zouhir.jpg", "titulo": "Yasmine Zouhir"},
    {"tipo": "cuadro", "foto": "assets/cuadros/anthony-rodriguez.jpg", "titulo": "Anthony Rodríguez"},
    {"tipo": "cuadro", "foto": "assets/cuadros/bruno.jpg", "titulo": "Bruno"},
    {"tipo": "cuadro", "foto": "assets/cuadros/cantero.jpg", "titulo": "Cantero"},
    {"tipo": "cuadro", "foto": "assets/cuadros/bilal.jpg", "titulo": "Bilal"},
    {"tipo": "cuadro", "foto": "assets/cuadros/daouda.jpg", "titulo": "Daouda"},
    {"tipo": "cuadro", "foto": "assets/cuadros/raul-campos.jpg", "titulo": "Raúl Campos"},
    {"tipo": "cuadro", "foto": "assets/cuadros/raul-alcaina.jpg", "titulo": "Raúl Alcaina"},
    {"tipo": "cuadro", "foto": "assets/cuadros/carlitos.jpg", "titulo": "Carlitos"},
    {"tipo": "cuadro", "foto": "assets/cuadros/quique.jpg", "titulo": "Quique"},
    {"tipo": "cuadro", "foto": "assets/cuadros/r-dipanda.jpg", "titulo": "R. Dipanda"},
    {"tipo": "jugador", "foto": "assets/cuadros/jesus-lopez.jpg", "titulo": "Jesús López · UD Almería"},
    {"tipo": "jugador", "foto": "assets/cuadros/antonio-entrega.jpg", "titulo": "Antonio"},
    {"tipo": "jugador", "foto": "assets/cuadros/dylan-entrega.jpg", "titulo": "Dylan"},
    {"tipo": "jugador", "foto": "assets/cuadros/jonathan-entrega.jpg", "titulo": "Jonathan"},
]

TIENDA_JS = """function renderTienda(){
  const CUADROS = __CUADROS__;
  const SUBS = [['cuadro','Cuadros','Algunos de los cuadros que he hecho.'],['jugador','Con jugadores','Cuadros que he entregado en mano a los propios jugadores.'],['valoracion','Valoraciones','Lo que dicen quienes ya tienen su cuadro.']];
  const sub = renderTienda.sub || 'cuadro', L = CUADROS.filter(c => c.tipo === sub), shown = renderTienda.shown || 3;
  const row = (n, t, d, h, c) => `<a class="mk-row ${c||''}" href="${h}" target="_blank" rel="noopener"><span class="n">${n}</span><span class="tx"><h4>${t}</h4><p>${d}</p></span><span class="go" aria-hidden="true">→</span></a>`;
  const PRODS = [
    {id:'cuadro', badge:'Personalizado', t:'Cuadro personalizado', short:'Tu jugador, tu equipo o tu foto', price:'Desde 15 € · envío aparte', btn:'Personalizar y pedir',
     fotos:['assets/cuadros/antonio.jpg','assets/cuadros/jonathan.jpg','assets/cuadros/bourama.jpg','assets/cuadros/antonio-entrega.jpg'],
     d:'Tu jugador, tu equipo o tu propia foto en un cuadro único y personalizado. Cuéntame cómo lo quieres y te contesto con las opciones y el precio.',
     specs:[['Precios','10x15 cm: 15 € · 20x25 cm: 20 € · 20x30 cm: 25 € · otra medida: te paso presupuesto'],['Diseño','Con tu jugador, tu equipo o tu propia foto'],['Personalización','Nombre, dorsal, colores, texto o fecha'],['Fotos','Puedes mandarme hasta 3 fotos con el pedido'],['Cómo funciona','1. Me cuentas qué quieres · 2. Te confirmo el diseño · 3. Lo preparo para ti'],['Envío','Aparte, según dónde se envíe']]},
    {id:'taza', badge:'Nuevo', t:'Taza FitnessDPR', short:'Negra con el logo FitnessDPR', price:'20 € · envío aparte', btn:'Pedir taza', contain:true,
     fotos:['assets/cuadros/taza-izq.jpg','assets/cuadros/taza-der.jpg'],
     d:'Taza negra con el logo de FitnessDPR y @fitnessdpr. Para el café de antes del partido o para regalar a un futbolero.',
     specs:[['Color','Negra'],['Diseño','Logo FitnessDPR a los dos lados, con @fitnessdpr'],['Cantidad','Desde 1 unidad'],['Precio','20 € por taza'],['Envío','Aparte, según dónde se envíe']]},
    {id:'marco-4050n', badge:'Nuevo', t:'Marco RODALM 40x50 nuevo', short:'Nuevo, con plástico', price:'12 € · envío aparte', btn:'Pedir marco',
     fotos:['assets/cuadros/marcos.jpg'], fk:'Marcos', ft:'Pide tu marco RODALM 40x50 nuevo', fi:'Dime cuántos quieres y te contesto yo con el envío.',
     d:'Marco negro de 40x50 cm, ideal para enmarcar camisetas, fotos o pósters. Si quieres varios, te hago oferta.',
     specs:[['Marca','RODALM'],['Medida','40x50 cm'],['Estado','Nuevo, con plástico'],['Precio','12 €'],['Quedan','8'],['Envío','Aparte, según dónde se envíe']]},
    {id:'marco-4050', badge:'2ª mano', t:'Marco RODALM 40x50 2ª mano', short:'Segunda mano, como nuevo', price:'10 € · envío aparte', btn:'Pedir marco',
     fotos:['assets/cuadros/marcos.jpg'], fk:'Marcos', ft:'Pide tu marco RODALM 40x50 2ª mano', fi:'Dime cuántos quieres y te contesto yo con el envío.',
     d:'Marco negro de 40x50 cm, ideal para enmarcar camisetas, fotos o pósters. Si quieres varios, te hago oferta.',
     specs:[['Marca','RODALM'],['Medida','40x50 cm'],['Estado','Segunda mano, como nuevo'],['Precio','10 €'],['Quedan','10'],['Envío','Aparte, según dónde se envíe']]},
    {id:'marco-6191', badge:'2ª mano', t:'Marco RODALM 61x91', short:'Segunda mano, como nuevo', price:'22 € · envío aparte', btn:'Pedir marco',
     fotos:['assets/cuadros/marcos.jpg'], fk:'Marcos', ft:'Pide tu marco RODALM 61x91', fi:'Dime cuántos quieres y te contesto yo con el envío.',
     d:'Marco negro de 61x91 cm, ideal para enmarcar camisetas, fotos o pósters. Si quieres varios, te hago oferta.',
     specs:[['Marca','RODALM'],['Medida','61x91 cm'],['Estado','Segunda mano, como nuevo'],['Precio','22 €'],['Quedan','6'],['Envío','Aparte, según dónde se envíe']]},
    {id:'marco-5070', badge:'2ª mano', t:'Marco Chidu 50x70', short:'Segunda mano, como nuevo', price:'15 € · envío aparte', btn:'Pedir marco',
     fotos:['assets/cuadros/marcos.jpg'], fk:'Marcos', ft:'Pide tu marco Chidu 50x70', fi:'Dime cuántos quieres y te contesto yo con el envío.',
     d:'Marco negro de 50x70 cm, ideal para enmarcar camisetas, fotos o pósters. Si quieres varios, te hago oferta.',
     specs:[['Marca','Chidu'],['Medida','50x70 cm'],['Estado','Segunda mano, como nuevo'],['Precio','15 €'],['Quedan','5'],['Envío','Aparte, según dónde se envíe']]},
    {id:'cromos', badge:'Lotes y sueltos', t:'Cromos de fútbol', short:'Adrenalyn de muchas temporadas', price:'Pregúntame el precio', btn:'Pedir cromos',
     fotos:['assets/cuadros/cromos-caja.jpg'], fk:'Cromos', ft:'Pide tus cromos', fi:'Dime qué temporada y qué cromos buscas, o si quieres un lote, y te contesto yo con el precio.',
     opts:['Lote de cromos','Cromos sueltos'],
     d:'Vendo cromos de todas las temporadas, desde 2011/2012 hasta 2025/2026, en lotes o sueltos. Dime cuáles buscas y te digo si los tengo.',
     specs:[['Temporadas','De 2011/2012 a 2025/2026'],['Formato','Lotes o cromos sueltos'],['Precio','Según el lote o los cromos: pregúntame'],['Envío','Aparte, según dónde se envíe']]}];
  const card = P => `<button type="button" class="tn-prod" data-p="${P.id}"${P.id === 'cuadro' ? ' id="tn-open"' : ''}><span class="tn-prod-img"><img src="${P.fotos[0]}" alt="${esc(P.t)}" loading="lazy"${P.contain ? ' class="tn-contain"' : ''}><span class="tn-badge">${P.badge}</span></span><span class="tn-prod-tx"><b>${P.t}</b><small>${P.short}</small><span class="tn-price">${P.price}</span><span class="tn-see">Ver producto →</span></span></button>`;
  $('#tienda').innerHTML = `<div class="mk-hero"><div class="k">Cuadros, merch y cromos</div><h2>Tienda <span>FitnessDPR</span></h2><p>Cuadros personalizados, merch, marcos y cromos. Elige tu producto y pídelo en un minuto.</p></div>
  <h3 class="mk-t"><small>Productos</small>Elige el tuyo</h3>
  <div class="tn-shop">${PRODS.map(card).join('')}</div>
  <div class="tn-pd" id="tn-pd" hidden></div>
  <a class="tn-help" href="${LINKS.dm}" target="_blank" rel="noopener">💬 ¿Tienes dudas o prefieres hablarlo? <b>Escríbeme por Instagram →</b></a>
  <div id="tn-works"><h3 class="mk-t"><small>Galería</small>Trabajos hechos</h3>
  <div class="kinds tn-subs">${SUBS.map(([k,l]) => `<button class="kind" data-s="${k}" aria-pressed="${k===sub}">${l}<span>${CUADROS.filter(c => c.tipo===k).length}</span></button>`).join('')}</div>
  <p class="tn-sub-txt">${SUBS.find(x => x[0]===sub)[2]}</p>
  ${L.length ? `<div class="tn-grid"><div class="tn-gal">${L.slice(0, shown).map((c,i) => `<figure data-i="${i}"><img src="${esc(c.foto)}" alt="${esc(c.titulo || 'Cuadro de FitnessDPR')}" loading="lazy">${c.titulo ? `<figcaption>${esc(c.titulo)}</figcaption>` : ''}</figure>`).join('')}</div>${L.length > shown ? `<button type="button" class="tn-more">Ver más ${sub === 'jugador' ? 'fotos' : 'cuadros'} (${L.length - shown}) ↓</button>` : ''}</div>` : `<div class="tn-soon">💬 Muy pronto, capturas de lo que dicen los jugadores y clientes.</div>`}</div>
  <form class="mk-form" id="tn-form" name="encargo-cuadro" hidden><p hidden><input name="bot-field"></p><button type="button" class="mk-back" id="tn-back">← Volver a la tienda</button><input type="hidden" name="producto" value="Cuadro personalizado"><div class="mk-fk" id="tn-fk">Cuadro personalizado</div><h4 id="tn-ft">Pide tu cuadro personalizado</h4><p class="mk-fi" id="tn-fi">Cuéntame qué cuadro quieres y te contesto yo con las opciones y el precio.</p>
    <div class="mk-f2"><label>Nombre<input name="nombre" required autocomplete="name"></label><label>Email (para contestarte)<input name="email" type="email" required autocomplete="email"></label></div>
    <div id="tn-taza-f" hidden><label id="tn-modelo">¿Cuál quieres?<select name="modelo"></select></label><label><span id="tn-qty">¿Cuántas tazas?</span><select name="cantidad"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option><option>Más de 5</option></select></label></div>
    <div id="tn-cuadro-f"><div class="mk-f2"><label>Tipo de cuadro<select name="tipo"><option>Aún no lo sé</option><option>Con camiseta</option><option>Con foto</option><option>Otro</option></select></label><label>Tamaño<select name="tamano"><option>Aún no lo sé</option><option>10x15 cm · 15 €</option><option>20x25 cm · 20 €</option><option>20x30 cm · 25 €</option><option>Otra medida</option></select></label></div>
    <label id="tn-medida" style="display:none">¿Qué medida quieres?<input name="medida" placeholder="Ej.: 30x40 cm"></label>
    <label>Equipo, jugador o tema<input name="tema" required placeholder="Ej.: Pedri, FC Barcelona"></label>
    <label>Fotos para el cuadro<input type="file" name="fotos" id="tn-fotos" accept="image/*" multiple><span class="mk-fsub" id="tn-fotos-n">Opcional · hasta 3 fotos (la tuya, la del jugador, la camiseta…)</span></label></div>
    <label>¿Cómo lo quieres?<textarea name="msg" rows="4" required placeholder="Colores, texto, para quién es, fecha…"></textarea></label>
    <button type="submit" class="mk-send" id="tn-sendb">Enviar pedido →</button><p class="mk-fnote">${FORM_NOTE()}</p></form>`;
  $('#tienda').querySelectorAll('.tn-subs button').forEach(b => b.onclick = () => { renderTienda.sub = b.dataset.s; renderTienda.shown = 3; const y = scrollY; renderTienda(); renderTienda.view('pd', 'cuadro', 1); window.scrollTo(0, y); });
  if ($('#tienda .tn-more')) $('#tienda .tn-more').onclick = () => { const y = scrollY; renderTienda.shown = shown + 6; renderTienda(); renderTienda.view('pd', 'cuadro', 1); window.scrollTo(0, y); };
  $('#tienda').querySelectorAll('.tn-gal figure').forEach(f => f.onclick = () => { const c = L[+f.dataset.i]; const d = document.createElement('div'); d.className = 'tn-lb'; d.innerHTML = `<img src="${esc(c.foto)}" alt="${esc(c.titulo || '')}"><p>${esc(c.titulo || '')}</p>`; d.onclick = () => d.remove(); document.body.appendChild(d); });
  const fm = $('#tn-form');
  const shrink = f => new Promise(res => { const u = URL.createObjectURL(f), im = new Image(); im.onload = () => { const k = Math.min(1, 1600 / Math.max(im.width, im.height)), c = document.createElement('canvas'); c.width = Math.round(im.width * k); c.height = Math.round(im.height * k); c.getContext('2d').drawImage(im, 0, 0, c.width, c.height); URL.revokeObjectURL(u); c.toBlob(b => res(b ? new File([b], (f.name || 'foto').replace(/\\.[^.]*$/, '') + '.jpg', {type: 'image/jpeg'}) : f), 'image/jpeg', 0.82); }; im.onerror = () => { URL.revokeObjectURL(u); res(f); }; im.src = u; });
  const sendFotos = async (fm, v, files) => { const b = fm.querySelector('[type=submit]'); b.disabled = true; b.textContent = 'Enviando fotos…';
    const f = document.createElement('form'); f.method = 'POST'; f.enctype = 'multipart/form-data'; f.action = 'https://formsubmit.co/' + LINKS.email; f.hidden = true;
    const add = (n, val) => { const i = document.createElement('input'); i.type = 'hidden'; i.name = n; i.value = val; f.appendChild(i); };
    add('_subject', 'Encargo de cuadro' + (v.tema ? ' · ' + v.tema : '')); add('_template', 'table'); add('_captcha', 'false'); add('_replyto', v.email); add('_next', location.origin + location.pathname + '?enviado=1#tienda'); add('formulario', 'encargo-cuadro');
    Object.entries(v).forEach(([k, val]) => { if (k !== 'bot-field') add(k, val); });
    const small = await Promise.all(files.map(shrink));
    small.forEach((file, i) => { const inp = document.createElement('input'); inp.type = 'file'; inp.name = 'foto' + (i + 1); const dt = new DataTransfer(); dt.items.add(file); inp.files = dt.files; f.appendChild(inp); });
    document.body.appendChild(f); f.submit(); };
  if (new URLSearchParams(location.search).has('enviado')) { history.replaceState(null, '', location.pathname + '#tienda'); const d = document.createElement('div'); d.className = 'tn-sent'; d.innerHTML = '<b>✓ ¡Encargo enviado!</b> Me han llegado tus fotos. Te contesto lo antes posible.'; $('#tienda').prepend(d); }
  $('#tn-fotos').onchange = () => { const n = $('#tn-fotos').files.length; $('#tn-fotos-n').textContent = n ? (n > 3 ? 'Has elegido ' + n + ' fotos: se enviarán las 3 primeras' : n + (n === 1 ? ' foto elegida' : ' fotos elegidas')) : 'Opcional · hasta 3 fotos (la tuya, la del jugador, la camiseta…)'; };
  fm.tamano.onchange = () => { const o = fm.tamano.value === 'Otra medida'; $('#tn-medida').style.display = o ? '' : 'none'; fm.medida.required = o; if (o) fm.medida.focus(); };
  const pd = $('#tn-pd');
  const showPd = id => { const P = PRODS.find(x => x.id === id) || PRODS[0];
    pd.innerHTML = `<button type="button" class="mk-back" id="tn-pd-back">← Volver a la tienda</button><div class="tn-pd-grid"><div class="tn-pd-gal"><div class="tn-pd-main"><img id="tn-pd-img" src="${P.fotos[0]}" alt="${esc(P.t)}"${P.contain ? ' class="tn-contain"' : ''}></div>${P.fotos.length > 1 ? `<div class="tn-pd-th">${P.fotos.map((f,i) => `<button type="button" data-f="${f}" aria-pressed="${i===0}"><img src="${f}" alt="" loading="lazy"${P.contain ? ' class="tn-contain"' : ''}></button>`).join('')}</div>` : ''}</div>
    <div class="tn-pd-info"><span class="tn-badge">${P.badge}</span><h2>${P.t}</h2><div class="tn-price">${P.price}</div><p>${P.d}</p><dl class="tn-specs">${P.specs.map(([k,v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl><button type="button" class="mk-send" id="tn-pd-buy">${P.btn} →</button><a class="tn-help" href="${LINKS.dm}" target="_blank" rel="noopener">💬 ¿Dudas? <b>Escríbeme por Instagram →</b></a></div></div>`;
    pd.querySelectorAll('.tn-pd-th button').forEach(b => b.onclick = () => { $('#tn-pd-img').src = b.dataset.f; pd.querySelectorAll('.tn-pd-th button').forEach(x => x.setAttribute('aria-pressed', x === b)); });
    $('#tn-pd-back').onclick = () => history.state && history.state.tn ? history.back() : view('none');
    $('#tn-pd-buy').onclick = () => { history.pushState({tn:'form', p:P.id}, ''); view('form', P.id); }; };
  const view = (mode, id, keep) => { const on = mode !== 'none'; document.body.classList.toggle('mk-page', on);
    if (mode === 'pd') showPd(id); pd.hidden = mode !== 'pd'; if (mode === 'form') setProd(id); fm.hidden = mode !== 'form';
    if (mode === 'pd' && (id || 'cuadro') === 'cuadro') pd.appendChild($('#tn-works')); else $('#tienda').insertBefore($('#tn-works'), fm);
    if (!keep) window.scrollTo(0, Math.max(0, $('#tienda').getBoundingClientRect().top + scrollY - 70)); };
  renderTienda.view = view;
  const setProd = p => { const P = PRODS.find(x => x.id === p) || PRODS[0], t = P.id !== 'cuadro'; fm.producto.value = P.t; $('#tn-fk').textContent = P.fk || (t ? 'Merch FitnessDPR' : 'Cuadro personalizado'); $('#tn-ft').textContent = P.ft || (t ? 'Pide tu taza FitnessDPR' : 'Pide tu cuadro personalizado');
    $('#tn-fi').textContent = P.fi || (t ? 'Dime cuántas quieres y te contesto yo con el precio y el envío.' : 'Cuéntame qué cuadro quieres y te contesto yo con las opciones y el precio.');
    $('#tn-modelo').hidden = !P.opts; fm.modelo.innerHTML = (P.opts || []).map(o => `<option>${esc(o)}</option>`).join(''); $('#tn-qty').textContent = P.id === 'taza' ? '¿Cuántas tazas?' : P.id === 'cromos' ? '¿Cuántos lotes o cromos?' : '¿Cuántos?';
    $('#tn-taza-f').hidden = !t; $('#tn-cuadro-f').hidden = t; fm.tema.required = !t; fm.msg.required = !t; fm.msg.placeholder = t ? 'Opcional: para quién es, dirección de envío aproximada…' : 'Colores, texto, para quién es, fecha…'; if (t) fm.medida.required = false; };
  $('#tienda').querySelectorAll('.tn-prod').forEach(b => b.onclick = () => { history.pushState({tn:'pd', p:b.dataset.p}, ''); view('pd', b.dataset.p); });
  $('#tn-back').onclick = () => history.state && history.state.tn ? history.back() : view('none');
  window.onpopstate = () => { const st = history.state; if (st && st.tn) view(st.tn, st.p); else if (document.body.classList.contains('mk-page')) view('none'); };
  document.body.classList.remove('mk-page');
  fm.onsubmit = e => { e.preventDefault(); const v = Object.fromEntries(new FormData(fm));
    if (v.producto !== 'Cuadro personalizado') { ['tipo','tamano','medida','tema','fotos'].forEach(k => delete v[k]); if (!v.modelo) delete v.modelo; const P = PRODS.find(x => x.t === v.producto) || {id:'taza'}; return sendForm(fm, 'pedido-' + P.id, v, (P.id === 'taza' ? 'Pedido de taza FitnessDPR · ' : 'Pedido ' + v.producto + (v.modelo ? ' · ' + v.modelo : '') + ' · ') + v.cantidad, [v.msg || '', '', 'Nombre: ' + v.nombre, 'Email: ' + v.email, 'Producto: ' + v.producto, ...(v.modelo ? ['Cuál: ' + v.modelo] : []), 'Cantidad: ' + v.cantidad]); }
    delete v.cantidad;
    if (v.tamano === 'Otra medida') v.tamano = 'Otra medida: ' + (v.medida || 'sin indicar'); delete v.medida; delete v.fotos;
    const files = [...$('#tn-fotos').files].slice(0, 3); const h = location.hostname;
    if (files.length && !v['bot-field'] && (h.endsWith('fitnessdpr.com') || h.endsWith('github.io') || h === 'localhost')) return sendFotos(fm, v, files);
    if (files.length) v.fotos = files.length + ' foto(s): pídeselas por Instagram o email';
    sendForm(fm, 'encargo-cuadro', v, 'Encargo de cuadro' + (v.tema ? ' · ' + v.tema : ''), [v.msg || '', '', 'Nombre: ' + v.nombre, 'Email: ' + v.email, 'Tipo de cuadro: ' + v.tipo, 'Tamaño: ' + v.tamano, 'Equipo o tema: ' + (v.tema || '-')]); };
}"""

# portada "Inicio": la web no es solo la colección, también cuadros y colaboraciones (David, 28 dic 2026)
INICIO_JS = """function renderInicio(){
  const V = visible(), C = V.filter(p => inTab(p,'coleccion')), n = k => V.filter(p => inTab(p,k)).length;
  const top = el => { if (el) window.scrollTo(0, Math.max(0, el.getBoundingClientRect().top + scrollY - 60)); };
  $('#inicio').innerHTML = ''; $('#inicio').hidden = true;
  $('#col-teaser').innerHTML = `<h3 class="mk-t in-sec"><small>Colección</small>Mi colección: matchworn y cromos</h3>
  <div class="in-col"><div class="in-col-img"><img src="assets/inicio/coleccion.jpg" alt="Camiseta de la colección de FitnessDPR" loading="lazy"></div><div class="in-col-tx"><p>Camisetas, botas y guantes usados en partido por los propios jugadores, y bufandas de muchos equipos. También colecciono cromos de fútbol: álbumes Adrenalyn de LaLiga desde 2009/2010. Todo lo matchworn, desde noviembre de 2025.</p>
  <div class="in-nums"><div><b>${C.length}</b><span>piezas matchworn</span></div><div><b>${n('bufandas')}</b><span>bufandas</span></div><div><b>${n('compradas')}</b><span>de tienda</span></div><div><b>17</b><span>álbumes de cromos</span></div></div>
  <div class="in-kinds">${[['coleccion','Matchworn'],['bufandas','Bufandas'],['compradas','De tienda'],['cromos','Cromos']].map(([k,l]) => `<button type="button" data-t="${k}">${l}</button>`).join('')}</div>
  <button type="button" class="mk-send in-all" data-t="coleccion">Ver toda la colección →</button></div></div>`;
  const ct = $('#contacto'); ct.innerHTML = ''; ct.hidden = true; const h = null;
  if (h) { const out = []; for (let e = h; e && e.id !== 'mk-form'; e = e.nextElementSibling) out.push(e); out.forEach(e => ct.appendChild(e)); }
  const m = $('#marcas').parentNode; ['#marcas','#tienda','#col-teaser','#contacto'].forEach(q => m.appendChild($(q)));
  document.querySelectorAll('#col-teaser [data-t]').forEach(b => b.onclick = () => { setTab(b.dataset.t); window.scrollTo(0, 0); });
  window.onpopstate = () => { const st = history.state; if (st && st.tn && renderTienda.view) return renderTienda.view(st.tn, st.p); if (document.body.classList.contains('mk-page')) { const f = $('#mk-form').hidden ? '#tienda' : '#marcas'; document.body.classList.remove('mk-page'); $('#tn-form').hidden = true; $('#mk-form').hidden = true; $('#tn-pd').hidden = true; top($(f)); } };
}"""

NETLIFY_FORMS = ('<form name="marcas" data-netlify="true" netlify-honeypot="bot-field" hidden><input name="bot-field"><input name="subject"><input name="nombre"><input name="email"><input name="marca"><input name="tipo"><input name="num"><textarea name="msg"></textarea></form>\n'
                 '<form name="encargo-cuadro" data-netlify="true" netlify-honeypot="bot-field" hidden><input name="bot-field"><input name="subject"><input name="nombre"><input name="email"><input name="tipo"><input name="tamano"><input name="tema"><textarea name="msg"></textarea></form>')

GEO_ALSO_JS = r"""function geoAlso(){
  const a = document.getElementById('active'); if (!a) return;
  let el = document.getElementById('geo-also');
  if (!el) { el = document.createElement('div'); el.id = 'geo-also'; a.parentNode.insertBefore(el, a.nextSibling); }
  const other = S.tab === 'coleccion' ? 'bufandas' : S.tab === 'bufandas' ? 'coleccion' : '';
  const n = other && S.geoF ? visible().filter(p => inTab(p, other) && geoMatch(p, S.geoF)).length : 0;
  el.hidden = !n; el.innerHTML = '';
  if (!n) return;
  const what = other === 'bufandas' ? (n === 1 ? 'bufanda' : 'bufandas') : (n === 1 ? 'pieza' : 'piezas');
  el.innerHTML = `<button type="button" class="geo-also"><span aria-hidden="true">${other === 'bufandas' ? '🧣' : '👕'}</span> <span>Ver también ${n} ${what} de ${esc(geoName(S.geoF))}</span></button>`;
  el.firstChild.onclick = () => { const g = S.geoF; setTab(other); S.sheet = 'Todas'; S.dep = ''; S.geoF = g; S.limit = 60; render(); scrollTo({top: $('#v-list').offsetTop - 60, behavior: 'smooth'}); };
}
{ const _render0 = render; render = function(){ _render0(); geoAlso(); }; }"""

COLAB_HTML = '''<section class="colab" id="colab"><div class="wrap"><div class="colab-in">
  <div><h2>Colabora <span>conmigo</span></h2><p class="q">¿Tienes una idea? Escríbeme y la hacemos juntos.</p>
  <ul><li>Camisetas y cuadros</li><li>Contenido para redes</li><li>Marcas y clubes</li><li>Entrevistas</li></ul></div>
  <div class="colab-btns"><a class="btn primary" href="__DM__" target="_blank" rel="noopener">💬 Escríbeme por Instagram</a><a class="btn" href="mailto:__EMAIL__?subject=Colaboraci%C3%B3n%20con%20FitnessDPR" target="_blank" rel="noopener">✉ Enviar un email</a></div>
</div></div></section>'''
# en la ficha "Colabora conmigo" es una sola palabra traducible
COLAB_HTML_FICHA = COLAB_HTML.replace('Colabora <span>conmigo</span>', 'Colabora conmigo')


VIT_RE = re.compile(r'/\*<fdpr-vitrina>\*/[\s\S]*?/\*</fdpr-vitrina>\*/\n?')
CSS_RE = re.compile(r'/\*<fdpr>\*/[\s\S]*?/\*</fdpr>\*/')


def put_block(code, start, block, anchor_old, what):
    """Pone `block` (que empieza por `start` y acaba en una línea "}"); si ya hay una versión anterior, la sustituye."""
    i = code.find(start)
    if i >= 0:
        j = code.index('\n}', i) + 2
        return code[:i] + block + code[j:]
    return patch(code, anchor_old, anchor_old + '\n' + block, what)


def portable_patches(code):
    """Cambios que lleva también la vitrina de Claude (tools/vitrina.py). Si ya están, no se repiten."""
    # mapa: cuenta también las bufandas y enlaza camisetas <-> bufandas del mismo sitio
    code = patch(code, "function renderMapa(V){\n  const C = V.filter(p => inTab(p,'coleccion'));",
                 "function renderMapa(V){\n  const C = V.filter(p => inTab(p,'coleccion') || inTab(p,'bufandas'));", 'mapa con bufandas')
    code = patch(code, "Toca un país o una provincia para ver sus piezas</span>",
                 "Camisetas y bufandas. Toca un país o una provincia para verlas</span>", 'texto del mapa')
    code = patch(code, "const g = el.dataset.g; S.sheet = 'Todas'; S.dep = ''; setTab('coleccion');",
                 "const g = el.dataset.g; S.sheet = 'Todas'; S.dep = ''; setTab(visible().some(p => inTab(p,'coleccion') && geoMatch(p,g)) ? 'coleccion' : 'bufandas');",
                 'clic en el mapa')
    code = patch(code, "addEventListener('hashchange', () => setTab(location.hash.slice(1)));",
                 "addEventListener('hashchange', () => setTab(location.hash.slice(1)));\n" + GEO_ALSO_JS, 'ver también bufandas')
    # países de equipos que la vitrina no conoce (tienda y bufandas), por nombre de equipo
    code = patch(code, "const PROV = Object.fromEntries(",
                 "Object.assign(COUNTRY, " + json.dumps(EXTRA_COUNTRY, ensure_ascii=False) + ");\n"
                 "for (const [k, v] of Object.entries(" + json.dumps(EXTRA_TEAM_GEO, ensure_ascii=False) + ")) if (!TEAM_GEO[k]) TEAM_GEO[k] = v;\n"
                 "const PROV = Object.fromEntries(", 'países extra')
    code = patch(code, '<div class="dh"><h2>${esc(p.jugador || p.equipo)}</h2><button class="btn" data-close>Cerrar</button></div><div class="db">',
                 '<div class="dh"><h2>${esc(p.jugador || p.equipo)}</h2><div class="dha">'
                 '${SLUGS[p.id] ? \'<button class="btn" id="d-share">Compartir</button>\' : \'\'}'
                 '${f.length ? \'<button class="btn primary" id="d-story">Compartir en Instagram</button>\' : \'\'}'
                 '<button class="btn" data-close>Cerrar</button></div></div><div class="db">',
                 'botones de la ficha')
    code = patch(code, "  dlg.showModal();\n}\n\n/* ---------- edición",
                 """  if ($('#d-share')) $('#d-share').onclick = () => window.FDPR && FDPR.share({...p, tipo: tipoLbl(p.tipo)}, SITE + '/camiseta/' + SLUGS[p.id] + '/');
  if ($('#d-story')) $('#d-story').onclick = () => window.FDPR && FDPR.story({...p, tipo: tipoLbl(p.tipo)});
  dlg.showModal();
}

/* ---------- edición""", 'botones compartir')
    code = patch(code, '<div class="active" id="active" hidden></div>',
                 '<button type="button" class="ftoggle" id="ftoggle" onclick="this.parentElement.classList.toggle(\'showf\');this.setAttribute(\'aria-expanded\',this.parentElement.classList.contains(\'showf\'))" aria-expanded="false">🔍 Buscar y filtrar</button>'
                 '<div class="active" id="active" hidden></div>',
                 'filtros plegables')
    code = patch(code, '<div class="row"><h4>Contacto</h4>',
                 '<div class="row"><h4>Contacto</h4><button type="button" class="social hl" onclick="document.getElementById(\'colab\').scrollIntoView({behavior:\'smooth\'})">🤝 Colabora</button>',
                 'botón Colabora')
    code = patch(code, '<footer><div class="wrap" id="foot"></div></footer>',
                 COLAB_HTML.replace('__DM__', '${LINKS.dm}').replace('__EMAIL__', '${LINKS.email}') + '\n<footer><div class="wrap" id="foot"></div></footer>',
                 'bloque Colabora')
    # pestaña "Mi equipo"
    if "['equipo','Mi equipo']" not in code:
        code = patch(code, "['mapa','Mapa'],['reto','Reto 26/27']];", "['mapa','Mapa'],['reto','Reto 26/27'],['equipo','Mi equipo']];", 'pestaña Mi equipo')
    code = patch(code, "${k!=='reto' && k!=='mapa' ? `", "${k!=='reto' && k!=='mapa' && k!=='equipo' ? `", 'sin contador en Mi equipo')
    code = patch(code, "  $('#v-list').hidden = isReto || isMapa; $('#reto').hidden = !isReto; $('#mapa').hidden = !isMapa;\n",
                 "  const isEquipo = S.tab === 'equipo';\n"
                 "  $('#v-list').hidden = isReto || isMapa || isEquipo; $('#reto').hidden = !isReto; $('#mapa').hidden = !isMapa; $('#equipo').hidden = !isEquipo;\n"
                 "  if (isEquipo) { renderEditBar(); renderEquipo(); return; }\n", 'mostrar Mi equipo')
    code = put_block(code, 'const EQUIPO = ', EQUIPO_JS.replace('__EQUIPO__', json.dumps(EQUIPO, ensure_ascii=False)),
                     "addEventListener('hashchange', () => setTab(location.hash.slice(1)));", 'datos Mi equipo')
    code = patch(code, '<section class="mapa" id="mapa" hidden></section>',
                 '<section class="mapa" id="mapa" hidden></section>\n  <section class="equipo" id="equipo" hidden></section>', 'sección Mi equipo')
    # Colección agrupa Matchworn / Bufandas / De tienda / Mapa; arriba solo Colección, Reto y Mi equipo
    code = patch(code, '<main class="wrap">\n  <section id="v-list">',
                 '<main class="wrap">\n  <div class="kinds" id="kinds" hidden></div>\n  <section id="v-list">', 'fila de tipos')
    if KINDS_JS.replace('__COLAB_TAB__', COLAB_TAB) not in code:  # quitar una versión anterior de las pestañas agrupadas
        code = re.sub(r"  const KINDS = .*?\$\('#kinds'\)\.querySelectorAll\('button'\)\.forEach\(b => b\.onclick = \(\) => setTab\(b\.dataset\.t\)\);\n",
                      lambda m: "  $('#tabs').querySelectorAll('button').forEach(b => b.onclick = () => setTab(b.dataset.t));\n", code, flags=re.S)
    code = patch(code, "  $('#tabs').querySelectorAll('button').forEach(b => b.onclick = () => setTab(b.dataset.t));\n",
                 KINDS_JS.replace('__COLAB_TAB__', COLAB_TAB), 'pestañas agrupadas')
    code = re.sub(r"\nsetTab\((?:\[?'reto'|location\.hash\.slice\(1\) === 'reto').*?\n", "\nsetTab(location.hash.slice(1) || 'coleccion');\n", code)
    code = patch(code, "\nsetTab(location.hash.slice(1) || 'coleccion');",
                 "\nsetTab(['reto','tienda'].includes(location.hash.slice(1)) ? location.hash.slice(1) : ['marcas','equipo'].includes(location.hash.slice(1)) ? 'marcas' : 'coleccion');", 'abrir siempre en Matchworn')
    # "Otros" pasa a llamarse "Amateur" y va justo después de 3ª RFEF
    code = patch(code, "['3ª RFEF','3ª RFEF'],['Femenino','Femenino'],\n  ['Selecciones y otros países','Selecciones y otros países'],['Otros (fútbol base y regional)','Otros'],",
                 "['3ª RFEF','3ª RFEF'],['Otros (fútbol base y regional)','Amateur'],['Femenino','Femenino'],\n  ['Selecciones y otros países','Selecciones y otros países'],", 'Amateur')
    # pestaña "Marcas" (trabajemos juntos: UGC, anuncios)
    if "['marcas','Marcas']" not in code:
        code = patch(code, "['equipo','Mi equipo']];", "['equipo','Mi equipo'],['marcas','Marcas']];", 'pestaña Marcas')
    code = patch(code, "  const isEquipo = S.tab === 'equipo';\n",
                 "  const isMarcas = S.tab === 'marcas'; $('#marcas').hidden = !isMarcas;\n"
                 "  if (isMarcas) { $('#v-list').hidden = true; $('#reto').hidden = true; $('#mapa').hidden = true; $('#equipo').hidden = true; renderEditBar(); renderMarcas(); return; }\n"
                 "  const isEquipo = S.tab === 'equipo';\n", 'mostrar Marcas')
    code = put_block(code, 'function renderMarcas(){', MARCAS_JS.replace('__REELS__', json.dumps(REELS, ensure_ascii=False)),
                     "addEventListener('hashchange', () => setTab(location.hash.slice(1)));", 'código Marcas')
    code = patch(code, '<section class="equipo" id="equipo" hidden></section>',
                 '<section class="equipo" id="equipo" hidden></section>\n  <section class="marcas" id="marcas" hidden></section>', 'sección Marcas')
    code = re.sub(r"\n    <div class=\"row\"><h4>Entrevistas</h4>\$\{LINKS\.entrevistas\.map\(.*?\)\.join\(''\)\}</div>", '', code)  # entrevistas solo en Colabora
    # pestaña Tienda (cuadros y encargos) y envío directo de formularios
    if "['tienda','Tienda']" not in code: code = patch(code, "['marcas','Marcas']];", "['marcas','Marcas'],['tienda','Tienda']];", 'pestaña Tienda')
    if "const isTienda" not in code: code = patch(code, "  const isMarcas = S.tab === 'marcas'; $('#marcas').hidden = !isMarcas;\n",
                 "  const isTienda = S.tab === 'tienda'; $('#tienda').hidden = !isTienda;\n"
                 "  if (isTienda) { $('#marcas').hidden = true; $('#v-list').hidden = true; $('#reto').hidden = true; $('#mapa').hidden = true; $('#equipo').hidden = true; renderEditBar(); renderTienda(); return; }\n"
                 "  const isMarcas = S.tab === 'marcas'; $('#marcas').hidden = !isMarcas;\n", 'mostrar Tienda')
    code = patch(code, '<section class="marcas" id="marcas" hidden></section>',
                 '<section class="marcas" id="marcas" hidden></section>\n  <section class="marcas tienda" id="tienda" hidden></section>', 'sección Tienda')
    code = re.sub(r"\nconst FORM_DIRECT = .*\nconst FORM_NOTE = .*", '', code)  # se vuelven a poner con SEND_JS
    code = put_block(code, 'function sendForm(', SEND_JS, "addEventListener('hashchange', () => setTab(location.hash.slice(1)));", 'envío de formularios')
    code = put_block(code, 'function renderTienda(){', TIENDA_JS.replace('__CUADROS__', json.dumps(CUADROS, ensure_ascii=False)),
                     "addEventListener('hashchange', () => setTab(location.hash.slice(1)));", 'código Tienda')
    # web de una sola página (David, 28 dic 2026): presentación, cuadros, colección (resumen) y colabora seguidos; la colección completa aparte
    if "['tienda','Tienda'],['inicio','Inicio']" not in code: code = patch(code, "['tienda','Tienda']];", "['tienda','Tienda'],['inicio','Inicio']];", 'vista Inicio')
    # sin botón "De qué va el reto" en la cabecera (David, 28 dic)
    code = patch(code, "$('#h-soc').innerHTML = socials() + `<a class=\"social hl\" href=\"${LINKS.reto}\" target=\"_blank\" rel=\"noopener\">▶ De qué va el reto</a>`;", "$('#h-soc').innerHTML = socials();", 'quitar De qué va el reto')
    code = patch(code, "function setTab(t){ if (!TABS.some(x => x[0]===t)) t = 'coleccion';",
                 "function setTab(t){ if (['marcas','tienda','equipo'].includes(t)) { const q = t === 'tienda' ? '#tienda' : '#marcas'; t = 'inicio'; setTimeout(() => { const e = $(q); if (e) window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top + scrollY - 60)); }, 40); } if (!TABS.some(x => x[0]===t)) t = 'coleccion';", 'secciones dentro de Inicio')
    if "const isInicio" not in code: code = patch(code, "  const isTienda = S.tab === 'tienda'; $('#tienda').hidden = !isTienda;\n",
                 "  const isInicio = S.tab === 'inicio'; $('#inicio').hidden = !isInicio; $('#col-teaser').hidden = !isInicio;\n"
                 "  if (isInicio) { $('#v-list').hidden = true; $('#reto').hidden = true; $('#mapa').hidden = true; $('#equipo').hidden = true; $('#tienda').hidden = false; $('#marcas').hidden = false; renderEditBar(); renderTienda(); renderMarcas(); renderInicio(); return; }\n"
                 "  const isTienda = S.tab === 'tienda'; $('#tienda').hidden = !isTienda;\n", 'mostrar Inicio')
    code = patch(code, '<section class="marcas tienda" id="tienda" hidden></section>',
                 '<section class="marcas tienda" id="tienda" hidden></section>\n  <section class="marcas inicio" id="inicio" hidden></section>\n  <section class="marcas col-teaser" id="col-teaser" hidden></section>', 'secciones Inicio')
    code = patch(code, "  const isInicio = S.tab === 'inicio'; $('#inicio').hidden = !isInicio; $('#col-teaser').hidden = !isInicio;\n",
                 "  const isInicio = S.tab === 'inicio'; $('#inicio').hidden = !isInicio; $('#col-teaser').hidden = !isInicio; $('#contacto').hidden = !isInicio;\n", 'contacto en Inicio')
    # Cromos (29 dic 2026): quinto botón de Colección con los cromos que le faltan a David
    m = re.search(r"const TABS = \[.*?\];", code)
    if m and "['cromos','Cromos']" not in m[0]: code = code[:m.end() - 2] + ",['cromos','Cromos']];" + code[m.end():]
    code = patch(code, "  const isReto = S.tab === 'reto', isMapa = S.tab === 'mapa';\n",
                 "  const isReto = S.tab === 'reto', isMapa = S.tab === 'mapa';\n"
                 "  $('#cromos').hidden = S.tab !== 'cromos';\n"
                 "  if (S.tab === 'cromos') { ['#v-list','#reto','#mapa','#equipo','#tienda','#marcas','#inicio','#col-teaser','#contacto'].forEach(q => { const e = $(q); if (e) e.hidden = true; }); renderEditBar(); renderCromos(); return; }\n", 'mostrar Cromos')
    code = put_block(code, 'function renderCromos(){', CROMOS_JS.replace('__CROMOS__', json.dumps(CROMOS, ensure_ascii=False)),
                     "addEventListener('hashchange', () => setTab(location.hash.slice(1)));", 'código Cromos')
    code = patch(code, '<section class="mapa" id="mapa" hidden></section>',
                 '<section class="mapa" id="mapa" hidden></section>\n  <section class="cromos" id="cromos" hidden></section>', 'sección Cromos')
    code = patch(code, '<section class="marcas col-teaser" id="col-teaser" hidden></section>',
                 '<section class="marcas col-teaser" id="col-teaser" hidden></section>\n  <section class="marcas contacto" id="contacto" hidden></section>', 'sección Contacto')
    code = put_block(code, 'function renderInicio(){', INICIO_JS, "addEventListener('hashchange', () => setTab(location.hash.slice(1)));", 'código Inicio')
    code = patch(code, "\nsetTab(['reto','tienda'].includes(location.hash.slice(1)) ? location.hash.slice(1) : ['marcas','equipo'].includes(location.hash.slice(1)) ? 'marcas' : 'coleccion');",
                 "\nsetTab(['reto','tienda','marcas','equipo','coleccion','bufandas','compradas','mapa'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'inicio');", 'abrir en Inicio')
    return code


def ver(name):
    # versión del fichero en la URL, para que el móvil no use una copia vieja guardada
    return '/assets/' + name + '?v=' + hashlib.sha1((ROOT / 'assets' / name).read_bytes()).hexdigest()[:8]


def head_common(title, title_en, desc, url, image, image_alt, ld):
    return f'''<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{E(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="FitnessDPR">
<meta property="og:locale" content="es_ES">
<meta property="og:url" content="{E(url)}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:image" content="{E(image)}">
<meta property="og:image:alt" content="{E(image_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#121518">
<link rel="icon" href="/icon.png">
<link rel="apple-touch-icon" href="/icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" as="style" href="{FONTS}" onload="this.onload=null;this.rel='stylesheet'">
<noscript><link rel="stylesheet" href="{FONTS}"></noscript>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')}</script>
<script data-goatcounter="https://fitnessdpr.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
<script src="{ver('i18n.js')}" defer></script>
<script src="{ver('site.js')}" defer></script>'''


def main():
    src = SRC.read_text(encoding='utf-8')
    css = grab(src, r'<style id="css">(.*?)</style>', 'el CSS')
    raw = grab(src, r'<script id="data" type="application/json">(.*?)</script>', 'los datos')
    code = grab(src, r'<script id="code">(.*?)</script>', 'el código')
    code = VIT_RE.sub('', code)
    css = CSS_RE.sub('', css)
    data = json.loads(raw)
    cfg, pieces = data['cfg'], data['piezas']
    links_m = re.search(r"dm: '([^']+)'[\s\S]*?email: '([^']+)'", code)
    dm, email = (links_m[1], links_m[2]) if links_m else ('https://ig.me/m/fitnessdpr', '')

    # ---- logo y avatar a ficheros (el HTML pasa de ~226 KB a mucho menos) ----
    (ROOT / 'assets').mkdir(exist_ok=True)
    for k in ('wordmark', 'avatar'):
        m = re.match(r'^data:image/(webp|png|jpeg);base64,(.+)$', cfg.get(k) or '')
        if m:
            ext = {'jpeg': 'jpg'}.get(m[1], m[1])
            for old in (ROOT / 'assets').glob(k + '.*'):
                old.unlink()
            (ROOT / 'assets' / f'{k}.{ext}').write_bytes(base64.b64decode(m[2]))
            cfg[k] = f'/assets/{k}.{ext}'
    wordmark = cfg.get('wordmark') if str(cfg.get('wordmark', '')).startswith('/assets/') else ''

    pub = [p for p in pieces if not p.get('oculto')]
    slugs = make_slugs(pub)

    # ---- miniaturas ----
    tdir = ROOT / 'thumbs'
    tdir.mkdir(exist_ok=True)
    want = set()
    for p in pub:
        for fid in p.get('fotos') or []:
            want.add(fid)
            out, big = tdir / f'{fid}.jpg', ROOT / 'fotos' / f'{fid}.jpg'
            if out.exists() or not big.exists():
                if not big.exists():
                    print('aviso: falta la foto', big.relative_to(ROOT))
                continue
            im = ImageOps.exif_transpose(Image.open(big)).convert('RGB')
            if im.width > THUMB_W:
                im = im.resize((THUMB_W, round(im.height * THUMB_W / im.width)), Image.LANCZOS)
            im.save(out, 'JPEG', quality=74, optimize=True, progressive=True)
    for f in tdir.glob('*.jpg'):
        if f.stem not in want:
            f.unlink()
    has_thumb = lambda fid: (tdir / f'{fid}.jpg').exists()

    # ---- cambios en el código de la vitrina ----
    code = portable_patches(code)
    code = patch(code, r"const blob = id => [^\n]*;",
                 "const blob = id => '/fotos/' + encodeURIComponent(id) + '.jpg';\n"
                 "const thumb = id => '/thumbs/' + encodeURIComponent(id) + '.jpg';\n"
                 f"const SITE = '{SITE}';\nconst SLUGS = {json.dumps(slugs, ensure_ascii=False)};",
                 'rutas de fotos', regex=True)
    code = patch(code, 'src="${blob(f[0])}" draggable="false">',
                 'src="${thumb(f[0])}" decoding="async" onerror="this.onerror=null;this.src=this.src.replace(\'/thumbs/\',\'/fotos/\')" draggable="false">',
                 'miniaturas en la cuadrícula')
    code = patch(code, "const img = v => /^data:image\\/(webp|png|jpeg);base64,[A-Za-z0-9+/=]+$/.test(v||'') ? v : '';",
                 "const img = v => /^data:image\\/(webp|png|jpeg);base64,[A-Za-z0-9+/=]+$/.test(v||'') || /^\\/assets\\/[\\w.-]+$/.test(v||'') ? v : '';",
                 'logo como fichero')
    code = patch(code, "  dlg.showModal();\n}\n\n/* ---------- edición",
                 """  dlg.showModal();
  fichaPush(p);
}
/* enlace propio por camiseta: al abrir la ficha la dirección pasa a /camiseta/<nombre>/ */
const pageTitle = () => document.documentElement.lang === 'en' ? document.documentElement.dataset.titleEn : document.documentElement.dataset.titleEs;
function fichaPush(p){ const s = SLUGS[p.id]; if (!s || S.edit) return; const path = '/camiseta/' + s + '/';
  if (location.pathname !== path) history.pushState({ficha: p.id}, '', path);
  document.title = (p.jugador || p.equipo) + ' · ' + tipoLbl(p.tipo) + ' | FitnessDPR';
  try { if (window.goatcounter && goatcounter.count) goatcounter.count({path}); } catch {} }
dlg.addEventListener('close', () => { if (pageTitle()) document.title = pageTitle(); if (history.state && history.state.ficha) history.back(); });
addEventListener('popstate', () => { if (dlg.open && !location.pathname.startsWith('/camiseta/')) dlg.close(); });

/* ---------- edición""", 'enlace por camiseta')

    data_json = json.dumps({'cfg': cfg, 'piezas': pieces, 'equipos': data['equipos']}, ensure_ascii=False).replace('<', '\\u003c')

    n_cam = sum(1 for p in pub if tab_of(p) == 'coleccion')
    n_buf = sum(1 for p in pub if tab_of(p) == 'bufandas')
    socials = [f"https://www.instagram.com/{cfg.get('instagram') or 'fitnessdpr'}/", f"https://www.tiktok.com/@{cfg.get('tiktok') or 'fitnessdpr'}",
               f"https://www.youtube.com/@{cfg.get('youtube') or 'fitnessdpr'}"]
    title = 'FitnessDPR · Camisetas matchworn, cuadros de fútbol y colaboraciones'
    desc = (f'FitnessDPR: colección de {n_cam} piezas de fútbol usadas en partido y {n_buf} bufandas, cuadros de fútbol personalizados por encargo '
            f'y colaboraciones con marcas y clubes (reels, UGC y anuncios).')
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebSite', 'name': 'FitnessDPR', 'url': SITE + '/', 'inLanguage': 'es'},
        {'@type': 'Person', 'name': 'FitnessDPR', 'alternateName': '@fitnessdpr', 'url': SITE + '/', 'sameAs': socials}]}
    noscript = '\n'.join(f'<li><a href="/camiseta/{slugs[p["id"]]}/">{E(p.get("jugador") or p.get("equipo"))} · {E(tipo_lbl(p.get("tipo")))}</a></li>'
                         for p in recent_first(pub))
    base_style = (':root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
                  'html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}'
                  'img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}')
    index = f'''<!doctype html>
<html lang="es" data-title-es="{E(title)}" data-title-en="FitnessDPR · Match-worn football shirt collection"><head>
{head_common(title, '', desc, SITE + '/', SITE + '/thumb.jpg', 'Colección FitnessDPR', ld)}
<script>window.claude={{use:async()=>null}};</script>
<style>{base_style}</style>
<style id="css">{css}{EXTRA_CSS}</style>
</head><body>
<div id="app"></div>
{NETLIFY_FORMS}
<noscript><div class="noscript-list"><h1>Colección FitnessDPR</h1><ul>{noscript}</ul></div></noscript>
<script id="data" type="application/json">{data_json}</script>
<script id="code">{code}</script>
</body></html>
'''
    (ROOT / 'index.html').write_text(index, encoding='utf-8')

    # ---- páginas por camiseta ----
    cdir = ROOT / 'camiseta'
    if cdir.exists():
        for d in cdir.iterdir():
            if d.is_dir() and d.name not in slugs.values():
                shutil.rmtree(d)
    cdir.mkdir(exist_ok=True)
    for p in pub:
        write_ficha(p, pub, slugs, cdir, wordmark, socials, dm, email, has_thumb)

    # ---- sitemap y robots ----
    today = datetime.date.today().isoformat()
    urls = [SITE + '/'] + [f'{SITE}/camiseta/{slugs[p["id"]]}/' for p in recent_first(pub)]
    (ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + ''.join(f'<url><loc>{E(u)}</loc><lastmod>{today}</lastmod></url>\n' for u in urls) + '</urlset>\n', encoding='utf-8')
    (ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n', encoding='utf-8')
    print(f'ok: index.html, {len(pub)} páginas en camiseta/, {len(want)} miniaturas, sitemap con {len(urls)} direcciones')


def write_ficha(p, pub, slugs, cdir, wordmark, socials, dm, email, has_thumb):
    slug = slugs[p['id']]
    url = f'{SITE}/camiseta/{slug}/'
    who = p.get('jugador') or p.get('equipo') or 'Pieza'
    tipo = tipo_lbl(p.get('tipo'))
    tipo_en = TIPO_EN.get(tipo, tipo)
    temp = p.get('temporada') or ''
    team = p.get('equipo') if p.get('jugador') else ''
    sec = p.get('seccion') or ''
    sec_lbl = SHEET_LBL.get(sec, sec)
    comp = p.get('competicion') or ''
    fotos = p.get('fotos') or []

    # textos
    bits = [b for b in [tipo, team, short_t(temp)] if b]
    title = f"{who} · {' '.join(bits)} | FitnessDPR"
    title_en = f"{who} · {' '.join(b for b in [tipo_en, team, short_t(temp)] if b)} | FitnessDPR"
    of_es = f'{tipo} de {who}' + (f' ({team})' if team else '')
    of_en = f'{tipo_en} of {who}' + (f' ({team})' if team else '')
    tail_es = ''.join([f', temporada {temp}' if temp else '', f', {comp}' if comp else ''])
    tail_en = ''.join([f', {temp} season' if temp else '', f', {comp}' if comp else ''])
    match_es = f" Partido: {p['partido']}" + (f" ({fmt_date(p.get('fecha'))})" if p.get('fecha') else '') + (f", {p['resultado']}" if p.get('resultado') else '') + '.' if p.get('partido') else ''
    match_en = match_es.replace(' Partido:', ' Match:') if match_es else ''
    desc_es = f'{of_es}{tail_es}.{match_es} Pieza de la colección de FitnessDPR.'
    desc_en = f'{of_en}{tail_en}.{match_en} Part of the FitnessDPR collection.'
    meta_desc = desc_es + (f" {p['info']}." if p.get('info') else '')

    img = f'{SITE}/thumbs/{fotos[0]}.jpg' if fotos and has_thumb(fotos[0]) else f'{SITE}/thumb.jpg'
    tab = tab_of(p)
    tab_lbl = {'coleccion': 'Colección', 'bufandas': 'Bufandas', 'compradas': 'De tienda'}[tab]
    ld = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'FitnessDPR', 'item': SITE + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': tab_lbl, 'item': f'{SITE}/#{tab}'},
        {'@type': 'ListItem', 'position': 3, 'name': who, 'item': url}]}

    facts = [('Jugador', p.get('jugador')), ('Equipo', p.get('equipo')), ('Tipo', tipo), ('Temporada', short_t(temp)),
             ('Competición', comp or sec_lbl), ('Partido', p.get('partido')), ('Fecha', fmt_date(p.get('fecha'))),
             ('Resultado', p.get('resultado')), ('Detalles', p.get('info'))]
    facts_html = ''.join(f'<dt>{E(k)}</dt><dd>{E(v)}</dd>' for k, v in facts if v)
    if fotos:
        gal = ''.join(f'<figure><img src="/fotos/{E(f)}.jpg" alt="{E(who)} · {E(tipo)} · foto {i + 1}" {"" if i == 0 else "loading=\"lazy\" "}decoding="async"><span class="wm" aria-hidden="true">@fitnessdpr</span></figure>'
                      for i, f in enumerate(fotos))
        gal = f'<div class="gal" id="gal">{gal}</div>' + (f'<p class="galhint">{len(fotos)} fotos · desliza</p>' if len(fotos) > 1 else '')
    else:
        gal = f'<div class="gal empty"><span>{E("".join(w[0] for w in who.split()[:2]).upper())}</span></div>'

    rel = [q for q in pub if q is not p and q.get('equipo') and q.get('equipo') == p.get('equipo')]
    rel_title = 'Más del mismo equipo'
    if len(rel) < 2:
        rel = [q for q in pub if q is not p and q.get('seccion') == sec]
        rel_title = 'Más de la colección'
    rel = recent_first(rel)[:8]

    def card(q):
        f = (q.get('fotos') or [None])[0]
        ph = (f'<img src="/thumbs/{E(f)}.jpg" alt="{E(q.get("jugador") or q.get("equipo"))}" loading="lazy" decoding="async">' if f
              else f'<span class="mono">{E("".join(w[0] for w in (q.get("jugador") or q.get("equipo") or "?").split()[:2]).upper())}</span>')
        sub = ' · '.join(b for b in [q.get('equipo') if q.get('jugador') else '', tipo_lbl(q.get('tipo')), short_t(q.get('temporada'))] if b)
        return f'<a class="card" href="/camiseta/{slugs[q["id"]]}/"><div class="ph">{ph}</div><div class="meta"><b>{E(q.get("jugador") or q.get("equipo"))}</b><span>{E(sub)}</span></div></a>'

    rel_html = f'<section class="rel"><h2>{rel_title}</h2><div class="grid">{"".join(card(q) for q in rel)}</div></section>' if rel else ''
    logo = f'<img src="{E(wordmark)}" alt="FitnessDPR">' if wordmark else 'FitnessDPR'
    piece_js = json.dumps({k: p.get(k) for k in ('jugador', 'equipo', 'partido', 'competicion', 'seccion', 'fecha', 'temporada', 'fotos')} | {'tipo': tipo},
                          ensure_ascii=False).replace('<', '\\u003c')
    soc = ''.join(f'<a href="{E(u)}" target="_blank" rel="noopener">{n}</a>' for n, u in zip(['Instagram', 'TikTok', 'YouTube'], socials))
    page = f'''<!doctype html>
<html lang="es" data-title-es="{E(title)}" data-title-en="{E(title_en)}"><head>
{head_common(title, title_en, meta_desc, url, img, f'{who} · {tipo}', ld)}
<link rel="stylesheet" href="{ver('ficha.css')}">
</head><body>
<header class="top"><div class="wrap"><a class="logo" href="/">{logo}</a><a class="back" href="/#coleccion">Ver toda la colección</a><span id="lang-slot"></span></div></header>
<main class="wrap">
<nav class="crumbs" aria-label="Ruta"><a href="/">Inicio</a><span>›</span><a href="/#{tab}">{E(tab_lbl)}</a><span>›</span><b>{E(who)}</b></nav>
<div class="actions top-actions"><button class="btn" id="share" type="button">Compartir</button>{'<button class="btn primary" id="story" type="button">Compartir en Instagram</button>' if fotos else ''}</div>
<article class="ficha">
  <div class="media">{gal}</div>
  <div class="info">
    <p class="kicker">{E(tipo)}</p>
    <h1>{E(who)}</h1>
    {f'<p class="team">{E(team)}{" · " + E(short_t(temp)) if temp else ""}</p>' if team or temp else ''}
    <p class="desc" data-en="{E(desc_en)}">{E(desc_es)}</p>
    <dl class="facts">{facts_html}</dl>
  </div>
</article>
{rel_html}
{COLAB_HTML_FICHA.replace('__DM__', E(dm)).replace('__EMAIL__', E(email))}
</main>
<footer><div class="wrap"><a href="/">fitnessdpr.com</a><span class="soc">{soc}</span></div></footer>
<script>
(() => {{ const P = {piece_js}, URL_ = {json.dumps(url)};
  const go = (id, f) => {{ const b = document.getElementById(id); if (b) b.onclick = () => window.FDPR && f(); }};
  go('share', () => FDPR.share(P, URL_)); go('story', () => FDPR.story(P)); }})();
</script>
</body></html>
'''
    d = cdir / slug
    d.mkdir(exist_ok=True)
    (d / 'index.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    main()
