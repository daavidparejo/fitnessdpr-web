#!/usr/bin/env python3
"""Pasa el diseño de fitnessdpr.com a la vitrina de Claude (la página donde David edita la colección).

Uso:  python3 -I tools/vitrina.py <vitrina-actual.html> <vitrina-nueva.html>

Aplica a la vitrina los mismos cambios "portables" que tools/build.py aplica a la web
(filtros plegables, Colabora, mapa con bufandas, países, botones Compartir / Compartir en Instagram
y el CSS del móvil), sin tocar el modo de edición. Lo que solo tiene sentido en la vitrina
(enlaces por camiseta ya calculados, el código de assets/site.js) va entre /*<fdpr-vitrina>*/ y
/*</fdpr-vitrina>*/, y el CSS entre /*<fdpr>*/ y /*</fdpr>*/: build.py lo quita al generar la web.
Se puede ejecutar varias veces: lo que ya está no se repite.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ROOT = build.ROOT


def main(src_path, out_path):
    page = Path(src_path).read_text(encoding='utf-8')
    css_m = re.search(r'(<style id="css">)(.*?)(</style>)', page, re.S)
    code_m = re.search(r'(<script id="code">)(.*?)(</script>)', page, re.S)
    data_m = re.search(r'<script id="data" type="application/json">(.*?)</script>', page, re.S)
    if not (css_m and code_m and data_m):
        build.die('no encuentro el CSS, el código o los datos de la vitrina')
    pieces = json.loads(data_m[1])['piezas']
    slugs = build.make_slugs([p for p in pieces if not p.get('oculto')])

    code = build.VIT_RE.sub('', code_m[2])
    code = build.portable_patches(code)
    site_js = (ROOT / 'assets' / 'site.js').read_text(encoding='utf-8')
    block = ('/*<fdpr-vitrina>*/\n'
             f"const SITE = '{build.SITE}';\n"
             f'const SLUGS = {json.dumps(slugs, ensure_ascii=False)};\n'
             'window.FDPR_PHOTO = id => blob(id);\n'
             'window.FDPR_LOGO = () => S.cfg.wordmark;\n'
             "window.FDPR_SAVE = async (data, filename) => { const d = await claude.use('downloads').catch(() => null); if (!d) return false;\n"
             "  try { await d.save({filename, data}); } catch (e) { if (e && e.code === 'declined') return true; return false; } return true; };\n"
             + site_js.strip().replace('</', '<\\/') + '\n/*</fdpr-vitrina>*/\n')
    m = re.search(r"const blob = id => [^\n]*;\n", code)
    if not m:
        build.die('no encuentro la línea "const blob" en la vitrina')
    code = code[:m.end()] + block + code[m.end():]

    css = build.CSS_RE.sub('', css_m[2]) + '/*<fdpr>*/' + build.EXTRA_CSS + '/*</fdpr>*/'

    out = page[:css_m.start(2)] + css + page[css_m.end(2):code_m.start(0)]
    # el código va después del CSS en la página: recalculamos su posición en el texto ya cambiado
    out = out + code_m[1] + code + code_m[3] + page[code_m.end(0):]
    Path(out_path).write_text(out, encoding='utf-8')
    print(f'ok: {out_path} ({len(out) // 1024} KB, {len(slugs)} enlaces por camiseta)')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
