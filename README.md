# fitnessdpr.com

Web pública de la colección de FitnessDPR. Se publica sola en Netlify (fitnessdpr.com) con cada cambio en `main`. Netlify no compila nada: sirve los ficheros tal cual.

## Cómo se actualiza

1. Exporta la vitrina de Claude a `src/vitrina.html` (como hasta ahora: `window.claude={use:async()=>null}` para que no salga el botón de editar, y las fotos nuevas en `fotos/<id>.jpg` redimensionadas a 1600 px).
2. Ejecuta `python3 -I tools/build.py` (necesita Pillow).
3. Haz commit de todo y push a `main`.

## Qué genera `tools/build.py`

- `index.html`: la portada. Al abrir una pieza, la dirección pasa a `/camiseta/<nombre-jugador>/`, con botones **Compartir** y **Subir a story**. Lleva el bloque **Colabora conmigo**.
- `camiseta/<slug>/index.html`: una página por pieza pública, legible por Google y con su propia vista previa al compartir. El slug es el nombre del jugador; si se repite, la pieza más antigua se queda el nombre corto y las demás añaden el equipo o la temporada. Las piezas sin jugador usan tipo y equipo (`bufanda-barca`).
- `thumbs/`: miniaturas de 600 px para la cuadrícula y las vistas previas.
- `assets/wordmark.*` y `assets/avatar.*`: logo y foto, sacados del HTML.
- `sitemap.xml` y `robots.txt`.

Ficheros escritos a mano: `assets/site.js` (compartir e imagen 9:16 para story), `assets/i18n.js` (botón EN/ES y traducción de textos fijos), `assets/ficha.css` (estilo de las páginas por pieza).
