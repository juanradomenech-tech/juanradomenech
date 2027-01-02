#!/usr/bin/env python3
"""Genera la web de juanradomenech.com en la carpeta publicar/.

Uso:  python3 construir.py
Lee contenido.json, copia recursos/ y media/, y escribe las páginas.
Solo usa la biblioteca estándar de Python.
"""
import html
import json
import math
import random
import re
import shutil
import sys
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent
SALIDA = BASE / "publicar"
C = json.loads((BASE / "contenido.json").read_text(encoding="utf-8"))
HOY = date.today()
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
FECHA = f"{HOY.day} de {MESES[HOY.month - 1]} de {HOY.year}"


def e(t):
    return html.escape(str(t), quote=True)


def lleno(v):
    return v is not None and str(v).strip() != ""


# ---------------------------------------------------------------- grafismos
_N = 0

def arte_reticula(semilla, clase="arte"):
    """Retícula fina con nodos naranjas: el grafismo de la parte de consultor."""
    r = random.Random(semilla)
    w, h, paso = 600, 900, 60
    lineas = []
    for x in range(0, w + 1, paso):
        lineas.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{h}"/>')
    for y in range(0, h + 1, paso):
        lineas.append(f'<line x1="0" y1="{y}" x2="{w}" y2="{y}"/>')
    # un camino que recorre la retícula
    x, y = r.randrange(1, 4) * paso, h - paso * 2
    puntos = [(x, y)]
    for _ in range(9):
        if r.random() < .55:
            y -= paso * r.randint(1, 3)
        else:
            x = min(w - paso, max(paso, x + paso * r.choice([-2, -1, 1, 2])))
        puntos.append((x, max(paso, y)))
    camino = " ".join(f"{px},{py}" for px, py in puntos)
    nodos = "".join(f'<circle cx="{px}" cy="{py}" r="4"/>' for px, py in puntos[1:-1])
    fin = puntos[-1]
    return (f'<svg class="{clase}" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">'
            f'<g stroke="#FFFFFF" stroke-opacity=".08" stroke-width="1">{"".join(lineas)}</g>'
            f'<polyline points="{camino}" fill="none" stroke="#FF671F" stroke-width="2" stroke-opacity=".9"/>'
            f'<g fill="#FF671F">{nodos}</g>'
            f'<circle cx="{fin[0]}" cy="{fin[1]}" r="10" fill="none" stroke="#FF671F" stroke-width="2"/>'
            f'<circle cx="{fin[0]}" cy="{fin[1]}" r="4" fill="#FFFFFF"/></svg>')


def decodificar_polyline(cad):
    pts, i, lat, lng = [], 0, 0, 0
    while i < len(cad):
        vals = []
        for _ in range(2):
            res, sh = 0, 0
            while True:
                b = ord(cad[i]) - 63; i += 1
                res |= (b & 0x1f) << sh; sh += 5
                if b < 0x20:
                    break
            vals.append(~(res >> 1) if res & 1 else res >> 1)
        lat += vals[0]; lng += vals[1]
        pts.append((lat / 1e5, lng / 1e5))
    return pts


def arte_ruta(poly, clase="arte-ruta"):
    """Silueta real de la ruta (GPS de Strava) proyectada en la mitad superior de la tarjeta."""
    pts = decodificar_polyline(poly)
    if len(pts) < 2:
        return ""
    lat0 = sum(p[0] for p in pts) / len(pts)
    k = math.cos(math.radians(lat0))
    xy = [(p[1] * k, -p[0]) for p in pts]
    x0, x1 = min(p[0] for p in xy), max(p[0] for p in xy)
    y0, y1 = min(p[1] for p in xy), max(p[1] for p in xy)
    esc = 560 / max((x1 - x0), (y1 - y0) * 2, 1e-9)   # escala común, rutas anchas o altas
    q = [((x - x0) * esc, (y - y0) * esc) for x, y in xy]
    an, al = (x1 - x0) * esc, (y1 - y0) * esc
    pad = 18
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in q)
    (sx, sy), (fx, fy) = q[0], q[-1]
    vb = f"{-pad:.1f} {-pad:.1f} {an + 2 * pad:.1f} {al + 2 * pad:.1f}"
    rp = max(an + 2 * pad, (al + 2 * pad) * 1.6) * 0.011   # puntos del mismo tamaño en todas las tarjetas
    return f'''<svg class="{clase}" viewBox="{vb}" preserveAspectRatio="xMidYMid meet" aria-hidden="true" focusable="false">
  <path d="{d}" class="ruta-sombra"/>
  <path d="{d}" class="ruta-linea"/>
  <circle cx="{sx:.1f}" cy="{sy:.1f}" r="{rp * 1.3:.1f}" class="ruta-inicio"/>
  {f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="{rp:.1f}" class="ruta-fin"/>' if abs(fx - sx) + abs(fy - sy) > rp * 3 else ""}
</svg>'''


def arte_curvas():
    """Carretera de montaña en zigzag (curvas de herradura), de abajo arriba."""
    pts, y, izq = [], 640, True
    d = "M 120 680 L 120 640"
    for k in range(6):
        x1, x2 = (120, 480) if izq else (480, 120)
        y2 = y - 95
        d += f" L {x2 - (30 if izq else -30)} {y - 10} Q {x2 + (40 if izq else -40)} {y - 47} {x2 - (30 if izq else -30)} {y2}"
        pts.append((x2, y - 47))
        y, izq = y2, not izq
    km = "".join(f'<circle cx="{x + (55 if x > 300 else -55)}" cy="{yy}" r="4" class="curva-hito"/>' for x, yy in pts)
    return f'''<svg class="arte-curvas" viewBox="0 0 600 720" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">
  <path d="{d}" class="curva-asfalto"/>
  <path d="{d}" class="curva-linea"/>
  {km}
  <circle cx="120" cy="680" r="9" class="curva-inicio"/>
  <g transform="translate({pts[-1][0] - 30 if pts[-1][0] > 300 else pts[-1][0] + 30} {y})"><circle r="11" class="curva-meta"/><path d="M -2 -30 L -2 -6 M -2 -30 L 18 -23 L -2 -16" class="curva-bandera"/></g>
  <text x="140" y="700" class="curva-txt">HOY</text>
  <text x="300" y="{y - 40}" class="curva-txt" text-anchor="middle">FRANCIA 2027</text>
</svg>'''


def arte_altimetria(semilla, clase="arte", alto=900):
    """Perfil de altimetría de un puerto: el grafismo de la parte de ciclista."""
    r = random.Random(semilla)
    w, h = 600, alto
    base = h * .78
    n = 60
    ys = []
    nivel = 0.0
    for i in range(n + 1):
        t = i / n
        nivel += r.uniform(-.004, .03) + .01 * math.sin(t * 6 + semilla)
        ys.append(nivel)
    mx = max(ys) or 1
    pts = []
    for i, v in enumerate(ys):
        px = w * i / n
        py = base - (v / mx) * h * .5
        pts.append((round(px, 1), round(py, 1)))
    perfil = " ".join(f"{x},{y}" for x, y in pts)
    relleno = f"0,{h} " + perfil + f" {w},{h}"
    global _N
    _N += 1
    gid = f"alt{_N}"
    marcas = "".join(
        f'<line x1="{w * k / 6:.0f}" y1="{base + 14}" x2="{w * k / 6:.0f}" y2="{base + 24}"/>' for k in range(1, 6))
    cima = max(pts, key=lambda p: -p[1])
    return (f'<svg class="{clase}" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="#FF671F" stop-opacity=".45"/><stop offset="1" stop-color="#FF671F" stop-opacity="0"/>'
            f'</linearGradient></defs>'
            f'<g stroke="#FFFFFF" stroke-opacity=".07">'
            + "".join(f'<line x1="0" y1="{y}" x2="{w}" y2="{y}"/>' for y in range(60, h, 90)) +
            f'</g><polygon points="{relleno}" fill="url(#{gid})"/>'
            f'<polyline points="{perfil}" fill="none" stroke="#FF671F" stroke-width="2.5"/>'
            f'<g stroke="#FFFFFF" stroke-opacity=".35">{marcas}</g>'
            f'<line x1="{cima[0]}" y1="{cima[1] - 60}" x2="{cima[0]}" y2="{cima[1]}" stroke="#FFFFFF" stroke-opacity=".6"/>'
            f'<circle cx="{cima[0]}" cy="{cima[1]}" r="5" fill="#FFFFFF"/></svg>')


# ---------------------------------------------------------------- piezas
GA = (C.get("analitica", {}).get("ga4_id") or "").strip()


def scripts():
    extra = '\n<script src="/js/consentimiento.js" defer></script>' if GA else ""
    return '<script src="/js/web.js" defer></script>' + extra


def asistente_html():
    a = C.get("asistente") or {}
    if not a.get("mostrar"):
        return ""
    datos = {k: a.get(k) for k in ("saludo", "inicio", "temas", "no_entiendo", "correo_asunto")}
    datos["correo"] = C["contacto"].get("correo", "")
    datos["agenda"] = C["contacto"].get("agenda_url", "")
    js = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    foto = f'<img src="{e(a["foto"])}" alt="" width="40" height="40">' if lleno(a.get("foto")) else "<b>JD</b>"
    ico = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-5 4v-4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zm3 6.5a1.5 1.5 0 1 0 0 .01zm5 0a1.5 1.5 0 1 0 0 .01zm5 0a1.5 1.5 0 1 0 0 .01z"/></svg>'
    env = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M3 20.5 21 12 3 3.5 3 10l12 2-12 2z"/></svg>'
    return f'''<div class="bot">
  <script type="application/json" id="bot-datos">{js}</script>
  <div class="bot-panel" id="bot-panel" role="dialog" aria-label="{e(a.get("nombre", "Asistente"))}" hidden>
    <div class="bot-cab">{foto}<div><strong>{e(a.get("nombre", "Asistente"))}</strong><span>{e(a.get("estado", ""))}</span></div>
      <button type="button" class="bot-cerrar" aria-label="Cerrar">×</button></div>
    <div class="bot-msgs" aria-live="polite"></div>
    <form class="bot-form"><label class="sr-only" for="bot-texto">Tu pregunta</label>
      <input id="bot-texto" type="text" autocomplete="off" placeholder="Escribe tu pregunta…">
      <button type="submit" class="bot-enviar" aria-label="Enviar">{env}</button></form>
  </div>
  <button type="button" class="bot-boton" aria-expanded="false" aria-controls="bot-panel">{ico}<span>Pregúntame</span></button>
</div>'''


def redes(activa=""):
    c = C["contacto"]
    items = [("LinkedIn", c.get("linkedin")), ("Instagram", c.get("instagram")), ("Strava", c.get("strava"))]
    # En la página profesional no sale Strava; en Ciclista no sale LinkedIn
    quitar = {"consultor": "Strava", "ciclista": "LinkedIn"}.get(activa)
    items = [(n, u) for n, u in items if n != quitar]
    return "".join(f'<a href="{e(u)}" target="_blank" rel="noopener me">{n}</a>' for n, u in items if lleno(u))


def cabecera(activa=""):
    def enlace(href, texto, clave):
        actual = ' class="activo" aria-current="page"' if clave == activa else ""
        return f'<a href="{href}"{actual}>{texto}</a>'
    apps = [(k, ap) for k, ap in C.get("apps", {}).items() if ap.get("publicar") and lleno(ap.get("menu"))]
    enlaces_apps = "".join(enlace("/" + ap["ruta"], e(ap.get("nombre") or ap["menu"]), k) for k, ap in apps)
    app_activa = any(k == activa for k, _ in apps)
    base = enlace("/consultor.html", C["consultor"].get("rol", "Consultor"), "consultor") + enlace("/ciclista.html", "Ciclista", "ciclista")
    flecha = '<svg viewBox="0 0 10 6" aria-hidden="true"><path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>'
    menu = base + (f'<div class="menu-apps"><button type="button" class="menu-apps-boton{" activo" if app_activa else ""}" aria-expanded="false" aria-controls="submenu-apps">AI Apps{flecha}</button>'
                   f'<div class="submenu-apps" id="submenu-apps">{enlaces_apps}</div></div>' if apps else "")
    menu_movil = base + (f'<div class="menu-movil-apps"><span class="menu-movil-titulo">AI Apps</span>{enlaces_apps}</div>' if apps else "")
    return f'''<a class="saltar" href="#contenido">Saltar al contenido</a>
<header class="cabecera">
  <a class="logo" href="/" aria-label="Juanra Doménech, inicio"><svg class="logo-bola" viewBox="0 0 32 32" aria-hidden="true" focusable="false"><defs><radialGradient id="bola8" cx="34%" cy="28%" r="78%"><stop offset="0" stop-color="#5a5a5a"/><stop offset=".45" stop-color="#161616"/><stop offset="1" stop-color="#000"/></radialGradient></defs><circle cx="16" cy="16" r="15.2" fill="url(#bola8)" stroke="rgba(255,255,255,.28)" stroke-width=".8"/><circle cx="14.6" cy="13.6" r="6.6" fill="#f4f4f4"/><text x="14.6" y="17.1" text-anchor="middle" font-family="Barlow Condensed, Arial, sans-serif" font-weight="800" font-size="10" fill="#000">8</text><ellipse cx="9.2" cy="7.6" rx="3.2" ry="1.7" fill="#fff" opacity=".35" transform="rotate(-30 9.2 7.6)"/></svg><span class="logo-nombre">Juanra <span>Doménech</span></span></a>
  <nav class="menu" aria-label="Principal">{menu}</nav>
  <button class="menu-boton" type="button" aria-label="Abrir el menú" aria-expanded="false" aria-controls="menu-movil"><span></span><span></span><span></span></button>
</header>
<div class="menu-movil" id="menu-movil">
  <a href="/">Inicio</a>{menu_movil}
  <div class="menu-pie"><a href="/aviso-legal.html">Aviso legal</a><a href="/privacidad.html">Privacidad</a>{redes()}</div>
</div>'''


def telefono_html(clase):
    tel = C["contacto"].get("telefono", "")
    if not lleno(tel):
        return ""
    return f'<p class="{clase}">Teléfono profesional <a href="tel:+34{e(tel.replace(" ", ""))}">{e(tel)}</a></p>'


def pie(activa=""):
    return f'''<footer class="pie">
  <span>© {HOY.year} Juanra Doménech{f' · <a href="tel:+34{e(C["contacto"]["telefono"].replace(" ", ""))}">{e(C["contacto"]["telefono"])}</a>' if lleno(C["contacto"].get("telefono")) and activa == "consultor" else ""}</span>
  <nav aria-label="Legal"><a href="/aviso-legal.html">Aviso legal</a><a href="/privacidad.html">Privacidad</a><a href="/cookies.html">Cookies</a>{'<button type="button" class="pie-cookies" data-cookies hidden>Configurar cookies</button>' if GA else ""}</nav>
</footer>'''


def head(titulo, descripcion, ruta="/", indexar=True, og="og.png", md=""):
    s = C["sitio"]
    url = s["dominio"].rstrip("/") + (ruta[:-5] if ruta.endswith(".html") else ruta)  # URL limpia, sin .html
    robots = "" if indexar else '<meta name="robots" content="noindex">'
    return f'''<!DOCTYPE html>
<html lang="es"{f' data-ga="{e(GA)}"' if GA else ""}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
{robots}
{"" if ruta == "/404.html" else f'<link rel="canonical" href="{e(url)}">'}
<meta name="theme-color" content="#000000">
<meta property="og:type" content="website">
<meta property="og:locale" content="es_ES">
<meta property="og:site_name" content="{e(s['nombre'])}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descripcion)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(s['dominio'].rstrip('/'))}/img/{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{f'<link rel="alternate" type="text/markdown" href="{md}">' if md else ""}
<link rel="icon" href="/favicon.svg?v=8" type="image/svg+xml">
<link rel="icon" href="/img/favicon-32.png?v=8" type="image/png" sizes="32x32">
<link rel="icon" href="/img/favicon-192.png?v=8" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png?v=8">
<link rel="preload" href="/fonts/barlow-condensed-latin-700-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/figtree-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/css/estilos.css">
'''


def cifras_html(lista, clase="cifras"):
    vis = [c for c in lista if lleno(c.get("numero"))]
    if not vis:
        return ""
    extra = " cifras--3" if len(vis) == 3 else ""
    return f'<div class="{clase}{extra} aparece">' + "".join(
        f'<div class="cifra"><b>{e(c["numero"])}<small>{e(c.get("sufijo", ""))}</small></b><span>{e(c["texto"])}</span></div>'
        for c in vis) + "</div>"


def carrusel(id_, etiqueta, tarjetas_html):
    return f'''<div class="carrusel aparece" id="{id_}">
  <div class="pista" tabindex="0" role="region" aria-roledescription="carrusel" aria-label="{e(etiqueta)}">{tarjetas_html}</div>
  <div class="wrap controles">
    <div class="puntos" aria-label="Elegir tarjeta"></div>
    <div class="flechas"><button type="button" data-ant aria-label="Anterior">←</button><button type="button" data-sig aria-label="Siguiente">→</button></div>
  </div>
</div>'''


# ---------------------------------------------------------------- páginas
def alt_foto(clave):
    if clave == "consultor":
        return f'Juanra Doménech, {C["consultor"].get("rol") or C["consultor"]["titulo"]}'
    if clave == "ciclista":
        return "Juanra Doménech, ciclista de carretera"
    return "Juanra Doménech"


def persona_ld():
    """La misma Person (con @id) en la portada, /consultor y /ciclista."""
    s, co = C["sitio"], C["consultor"]
    dom = s["dominio"].rstrip("/")
    il = co.get("ilumya", {})
    centros = []
    for g in (co.get("formacion") if isinstance(co.get("formacion"), list) else []):
        for it in g.get("items", []):
            c = (it.get("centro") or "").strip()
            if c and c not in centros:
                centros.append(c)
    return {
        "@type": "Person", "@id": f"{dom}/#persona", "name": s["nombre"], "url": dom + "/",
        "jobTitle": co["titulo"] + (" · Fundador de iLumya" if il.get("mostrar") else ""),
        **({"worksFor": {"@type": "Organization", "name": "iLumya Technologies", "url": il["url"]}} if il.get("mostrar") else {}),
        "description": s["descripcion"],
        "knowsAbout": ["Diseño de producto", "Inteligencia artificial", "Software", "Transformación digital", "Ciclismo"],
        **({"alumniOf": [{"@type": "CollegeOrUniversity", "name": c} for c in centros]} if centros else {}),
        "sameAs": [u for u in (C["contacto"].get(k) for k in ("linkedin", "instagram", "strava")) if lleno(u)],
    }


def perfil_ld(ruta):
    dom = C["sitio"]["dominio"].rstrip("/")
    d = {"@context": "https://schema.org", "@type": "ProfilePage", "url": dom + ruta, "inLanguage": "es", "mainEntity": persona_ld()}
    return f'<script type="application/ld+json">{json.dumps(d, ensure_ascii=False)}</script>\n'


def panel(clave, num, arte, destino, etiqueta="h2", clase="panel"):
    d = C["portada"][clave]
    foto = d.get("foto", "")
    fondo = (f'<img class="foto foto--{clave}" src="/{e(foto)}" alt="{e(alt_foto(clave))}" loading="eager">'
             if lleno(foto) and (BASE / foto).exists() else arte)
    return f'''<a class="{clase}" href="{destino}">
    {fondo}
    <span class="panel-num">{num}</span>
    <div class="panel-texto">
      <{etiqueta}>{e(d["titulo"])} <span>{e(d["subtitulo"])}</span></{etiqueta}>
      <p>{e(d["frase"])}</p>
      <span class="ver-mas">Ver más <i>→</i></span>
    </div>
  </a>'''


def portada_pagina(clave, num, arte, foto=""):
    d = C["portada"][clave]
    fondo = (f'<img class="foto foto--cabecera" src="/{e(foto)}" alt="{e(alt_foto(clave))}" fetchpriority="high">'
             if lleno(foto) and (BASE / foto).exists() else arte)
    return f'''<section class="portada portada--pagina" aria-labelledby="t-{clave}">
  <div class="panel panel--fijo">
    {fondo}
    <span class="panel-num">{num}</span>
    <div class="panel-texto">
      <h1 id="t-{clave}">{e(d["titulo"])} <span>{e(d["subtitulo"])}</span></h1>
      <p>{e(d["frase"])}</p>
    </div>
  </div>
</section>'''


def otra_mitad(clave, num, arte, destino):
    return f'''<section class="otra-mitad" aria-label="La otra mitad">
  <span class="etiqueta otra-etiqueta">La otra mitad</span>
  {panel(clave, num, arte, destino)}
</section>'''


def puente_html():
    pu = C["puente"]
    ideas = "".join(f'<div class="idea"><h3>{e(i["titulo"])}</h3><p>{e(i["texto"])}</p></div>' for i in pu["ideas"])
    return f'''<section class="puente" aria-labelledby="t-puente">
  {arte_altimetria(3, "arte-puente", 400)}
  <div class="wrap">
    <span class="etiqueta">{e(C["consultor"].get("rol", "Consultor"))} + Ciclista</span>
    <h2 class="titulo aparece" id="t-puente">{e(pu["titulo"])}</h2>
    <p class="entradilla aparece">{e(pu["entradilla"])}</p>
    <div class="ideas aparece">{ideas}</div>
  </div>
</section>'''


def tiempo_entradilla(t):
    txt, dst = t["entradilla"], t.get("destacado") or ""
    if not dst or dst not in txt:
        return f'<p class="entradilla aparece">{e(txt)}</p>'
    antes, despues = (x.strip() for x in txt.split(dst, 1))
    return (f'<p class="entradilla aparece">{e(antes)}</p>'
            f'<p class="tiempo-destacado aparece"><span>{e(dst)}</span></p>'
            + (f'<p class="entradilla tiempo-despues aparece">{e(despues)}</p>' if despues else ""))


def tiempo_html():
    t = C.get("tiempo")
    if not t:
        return ""
    pasos = "".join(f'''<li class="paso"><span class="paso-n">{i:02d}</span><h3>{e(p["titulo"])}</h3><p>{e(p["texto"])}</p></li>'''
                    for i, p in enumerate(t["pasos"], 1))
    return f'''<section class="parte tiempo" aria-labelledby="t-tiempo">
  <div class="wrap">
    <span class="etiqueta">{e(t["etiqueta"])}</span>
    <figure class="cita-seneca aparece">
      <blockquote id="t-tiempo"><p>«{e(t["cita"])}»</p></blockquote>
      <figcaption><b>{e(t["autor"])}</b> · <cite>{e(t["obra"])}</cite></figcaption>
    </figure>
    {tiempo_entradilla(t)}
    <ol class="ciclo aparece">{pasos}</ol>
    <p class="ciclo-vuelta aparece" aria-hidden="true">↻ Y vuelta a empezar</p>
    <p class="tiempo-cierre aparece">{e(t["cierre"])}</p>
  </div>
</section>'''


def contacto_html(activa=""):
    cie = C["cierre"]
    mail = C["contacto"].get("correo", "")
    acciones = []
    ag = C["contacto"].get("agenda_url", "")
    if lleno(ag):
        acciones.append(f'<a class="boton boton--lg" href="{e(ag)}" target="_blank" rel="noopener">{e(C["contacto"].get("agenda_texto", "Reserva una reunión"))}</a>')
    if lleno(mail):
        acciones.append(f'<a class="boton boton--lg{" boton--linea" if acciones else ""}" href="mailto:{e(mail)}">Escríbeme</a>')
    if lleno(C["contacto"].get("linkedin")):
        clase = "boton boton--lg" + (" boton--linea" if acciones else "")
        acciones.append(f'<a class="{clase}" href="{e(C["contacto"]["linkedin"])}" target="_blank" rel="noopener">Hablemos en LinkedIn</a>')
    fondo, clase = "", "cierre"
    vid = C["ciclista"].get("video_contacto", {}) if activa == "ciclista" else {}
    if lleno(vid.get("mp4")) and (BASE / vid["mp4"]).exists():
        poster = vid.get("poster", "")
        fondo = (f'''<div class="cierre-fondo" aria-hidden="true">
    <img class="cierre-poster" src="/{e(poster)}" alt="">
    <video class="cierre-video" autoplay muted loop playsinline preload="metadata" poster="/{e(poster)}"><source src="/{e(vid["mp4"])}" type="video/mp4"></video>
  </div>
  <button class="cierre-sonido" type="button" aria-pressed="false"><span class="cierre-sonido-icono" aria-hidden="true"></span><span class="cierre-sonido-texto">Activar sonido</span></button>''')
        clase = "cierre cierre--video"
    return f'''<section class="{clase}" id="contacto" aria-labelledby="t-contacto">
  {fondo}
  <div class="wrap">
    <span class="etiqueta">Contacto</span>
    <h2 class="titulo" id="t-contacto">{e(cie["titulo"])}</h2>
    <p>{e(cie["texto"])}</p>
    <div class="acciones">{"".join(acciones)}</div>
    {telefono_html("cierre-telefono") if activa == "consultor" else ""}
    <div class="redes">{redes(activa)}</div>
  </div>
</section>'''


def cuerpo(activa, contenido):
    return f'''</head>
<body>
{cabecera(activa)}
<main id="contenido">
{contenido}
{contacto_html(activa)}
</main>
{pie(activa)}
{asistente_html()}
{scripts()}
</body>
</html>
'''


def index():
    s = C["sitio"]
    persona = {"@context": "https://schema.org", **persona_ld()}
    contenido = f'''<section class="portada" id="inicio" aria-label="Dos partes: consultor y ciclista">
  <h1 class="sr-only">Juanra Doménech, {e(C["consultor"]["titulo"])} y ciclista</h1>
  {panel("consultor", "01", arte_reticula(7), "/consultor.html")}
  {panel("ciclista", "02", arte_altimetria(11), "/ciclista.html")}
</section>
{puente_html()}
{tiempo_html()}'''
    return (head(s["titulo"], s["descripcion"])
            + f'<script type="application/ld+json">{json.dumps(persona, ensure_ascii=False)}</script>\n'
            + cuerpo("", contenido))


def servicios_html(co):
    fams = co.get("familias", [])
    if not fams:
        return ""
    notas = "".join(f"<li>{e(n)}</li>" for n in co.get("servicios_notas", []))

    def item(sv):
        dur = sv.get("chips", [""])[0]
        return f'''<li><span class="svc-n">{e(sv["n"])}</span><div><h4>{e(sv["titulo"])}</h4>
          <p>{e(sv["frase"])}</p>{f'<i>{e(dur)}</i>' if lleno(dur) else ""}</div></li>'''

    tarjetas = "".join(f'''<div class="fam-card aparece">
      <span class="fam-et">{e(f["nombre"])}</span><h3>{e(f["pregunta"])}</h3>
      <ul class="fam-svcs">{"".join(item(x) for x in f["servicios"])}</ul>
    </div>''' for f in fams)
    return f'''<section class="parte parte--suave servicios-sec" id="servicios" aria-labelledby="t-servicios">
  <div class="wrap">
    <span class="etiqueta">Servicios</span>
    <h2 class="titulo aparece" id="t-servicios">{e(co.get("servicios_titulo", "Servicios"))}</h2>
    <p class="entradilla aparece">{e(co.get("servicios_intro", ""))}</p>
    <div class="fam-grid">{tarjetas}</div>
    {f'<ul class="encaje">{notas}</ul>' if notas else ""}
    <p class="svc-cta aparece">{(f'<a class="boton" href="{e(C["contacto"]["agenda_url"])}" target="_blank" rel="noopener">Reserva una reunión</a> ' if lleno(C["contacto"].get("agenda_url")) else "")}<a class="boton{" boton--linea" if lleno(C["contacto"].get("agenda_url")) else ""}" href="#contacto">Hablemos de tu caso</a></p>
  </div>
</section>'''


def linkedin_html(co):
    posts = [p for p in co.get("linkedin_posts", []) if lleno(p.get("texto"))]
    if not posts:
        return ""
    tarjetas = "".join(f'''<a class="post aparece" href="{e(p["url"])}" target="_blank" rel="noopener">
      <span class="salida-fecha">{e(p.get("fecha", ""))}</span>
      <p class="post-texto">{e(p["texto"])}</p>
      {f'<p class="post-datos">{e(p["datos"])}</p>' if lleno(p.get("datos")) else ""}
      <span class="ver-mas">Ver en LinkedIn <i>↗</i></span>
    </a>''' for p in posts[:3])
    li = C["contacto"].get("linkedin", "")
    boton = (f'<a class="boton boton--linea" href="{e(li)}" target="_blank" rel="noopener">Sígueme en LinkedIn</a>' if lleno(li) else "")
    return f'''<section class="parte linkedin-sec" aria-labelledby="t-linkedin">
  <div class="wrap">
    <div class="cabeza-sec cabeza-sec--primera"><div><span class="etiqueta">LinkedIn</span><h2 class="titulo-sec" id="t-linkedin">{e(co.get("linkedin_titulo", "Últimas publicaciones"))}</h2></div>{boton}</div>
    <div class="salidas">{tarjetas}</div>
    {f'<p class="fuente">{e(co["linkedin_fuente"])}</p>' if lleno(co.get("linkedin_fuente")) else ""}
  </div>
</section>'''


def metodo_html(co):
    m = co.get("metodo")
    if not m:
        return ""
    pasos = "".join(f'''<li class="met-paso aparece"><span class="met-num">{i:02d}</span><h3>{e(p["titulo"])}</h3><p>{e(p["texto"])}</p>
      <p class="met-entrega"><strong>Te llevas</strong>{e(p["entregable"])}</p></li>''' for i, p in enumerate(m["pasos"], 1))
    return f'''<section class="parte parte--suave metodo" id="metodo" aria-labelledby="t-metodo">
  <div class="wrap">
    <span class="etiqueta">Cómo trabajo</span>
    <h2 class="titulo aparece" id="t-metodo">{e(m["titulo"])}</h2>
    <p class="entradilla aparece">{e(m["intro"])}</p>
    <ol class="met-pasos">{pasos}</ol>
  </div>
</section>'''


def piramide_html(co):
    pi = co.get("piramide")
    if not pi:
        return ""
    capas = "".join(f'''<div class="pir-capa pir-capa--{i}"><strong>{e(c["texto"])}</strong><span>{e(c["detalle"])}</span></div>'''
                    for i, c in enumerate(pi["capas"], 1))
    ventajas = "".join(f'<div class="idea"><h3>{e(v["titulo"])}</h3><p>{e(v["texto"])}</p></div>' for v in pi["ventajas"])
    return f'''<section class="parte piramide-sec" id="piramide" aria-labelledby="t-piramide">
  <div class="wrap">
    <div class="pir">
      <div>
        <span class="etiqueta">Cómo está montado</span>
        <h2 class="titulo aparece" id="t-piramide">{e(pi["titulo"])}</h2>
        <p class="entradilla aparece">{e(pi["intro"])}</p>
      </div>
      <div class="pir-figura aparece" role="img" aria-label="Pirámide invertida: arriba la experiencia, en medio el diseño y la dirección, abajo la IA">{capas}</div>
    </div>
    <div class="ideas pir-ventajas aparece">{ventajas}</div>
  </div>
</section>'''


def comparativa_rol_html(co):
    cr = co.get("comparativa_rol")
    if not cr:
        return ""
    cols = "".join(f'''<div class="rol-col{" rol-col--yo" if c.get("destacada") else ""} aparece"><h3>{e(c["nombre"])}</h3>
      <ul>{"".join(f"<li>{e(p)}</li>" for p in c["puntos"])}</ul></div>''' for c in cr["columnas"])
    return f'''<section class="parte parte--suave" id="por-que" aria-labelledby="t-por-que">
  <div class="wrap">
    <span class="etiqueta">El hueco</span>
    <h2 class="titulo aparece" id="t-por-que">{e(cr["titulo"])}</h2>
    <p class="entradilla aparece">{e(cr["intro"])}</p>
    <div class="rol-grid">{cols}</div>
  </div>
</section>'''


def productos_html(co):
    pr = co.get("productos")
    if not pr:
        return ""
    fichas = "".join(f'''<article class="producto aparece">
      {arte_reticula(300 + i, "arte-tarjeta")}
      <span class="anos">{e(p["anos"])}</span>{f'<span class="sello">{e(p["sello"])}</span>' if lleno(p.get("sello")) else ""}
      <span class="producto-tipo">{e(p.get("tipo", ""))}</span>
      <h3>{e(p["nombre"])}</h3>
      <p>{e(p["texto"])}</p>
    </article>''' for i, p in enumerate(pr["items"]))
    return f'''<section class="parte productos-sec" id="productos" aria-labelledby="t-productos">
  <div class="wrap">
    <span class="etiqueta">Producto</span>
    <h2 class="titulo aparece" id="t-productos">{e(pr["titulo"])}</h2>
    <p class="entradilla aparece">{e(pr["intro"])}</p>
    <div class="productos">{fichas}</div>
  </div>
</section>'''


def consultor():
    co = C["consultor"]
    tray = "".join(f'''<article class="tarjeta">
      {arte_reticula(100 + i, "arte-tarjeta")}
      <span class="anos">{e(t["anos"])}</span>
      <h3>{e(t["nombre"])}</h3>
      <p>{e(t["texto"])}</p>
    </article>''' for i, t in enumerate(co["trayectoria"]) if lleno(t.get("nombre")))
    ilumya = ""
    il = co.get("ilumya", {})
    if il.get("mostrar"):
        ilumya = f'''<div class="empresa aparece">
      <div class="empresa-marca"><span class="etiqueta">{e(il.get("subtitulo", ""))}</span><h3>{(f'<img class="empresa-logo" src="/{e(il["logo"])}" alt="{e(il["titulo"])}" width="900" height="296">' if lleno(il.get("logo")) and (BASE / il["logo"]).exists() else e(il["titulo"]))}</h3><p class="empresa-frase">{e(il.get("frase", ""))}</p></div>
      <div class="empresa-texto"><p>{e(il.get("texto", ""))}</p>
        <a class="boton boton--lg" href="{e(il["url"])}" target="_blank" rel="noopener">{e(il.get("boton", "Ver más"))} ↗</a></div>
    </div>'''
    def form_item(it):
        nota = f'<p>{e(it["nota"])}</p>' if lleno(it.get("nota")) else ""
        return f'''<li><span class="form-anos">{e(it["anos"])}</span><h4>{e(it["titulo"])}</h4>
          <span class="form-centro">{e(it["centro"])}</span>{nota}</li>'''
    fm = co.get("formacion")
    if isinstance(fm, list) and fm:
        grupos = "".join(f'''<div class="form-grupo aparece"><h3>{e(g["grupo"])} <small>{len(g["items"])}</small></h3>
          <ul>{"".join(form_item(i) for i in g["items"])}</ul></div>''' for g in fm)
        formacion = f'''<div class="formacion2" id="formacion">
      <span class="etiqueta">Formación</span>
      <h2 class="titulo aparece">{e(co.get("formacion_titulo", "Formación"))}</h2>
      {f'<p class="entradilla aparece">{e(co["formacion_intro"])}</p>' if lleno(co.get("formacion_intro")) else ""}
      <div class="form-grid">{grupos}</div>
    </div>'''
    else:
        formacion = (f'<div class="formacion aparece"><strong>Formación</strong><p>{e(fm)}</p></div>' if lleno(fm) else "")
    foto = co.get("foto_intro", "")
    foto_html = (f'<figure class="intro-foto aparece"><img src="/{e(foto)}" alt="Juanra Doménech trabajando con una tableta"></figure>'
                 if lleno(foto) and (BASE / foto).exists() else "")
    contenido = f'''{portada_pagina("consultor", "01", arte_reticula(7), co.get("foto_cabecera", ""))}
<section class="parte" aria-labelledby="t-intro-consultor">
  <span class="marca-agua" aria-hidden="true">{e(co.get("rol", "Consultor"))}</span>
  <div class="wrap">
    <div class="intro{" intro--foto" if foto_html else ""}">
      <div>
        <span class="etiqueta">01 · {e(co.get("rol", "Consultor"))}</span>
        <h2 class="titulo aparece" id="t-intro-consultor">{e(co["titulo"])}</h2>
        {f'<p class="tiempo-destacado lema-pro aparece"><span>{e(co["lema"])}</span></p>' if lleno(co.get("lema")) else ""}
        <p class="entradilla aparece">{e(co["entradilla"])}</p>
        <p class="intro-acciones aparece"><a class="boton boton--lg" href="{"#metodo" if co.get("metodo") else "#servicios"}">{"Cómo trabajo" if co.get("metodo") else "Ver servicios"}</a><a class="boton boton--lg boton--linea" href="#contacto">Hablemos</a></p>
      </div>
      {foto_html}
    </div>
    {cifras_html(co["cifras"])}
    {ilumya}
  </div>
</section>
{metodo_html(co)}
{piramide_html(co)}
{comparativa_rol_html(co)}
{productos_html(co)}
{servicios_html(co) if co.get("mostrar_servicios", True) else ""}
{linkedin_html(co)}
<section class="parte trayectoria-sec" aria-labelledby="t-trayectoria">
  <div class="wrap">
    <span class="etiqueta">Trayectoria</span>
    <h2 class="titulo aparece" id="t-trayectoria">De 1997 a hoy</h2>
  </div>
  {carrusel("trayectoria", "Trayectoria profesional", tray)}
  <div class="wrap">{formacion}</div>
</section>'''
    return (head(f'{co["titulo"]} · Juanra Doménech', co["entradilla"][:155], "/consultor", og="og-consultor.png", md=C["sitio"]["dominio"].rstrip("/") + "/consultor.md")
            + perfil_ld("/consultor") + cuerpo("consultor", contenido))


def marcas_html(ci):
    marcas = [m for m in ci.get("marcas", []) if lleno(m.get("nombre"))]
    if not marcas:
        return ""
    celdas = []
    for m in marcas:
        logo = m.get("logo", "")
        if lleno(logo) and (BASE / logo).exists():
            dentro = f'<img src="/{e(logo)}" alt="{e(m["nombre"])}">'
        else:
            dentro = f'<span class="marca-texto">{e(m["nombre"])}</span>'
        if lleno(m.get("url")):
            celdas.append(f'<a class="marca" href="{e(m["url"])}" target="_blank" rel="noopener" aria-label="{e(m["nombre"])}">{dentro}</a>')
        else:
            celdas.append(f'<div class="marca">{dentro}</div>')
    return f'''<section class="marcas-sec" aria-labelledby="t-marcas">
  <div class="wrap">
    <h2 class="titulo-sec marcas-titulo" id="t-marcas">{e(ci.get("marcas_titulo", "Marcas"))}</h2>
    <div class="marcas aparece">{"".join(celdas)}</div>
  </div>
</section>'''


def num_es(x):
    try:
        return float(str(x).replace(".", "").replace(",", "."))
    except ValueError:
        return 0.0


def medias_temporada(ci):
    cf = {c.get("sufijo", ""): num_es(c["numero"]) for c in ci.get("cifras", [])}
    salidas = next((num_es(c["numero"]) for c in ci.get("cifras", []) if "salidas" in c.get("texto", "")), 0)
    if not salidas or not cf.get("km") or not cf.get("h"):
        return None
    anio = re.search(r"\d{4}", ci.get("cifras_nota", "")) or re.search(r"\d{4}", ci["cifras"][0].get("texto", ""))
    return {"km": cf["km"] / salidas, "desnivel": cf.get("m", 0) / salidas, "velocidad": cf["km"] / cf["h"],
            "anio": anio.group(0) if anio else "la temporada"}


def comparativa(u, med):
    if not med:
        return ""
    filas = []
    for clave, nombre, ud in (("km", "Distancia", "km"), ("desnivel", "Desnivel", "m"), ("velocidad", "Media", "km/h")):
        v, m = num_es(u.get(clave)), med[clave]
        if not v or not m:
            continue
        tope = max(v, m) * 1.15
        dif = (v - m) / m * 100
        signo = "+" if dif >= 0 else "−"
        filas.append(f'''<div class="cmp-fila"><span class="cmp-n">{nombre}</span>
          <span class="cmp-barra"><i style="width:{v / tope * 100:.1f}%"></i><b style="left:{m / tope * 100:.1f}%"></b></span>
          <span class="cmp-dif{" cmp-dif--mas" if dif >= 0 else ""}">{signo}{abs(dif):.0f}%</span></div>''')
    return f'''<div class="cmp" aria-label="Comparada con la media de la temporada">{"".join(filas)}
        <p class="cmp-ley"><i></i> esta salida <b></b> mi media de {med["anio"]}</p></div>'''


def ultimas_html(ci):
    ult = [u for u in ci.get("ultimas", []) if lleno(u.get("nombre"))]
    if not ult:
        return ""
    med = medias_temporada(ci)
    tarjetas = "".join(f'''<a class="salida aparece" href="{e(u["url"])}" target="_blank" rel="noopener">
      <span class="salida-fecha">{e(u["fecha"])}</span>
      <h3>{e(u["nombre"])}</h3>
      <dl class="salida-datos">
        <div><dt>Distancia</dt><dd>{e(u["km"])} <small>km</small></dd></div>
        <div><dt>Desnivel</dt><dd>{e(u["desnivel"])} <small>m</small></dd></div>
        <div><dt>Tiempo</dt><dd>{e(u["tiempo"])}</dd></div>
        <div><dt>Media</dt><dd>{e(u["velocidad"])} <small>km/h</small></dd></div>
      </dl>
      {comparativa(u, med)}
      <span class="ver-mas">Ver en Strava <i>↗</i></span>
    </a>''' for i, u in enumerate(ult))
    strava = C["contacto"].get("strava", "")
    boton = (f'<a class="boton boton--linea" href="{e(strava)}" target="_blank" rel="noopener">Sígueme en Strava</a>'
             if lleno(strava) else "")
    return f'''<section class="parte ultimas-sec" aria-labelledby="t-ultimas">
  <div class="wrap">
    <div class="cabeza-sec cabeza-sec--primera"><div><span class="etiqueta">Strava</span><h2 class="titulo-sec" id="t-ultimas">{e(ci.get("ultimas_titulo", "Últimas salidas"))}</h2></div>{boton}</div>
    <div class="salidas">{tarjetas}</div>
    {f'<p class="fuente">{e(ci["datos_strava"])}</p>' if lleno(ci.get("datos_strava")) else ""}
  </div>
</section>'''


def hitos_html(ci):
    hitos = [h for h in ci.get("hitos", []) if lleno(h.get("titulo"))]
    if not hitos:
        return ""
    tarjetas = []
    for i, h in enumerate(hitos):
        foto = h.get("foto", "")
        if lleno(foto) and (BASE / foto).exists():
            visual = f'<img src="/{e(foto)}" alt="{e(h["titulo"])}">'
        else:
            visual = arte_curvas()
        tarjetas.append(f'''<article class="hito{" hito--siguiente" if i else ""} aparece">
      <div class="hito-visual">{visual}</div>
      <div class="hito-texto">
        <span class="etiqueta">{e(h.get("etiqueta", ""))}</span>
        <h3>{e(h["titulo"])}</h3>
        <p class="hito-lugar">{e(h.get("lugar", ""))}</p>
        <p>{e(h.get("texto", ""))}</p>
      </div>
    </article>''')
    return f'''<section class="parte hitos-sec" aria-labelledby="t-hitos">
  <div class="wrap">
    <span class="etiqueta">Competición</span>
    <h2 class="titulo aparece" id="t-hitos">{e(ci.get("hitos_titulo", "Hitos"))}</h2>
    <div class="hitos">{"".join(tarjetas)}</div>
  </div>
</section>'''


def retos_html(lista, titulo, id_="retos"):
    retos_vis = [r for r in lista if lleno(r.get("nombre"))]
    if not retos_vis:
        return ""
    return f'<div class="wrap cabeza-sec"><h2 class="titulo-sec">{e(titulo)}</h2></div>' + carrusel(id_, titulo, "".join(f'''<article class="tarjeta{" tarjeta--ruta" if lleno(r.get("polyline")) else ""}">
      {arte_ruta(r["polyline"], "arte-tarjeta arte-ruta") if lleno(r.get("polyline")) else arte_altimetria(200 + i, "arte-tarjeta", 700)}
      <span class="anos">{e(r.get("ano", ""))}</span>
      {f'<b class="dato">{e(r["dato"])}</b>' if lleno(r.get("dato")) else ""}
      <h3>{e(r["nombre"])}</h3>
      {f'<p>{e(r["texto"])}</p>' if lleno(r.get("texto")) else ""}
      {f'<a class="ver-mas tarjeta-strava" href="{e(r["url"])}" target="_blank" rel="noopener">Ver la ruta en Strava <i>↗</i></a>' if lleno(r.get("url")) else ""}
    </article>''' for i, r in enumerate(retos_vis)))


def historial_enlaces(ci):
    temporadas = [t for t in ci.get("historial", []) if t.get("anio")]
    if not temporadas:
        return ""
    return '<p class="intro-acciones historial-enlaces aparece">' + "".join(
        f'<a class="boton boton--linea" href="/ciclista-{t["anio"]}.html">Recordar mi temporada {t["anio"]} <i>→</i></a>'
        for t in temporadas) + "</p>"


def temporada_pagina(t):
    ci = C["ciclista"]
    y = t["anio"]
    otras = "".join(f'<a class="boton boton--linea" href="/ciclista-{o["anio"]}.html">Temporada {o["anio"]}</a>'
                    for o in ci.get("historial", []) if o.get("anio") and o["anio"] != y)
    contenido = f'''<section class="parte parte--suave parte--temporada" aria-labelledby="t-temporada">
  <span class="marca-agua" aria-hidden="true">{y}</span>
  <div class="wrap">
    <span class="etiqueta">02 · Ciclista · Historial</span>
    <h1 class="titulo aparece" id="t-temporada">Mi temporada {y} en bici</h1>
    <p class="entradilla aparece">Lo que rodé en {y}, según Strava.</p>
    {cifras_html(t.get("cifras", []))}
    {f'<p class="fuente">{e(t["cifras_nota"])}</p>' if lleno(t.get("cifras_nota")) else ""}
  </div>
  {retos_html(t.get("retos", []), t.get("retos_titulo", f"Marchas de {y}"), f"retos-{y}")}
  <div class="wrap"><p class="intro-acciones"><a class="boton" href="/ciclista.html">← Volver a Ciclista</a>{otras}</p></div>
</section>'''
    return (head(f"Temporada {y} en bici · Juanra Doménech", f"Kilómetros, desnivel, salidas y marchas de Juanra Doménech en {y}, con datos de Strava.", f"/ciclista-{y}")
            + cuerpo("ciclista", contenido))


def ciclista():
    ci = C["ciclista"]
    retos = retos_html(ci.get("retos", []), ci.get("retos_titulo", "Retos y marchas"))
    if not retos and not ci.get("hitos"):
        retos = f'<div class="wrap"><div class="proximamente aparece"><p>{e(ci["proximamente"])}</p></div></div>'
    foto = ci.get("foto_intro", "")
    foto_html = (f'<figure class="intro-foto intro-foto--bici aparece"><img src="/{e(foto)}" alt="Juanra Doménech con su bicicleta de carretera"></figure>'
                 if lleno(foto) and (BASE / foto).exists() else "")
    parrafos = "".join(f'<p>{e(p)}</p>' for p in ci.get("parrafos", []))
    cita = f'<blockquote class="cita aparece">{e(ci["cita"])}</blockquote>' if lleno(ci.get("cita")) else ""
    strava = C["contacto"].get("strava", "")
    boton = (f'<p class="intro-acciones"><a class="boton boton--lg" href="{e(strava)}" target="_blank" rel="noopener">Sígueme en Strava</a></p>'
             if lleno(strava) else "")
    contenido = f'''{portada_pagina("ciclista", "02", arte_altimetria(11), ci.get("foto_cabecera", ""))}
<section class="parte parte--suave" aria-labelledby="t-intro-ciclista">
  <span class="marca-agua" aria-hidden="true">Ciclista</span>
  <div class="wrap">
    <div class="intro{" intro--foto" if foto_html else ""}">
      <div>
        <span class="etiqueta">02 · Ciclista</span>
        <h2 class="titulo aparece" id="t-intro-ciclista">{e(ci["titulo"])}</h2>
        <p class="entradilla entradilla--fuerte aparece">{e(ci["entradilla"])}</p>
        <div class="texto-largo aparece">{parrafos}</div>
        {boton}
      </div>
      {foto_html}
    </div>
    {cita}
    {cifras_html(ci["cifras"])}
    {f'<p class="fuente">{e(ci["cifras_nota"])}</p>' if lleno(ci.get("cifras_nota")) else ""}
    {historial_enlaces(ci)}
  </div>
  {retos}
</section>
{ultimas_html(ci)}
{hitos_html(ci)}
{marcas_html(ci)}'''
    return (head("Ciclista · Juanra Doménech", (ci["titulo"] + ". " + ci["entradilla"])[:155], "/ciclista", og="og-ciclista.png", md=C["sitio"]["dominio"].rstrip("/") + "/ciclista.md")
            + perfil_ld("/ciclista") + cuerpo("ciclista", contenido))


# ---------------------------------------------------------------- legales
def pagina(titulo, ruta, cuerpo, indexar=False):  # legales: noindex, fuera del sitemap
    return head(f"{titulo} · Juanra Doménech", f"{titulo} de juanradomenech.com", ruta, indexar) + f'''</head>
<body>
{cabecera()}
<main id="contenido" class="legal">
  <span class="etiqueta">Legal</span>
  <h1>{e(titulo)}</h1>
  {cuerpo}
  <p class="fecha">Última actualización: {FECHA}.</p>
</main>
{pie()}
{scripts()}
</body>
</html>
'''


def app_pagina(clave):
    import urllib.parse
    a = C["apps"][clave]
    co = C["contacto"]
    url_mail = (f'mailto:{co["correo"]}?subject=' + urllib.parse.quote(a["cta_asunto"])
                + "&body=" + urllib.parse.quote(a["cta_cuerpo"]))
    img = lambda x, cls="": (f'<img class="{cls}" src="/{e(x["src"])}" alt="{e(x["alt"])}" width="{x["ancho"]}" '
                             f'height="{x["alto"]}" decoding="async">')
    marco = lambda x: f'''<figure class="app-marco"><div class="app-marco-barra"><i></i><i></i><i></i></div>{img(x)}</figure>'''
    funciones = "".join(f'''<li class="aparece"><span>{i:02d}</span><h3>{e(f["titulo"])}</h3><p>{e(f["texto"])}</p></li>'''
                        for i, f in enumerate(a["funciones"], 1))
    capturas = "".join(f'''<figure class="app-captura app-captura--{"alta" if x["alto"] > x["ancho"] else "ancha"} aparece">{img(x)}<figcaption>{e(x["pie"])}</figcaption></figure>'''
                       for x in a["capturas"])
    # Enlaces bajo el precio (por defecto, los legales de PFP); una lista vacía no pone ninguno
    enlaces_legal = a.get("enlaces_precio", a.get("legal", [["Condiciones de uso", "/pfp-condiciones.html"], ["Privacidad", "/pfp-privacidad.html"]]))
    legal = (f'<p class="app-condiciones">{" · ".join(f"<a href=\"{e(h)}\">{e(t)}</a>" for t, h in enlaces_legal)}</p>'
             if enlaces_legal else "")
    agenda = co.get("agenda_url", "")
    destino_cta = a.get("cta_url") or url_mail
    boton_cta = f'<a class="boton boton--lg" href="{e(destino_cta)}">{e(a["cta"])}</a>' if lleno(a.get("cta")) else ""
    # Insignia del App Store (archivo que facilitó Juanra): solo si la app tiene enlace al App Store
    tienda = (f'''<a class="tienda" href="{e(a["app_store"])}" target="_blank" rel="noopener">'''
              '''<img src="media/tiendas/app-store-blanco.svg" alt="Disponible en App Store" width="144" height="48" decoding="async"></a>''') if lleno(a.get("app_store")) else ""
    pg = a.get("pregunta")
    pregunta = (f'''<section class="parte app-pregunta" aria-labelledby="t-pregunta">
  <div class="wrap aparece">
    <h2 class="app-pregunta-titulo" id="t-pregunta">{e(pg["titulo"])}</h2>
    <p class="app-pregunta-texto">{e(pg["texto"])}</p>
  </div>
</section>
''' if pg else "")
    # «centro» e «indice» (opcionales): apartados propios, con captura y nota si las hay
    def bloque(k):
        x = a.get(k)
        if not x:
            return ""
        foto = f'''<figure class="app-captura aparece">{img(x["captura"])}<figcaption>{e(x["captura"]["pie"])}</figcaption></figure>''' if x.get("captura") else ""
        nota = f'''<p class="app-indice-nota aparece">{e(x["nota"])}</p>''' if lleno(x.get("nota")) else ""
        textos = "".join(f'''<p class="app-para-texto aparece">{e(y)}</p>''' for y in x["texto"])
        lista = "".join(f'''<li class="aparece"><h3>{e(y["titulo"])}</h3><p>{e(y["texto"])}</p></li>''' for y in x["lista"])
        return f'''<section class="parte app-indice" aria-labelledby="t-{k}">
  <div class="wrap">
    <span class="etiqueta">{e(x["etiqueta"])}</span>
    <h2 class="titulo aparece" id="t-{k}">{e(x["titulo"])}</h2>
    {textos}
    {foto}
    <ul class="app-funciones">{lista}</ul>
    {nota}
  </div>
</section>
'''
    # «razones» (opcional): por qué fiarse de lo que dice la app, argumento a argumento
    rz = a.get("razones")
    razones = (f'''<section class="parte app-razones" aria-labelledby="t-razones">
  <div class="wrap">
    <span class="etiqueta">{e(rz["etiqueta"])}</span>
    <h2 class="titulo aparece" id="t-razones">{e(rz["titulo"])}</h2>
    <p class="app-para-texto aparece">{e(rz["texto"])}</p>
    <ul class="app-funciones">{"".join(f"<li class='aparece'><h3>{e(x['titulo'])}</h3><p>{e(x['texto'])}</p></li>" for x in rz["lista"])}</ul>
  </div>
</section>
''' if rz else "")
    pq = a.get("para_quien")
    para_quien = (f'''<section class="parte app-para" aria-labelledby="t-para">
  <div class="wrap">
    <span class="etiqueta">{e(pq["etiqueta"])}</span>
    <h2 class="titulo aparece" id="t-para">{e(pq["titulo"])}</h2>
    <p class="app-para-texto aparece">{e(pq["texto"])}</p>
    <div class="app-para-listas aparece">
      <div><h3>Sí</h3><ul>{"".join(f"<li>{e(x)}</li>" for x in pq["si"])}</ul></div>
      <div class="app-para-no"><h3>No</h3><ul>{"".join(f"<li>{e(x)}</li>" for x in pq["no"])}</ul></div>
    </div>
  </div>
</section>
''' if pq else "")
    # «cta_solo_precio»: el botón sale solo en el bloque de precio (p. ej. «Escríbeme» para médicos en PH)
    cta_hero = "" if a.get("cta_solo_precio") else boton_cta
    contenido = f'''<section class="parte app-hero" aria-labelledby="t-app">
  <div class="wrap">
    <span class="etiqueta">{e(a["etiqueta"])}</span>
    <h1 class="app-nombre" id="t-app">{e(a["nombre"])}</h1>
    <p class="app-lema">{e(a["lema"])}</p>
    <p class="entradilla">{e(a["entradilla"])}</p>
    {f"""<p class="app-acciones">{cta_hero}
      {f'<a class="boton boton--lg boton--linea" href="{e(agenda)}" target="_blank" rel="noopener">{e(a["secundario"])}</a>' if lleno(agenda) and lleno(a.get("secundario")) else ""}</p>""" if cta_hero else ""}
    {f'<p class="app-tienda">{tienda}</p>' if tienda else ""}
    {f'<p class="app-tiendas">{e(a["tiendas"])}</p>' if lleno(a.get("tiendas")) else ""}
    {marco(a["captura_principal"])}
    <p class="app-aviso">{e(a["aviso"])}</p>
  </div>
</section>
{pregunta}{bloque("centro")}{bloque("indice")}<section class="parte parte--suave" aria-labelledby="t-funciones">
  <div class="wrap">
    <span class="etiqueta">Qué hace</span>
    <h2 class="titulo aparece" id="t-funciones">{e(a.get("funciones_titulo", "Menos apuntar, más decidir"))}</h2>
    <ul class="app-funciones">{funciones}</ul>
    <div class="app-capturas">{capturas}</div>
  </div>
</section>
{razones}{para_quien}<section class="parte app-precio" aria-labelledby="t-precio">
  <div class="wrap app-precio-caja aparece">
    <div><span class="etiqueta">{e(a["precio_titulo"])}</span>
      <h2 class="titulo" id="t-precio">{e(a.get("precio_h2", "Sé de los primeros"))}</h2>
      <p>{e(a["precio_texto"])}</p>
      {legal}{f'<p class="app-tienda">{tienda}</p>' if tienda else ""}</div>
    {boton_cta}
  </div>
</section>'''
    banner_ios = f'<meta name="apple-itunes-app" content="app-id={e(a["apple_app_id"])}">\n' if lleno(a.get("apple_app_id")) else ""
    return head(f"{a['nombre']} · {a['lema']}", a.get("descripcion") or a["entradilla"][:155], "/" + a["ruta"].replace(".html", ""), a.get("indexar", False)) + banner_ios + f'''</head>
<body>
{cabecera(clave)}
<main id="contenido" class="app-pagina">
{contenido}
</main>
{pie()}
{scripts()}
</body>
</html>
'''


def aviso_legal():
    L = C["legal"]
    return pagina("Aviso legal", "/aviso-legal.html", f'''
  <p>En cumplimiento del artículo 10 de la Ley 34/2002, de servicios de la sociedad de la información y de comercio electrónico (LSSI), estos son los datos del titular de juanradomenech.com:</p>
  <ul>
    <li><strong>Titular:</strong> {e(L["titular"])}</li>
    <li><strong>NIF:</strong> {e(L["nif"])}</li>
    <li><strong>Domicilio:</strong> {e(L["domicilio"])}</li>
    <li><strong>Correo:</strong> {e(L["correo_legal"])}</li>
  </ul>
  <h2>Objeto</h2>
  <p>Esta web es la página personal de Juanra Doménech: presenta su actividad profesional como {e(C["consultor"]["titulo"])} y su actividad como ciclista.</p>
  <h2>Propiedad intelectual</h2>
  <p>Los textos, fotografías, grafismos y diseño de esta web son de su titular o se usan con permiso. No se pueden reproducir sin autorización, salvo citas breves con enlace a la fuente.</p>
  <h2>Enlaces</h2>
  <p>La web enlaza a perfiles en redes sociales y a otras páginas. El titular no responde del contenido de páginas de terceros.</p>
  <h2>Legislación</h2>
  <p>Esta web se rige por la legislación española.</p>''')


def privacidad():
    L = C["legal"]
    return pagina("Política de privacidad", "/privacidad.html", f'''
  <h2>Responsable</h2>
  <p>{e(L["titular"])}, NIF {e(L["nif"])}, {e(L["domicilio"])}. Correo: {e(L["correo_legal"])}.</p>
  <h2>Qué datos se tratan</h2>
  <p>Esta web no tiene formularios ni pide registro. Se tratan los datos que tú envíes si me escribes por correo o por una red social: tu nombre, tu dirección de correo y lo que cuentes en el mensaje.{" Si aceptas las cookies de analítica, también datos de navegación (páginas visitadas, tipo de dispositivo, ubicación aproximada) a través de Google Analytics." if GA else ""}</p>
  <h2>Para qué y con qué base</h2>
  <p>Para responderte y, si llegamos a trabajar juntos, para gestionar esa relación. La base es tu consentimiento al escribirme y, en su caso, la aplicación de medidas precontractuales o de un contrato.{" La analítica sirve para mejorar la web y su base es tu consentimiento, que puedes retirar en cualquier momento." if GA else ""}</p>
  <h2>Cuánto tiempo</h2>
  <p>Mientras dure la conversación o la relación profesional y, después, el tiempo que obliguen las leyes.</p>
  <h2>Quién más los trata</h2>
  <p>El proveedor de correo (Google Ireland Limited, con Gmail) y el de alojamiento de la web (Netlify, Inc.), que solo guarda los registros técnicos de acceso necesarios para servir la web.{" Si aceptas la analítica, Google Ireland Limited como encargado (ver la política de cookies)." if GA else ""} No se ceden datos a nadie más salvo obligación legal.</p>
  <h2>Tus derechos</h2>
  <p>Puedes pedir acceso, rectificación, supresión, oposición, limitación y portabilidad escribiendo a {e(L["correo_legal"])}. Si crees que no se han respetado, puedes reclamar ante la Agencia Española de Protección de Datos (<a href="https://www.aepd.es" target="_blank" rel="noopener">aepd.es</a>).</p>''')


def condiciones_pfp():
    """Antigua página única: ahora remite a las dos páginas separadas (los enlaces ya publicados siguen funcionando)."""
    return pagina("Personal Finance PRO · Legal", "/condiciones-pfp.html", """
  <p>Las condiciones y la privacidad de Personal Finance PRO están ahora en dos páginas:</p>
  <ul>
    <li><a href="/pfp-condiciones.html">Condiciones de uso de Personal Finance PRO</a></li>
    <li><a href="/pfp-privacidad.html">Política de privacidad de Personal Finance PRO</a></li>
  </ul>""", indexar=False)


def pfp_condiciones():
    L = C["legal"]
    c = e(L["correo_legal"])
    return pagina("Personal Finance PRO · Condiciones de uso", "/pfp-condiciones.html", f"""
  <p>Estas condiciones regulan el uso de Personal Finance PRO (en adelante, «la app»): la versión web en <a href="https://app.juanradomenech.com">app.juanradomenech.com</a> y las apps para Android y iPhone. Al crear una cuenta o contratar PRO las aceptas. Cómo se tratan tus datos está en la <a href="/pfp-privacidad.html">política de privacidad</a>.</p>

  <h2>1. Quién presta el servicio</h2>
  <p>{e(L["titular"])}, NIF {e(L["nif"])}, con domicilio en {e(L["domicilio"])}. Correo de contacto y soporte: <a href="mailto:{c}">{c}</a>.</p>

  <h2>2. Qué es la app</h2>
  <p>Una herramienta para llevar tu presupuesto personal: apuntas gastos escribiendo, dictando o fotografiando tickets, y una inteligencia artificial los coloca en su partida. También puedes llevar la tesorería de tus cuentas y conciliarla con los movimientos de tu banco. Es una ayuda para organizarte, no asesoramiento financiero, fiscal ni de inversión.</p>
  <p>Es una app de <strong>finanzas personales</strong>, para una persona o una familia. No está pensada para llevar la contabilidad de una empresa o de un autónomo: no gestiona facturas, IVA, nóminas ni impuestos de actividades económicas.</p>
  <p>La IA puede equivocarse al leer un ticket, al interpretar un mensaje o al proponer una partida. Revisa lo que importa y corrígelo cuando haga falta.</p>

  <h2>3. Tu cuenta</h2>
  <ul>
    <li>Necesitas una cuenta: con tu correo y contraseña, o con Google o Apple. Es personal, para una persona, y debes tener al menos 14 años.</li>
    <li>Guarda bien tu contraseña. Si crees que alguien ha entrado en tu cuenta, cámbiala y escríbeme.</li>
    <li>Puedes borrar la cuenta cuando quieras en «Mi cuenta → Borrar mi cuenta».</li>
  </ul>

  <h2>4. Planes</h2>
  <ul>
    <li><strong>Free (gratis):</strong> el panel de presupuesto, 100 créditos de IA en total y hasta 10 elementos en Historial (tickets), Artículos y Análisis (artículos) y Tesorería (movimientos). Cada ticket o mensaje que lee la IA gasta un crédito. Al llegar al límite, la sección pasa a ser PRO; tus datos no se borran.</li>
    <li><strong>PRO:</strong> todas las secciones y la IA sin límite de créditos, el asesor financiero IA y la conciliación bancaria. Cuesta <strong>1,99 € al mes</strong> o <strong>19,99 € al año</strong>, IVA incluido.</li>
  </ul>
  <p>Hago un uso razonable de la IA para mantener el servicio: si una cuenta hiciera un uso claramente abusivo o automatizado, podría limitarla avisando antes por correo.</p>

  <h2>5. Prueba gratis, pago y renovación (web)</h2>
  <ul>
    <li>Al contratar PRO en la web tienes <strong>14 días de prueba gratis</strong>. Si no cancelas antes de que terminen, se cobra el primer periodo (mes o año) y la suscripción <strong>se renueva automáticamente</strong> cada periodo al mismo precio hasta que la canceles.</li>
    <li>El pago lo gestiona Stripe. La app nunca ve ni guarda los datos de tu tarjeta.</li>
    <li>Recibirás la factura de cada cobro en tu correo y podrás descargarlas desde «Mi cuenta → Plan y facturación».</li>
    <li>Si cambio el precio, te avisaré por correo con al menos 30 días de antelación; el nuevo precio solo se aplicará a partir de la siguiente renovación y podrás cancelar antes sin coste.</li>
  </ul>

  <h2>6. Si contratas desde la app de Android o de iPhone</h2>
  <p>Si contratas PRO dentro de la app descargada de Google Play o del App Store, el cobro, la renovación, las facturas y la cancelación los gestiona esa tienda con su propio sistema de pago y sus condiciones. El precio es el que muestra la tienda en el momento de la compra, y la suscripción se renueva automáticamente salvo que la canceles al menos 24 horas antes del final del periodo. Para cancelar, hazlo desde los ajustes de suscripciones de tu cuenta de Google o de Apple. Los reembolsos de esas compras se piden a la tienda. Puedes recuperar tu compra en otro dispositivo con «Restaurar compras».</p>
  <p>Si usas la app de iPhone, también se aplica el <a href="https://www.apple.com/legal/internet-services/itunes/dev/stdeula/" target="_blank" rel="noopener">contrato de licencia estándar de Apple</a>, en lo que no contradiga estas condiciones.</p>

  <h2>6 bis. Pago único de un año con Bizum (web)</h2>
  <ul>
    <li>En la web también puedes pagar <strong>un año de PRO con Bizum</strong> por 19,99 €, IVA incluido. Es un <strong>pago único</strong>: no es una suscripción y <strong>no se renueva automáticamente</strong>.</li>
    <li>PRO queda activo durante 12 meses desde el pago. Si vuelves a pagar antes de que termine, el nuevo año se suma al que te queda.</li>
    <li>Unos días antes de que caduque, la app te avisará para que lo renueves si quieres (con Bizum o con la suscripción). Si no renuevas, tu cuenta pasa al plan Free y conservas todos tus datos.</li>
    <li>El pago lo gestiona Stripe: autorizas el cobro en la app de tu banco y la app nunca ve tus datos bancarios.</li>
    <li>Tienes 14 días naturales desde el pago para desistir: escríbeme a <a href="mailto:{c}">{c}</a> y te devuelvo el importe completo.</li>
  </ul>

  <h2>7. Precio de lanzamiento Black Friday (promoción terminada)</h2>
  <p>La promoción terminó el 30 de noviembre de 2026. Quien contrató PRO en la web (app.juanradomenech.com) durante la promoción tiene un <strong>20 % de descuento para siempre</strong>: 1,59 € al mes o 15,99 € al año, IVA incluido. El descuento se mantiene en todas las renovaciones y si cambias entre mensual y anual, mientras la suscripción siga activa. Si la cancelas y vuelves a contratar más adelante, se aplicará el precio vigente en ese momento.</p>

  <h2>8. Cancelar y cambiar de plan (web)</h2>
  <ul>
    <li>Puedes cancelar cuando quieras desde «Mi cuenta → Plan y facturación». La cancelación es efectiva al final del periodo ya pagado: hasta entonces sigues teniendo PRO y no se vuelve a cobrar.</li>
    <li>Si pasas de mensual a anual, el cambio es inmediato y se descuenta la parte no usada del mes. Si pasas de anual a mensual, el cambio se aplica al terminar el año pagado.</li>
    <li>Los periodos ya pagados no se devuelven de forma parcial, salvo lo previsto en el apartado siguiente o lo que diga la ley.</li>
  </ul>

  <h2>9. Derecho de desistimiento</h2>
  <p>Como consumidor, tienes 14 días naturales desde que contratas PRO para desistir sin dar explicaciones (artículos 102 y siguientes de la Ley General para la Defensa de los Consumidores y Usuarios). En la web, esos 14 días coinciden con la prueba gratis: si cancelas dentro de la prueba, no se te cobra nada.</p>
  <p>Además, si se te ha hecho el primer cobro en la web y me lo pides en los 14 días siguientes escribiendo a <a href="mailto:{c}">{c}</a>, te devuelvo ese primer importe completo.</p>

  <h2>10. Conciliación bancaria y banco conectado</h2>
  <ul>
    <li><strong>Con el extracto:</strong> puedes subir el extracto que descargas de tu banco (Excel, CSV o Norma 43). El archivo se lee en tu dispositivo y solo se guardan los movimientos que confirmes.</li>
    <li><strong>Con el banco conectado</strong> (cuando esté disponible en tu plan): la conexión la presta <strong>Enable Banking Oy</strong>, entidad autorizada en la Unión Europea para el servicio de información sobre cuentas. Te identificas en la web o la app de tu propio banco: la app nunca ve ni guarda tus claves. El acceso es <strong>solo de lectura</strong> (saldos y movimientos): la app no puede hacer pagos ni transferencias.</li>
    <li>El permiso dura el plazo que fija tu banco (normalmente 90 o 180 días) y lo puedes renovar o quitar cuando quieras desde Tesorería. Por la normativa europea de pagos, al caducar hay que volver a autorizarlo en el banco.</li>
    <li>La conexión depende de tu banco y de Enable Banking: puede haber cortes o retrasos en la descarga que no dependen de mí. Revisa la conciliación antes de darla por buena.</li>
  </ul>

  <h2>11. Uso correcto</h2>
  <p>No uses la app para fines ilegales, para subir contenido que no sea tuyo o que no tengas derecho a subir, ni para intentar acceder a datos de otras personas, saturar el servicio o copiarlo. Si lo haces, podré suspender la cuenta.</p>

  <h2>12. Propiedad intelectual</h2>
  <p>La app, su diseño, su código y su marca son de {e(L["titular"])}. Tus datos son tuyos: puedes descargarlos cuando quieras en «Mi cuenta → Descargar mis datos».</p>

  <h2>13. Disponibilidad y responsabilidad</h2>
  <p>Pongo los medios razonables para que la app funcione bien y tus datos se guarden de forma segura, pero puede haber interrupciones por mantenimiento o por fallos de los proveedores. Las decisiones económicas que tomes con la información de la app son tuyas. Nada de esto limita los derechos que te reconoce la ley como consumidor.</p>

  <h2>14. Cambios en estas condiciones</h2>
  <p>Si cambio algo importante, te avisaré por correo o dentro de la app con al menos 30 días de antelación. Si no estás de acuerdo, puedes cancelar antes de que entren en vigor.</p>

  <h2>15. Ley aplicable</h2>
  <p>Se aplica la ley española. Si eres consumidor, son competentes los juzgados de tu domicilio. También puedes usar la plataforma europea de resolución de litigios en línea.</p>""")


def pfp_privacidad():
    L = C["legal"]
    c = e(L["correo_legal"])
    return pagina("Personal Finance PRO · Política de privacidad", "/pfp-privacidad.html", f"""
  <p>Esta política explica qué datos trata Personal Finance PRO («la app»: la web <a href="https://app.juanradomenech.com">app.juanradomenech.com</a> y las apps para Android y iPhone), para qué y qué derechos tienes. Las condiciones del servicio están en las <a href="/pfp-condiciones.html">condiciones de uso</a>.</p>

  <h2>1. Responsable</h2>
  <p>{e(L["titular"])}, NIF {e(L["nif"])}, {e(L["domicilio"])}. Correo: <a href="mailto:{c}">{c}</a>.</p>

  <h2>2. Qué datos tratamos</h2>
  <ul>
    <li><strong>Cuenta:</strong> tu nombre, tu correo y, si entras con Google o Apple, el identificador de esa cuenta y tu foto de perfil.</li>
    <li><strong>Lo que guardas en la app:</strong> categorías, presupuesto y gastos; los tickets (la imagen comprimida y lo que la IA lee de ella); los artículos; los movimientos y saldos de tesorería; los mensajes que escribes o dictas para apuntar gastos; las preguntas al asesor IA; y las reglas que la app aprende para proponerte partidas.</li>
    <li><strong>Datos bancarios, solo si los usas:</strong>
      <ul>
        <li>Si subes un extracto, el archivo se lee en tu dispositivo y no se guarda: solo se guardan los movimientos que confirmes.</li>
        <li>Si conectas un banco, se guardan el nombre del banco, el nombre de la cuenta, los cuatro últimos dígitos del IBAN, el saldo y los movimientos (fecha, concepto, importe). Nunca tus claves del banco.</li>
      </ul></li>
    <li><strong>Suscripción:</strong> plan, fechas, estado del pago y facturas. Nunca los datos de tu tarjeta.</li>
    <li><strong>Tickets por correo</strong> (si usas tu dirección de tickets): de los correos que reenvías a ella, el remitente, el asunto, los adjuntos (PDF o fotos) y, si no traen adjuntos, el texto del mensaje. Se borran del servidor en cuanto la app los recoge y se guardan como un ticket más.</li>
    <li><strong>Uso y técnicos:</strong> créditos de IA gastados, fecha de la última conexión y los datos técnicos que usan nuestros proveedores para proteger el servicio frente a abusos (por ejemplo, la verificación de que las peticiones vienen de la app).</li>
  </ul>
  <p>La app no usa cookies de publicidad ni de analítica. Guarda una copia de tus datos en el dispositivo para funcionar sin conexión.</p>

  <h2>3. Para qué y con qué base</h2>
  <ul>
    <li><strong>Prestarte el servicio</strong> (guardar tu presupuesto, leer tickets y mensajes con IA, conciliar tus cuentas, darte soporte): ejecución del contrato que aceptas al registrarte.</li>
    <li><strong>Conectar tu banco:</strong> tu consentimiento expreso, que das en tu propio banco y puedes retirar en cualquier momento desconectándolo.</li>
    <li><strong>Cobrar y facturar:</strong> ejecución del contrato y cumplimiento de obligaciones legales (fiscales).</li>
    <li><strong>Proteger el servicio</strong> frente a fraudes y abusos: interés legítimo.</li>
  </ul>
  <p>No se usan tus datos para publicidad ni se venden. No se toman decisiones automatizadas con efectos jurídicos sobre ti: las propuestas de la IA son sugerencias que tú revisas.</p>

  <h2>4. Quién más los trata</h2>
  <p>Solo los proveedores que necesito para prestar el servicio, con contrato de encargo del tratamiento:</p>
  <ul>
    <li><strong>Google</strong> (Google Ireland Limited y Google LLC): Firebase para el acceso, la base de datos, el almacenamiento y las funciones del servidor; Gemini, la IA que lee tickets y mensajes; y reCAPTCHA y App Check, para proteger la app frente a abusos.</li>
    <li><strong>Stripe</strong> (Stripe Payments Europe, Ltd.): pagos y facturas de las suscripciones de la web.</li>
    <li><strong>RevenueCat</strong> (RevenueCat, Inc.): gestión de las suscripciones compradas en las apps de Android y iPhone.</li>
    <li><strong>Enable Banking</strong> (Enable Banking Oy, Finlandia): solo si conectas un banco, para descargar tus saldos y movimientos.</li>
    <li><strong>Mailgun</strong> (Mailgun Technologies, Inc., del grupo Sinch), en su región de la Unión Europea: solo si reenvías tickets a tu dirección de tickets, para recibir esos correos.</li>
    <li><strong>GitHub</strong> (GitHub, Inc.): alojamiento de la web de la app, que solo registra los datos técnicos de acceso.</li>
  </ul>
  <p>Si contratas en Google Play o en el App Store, Google o Apple tratan los datos de la compra como responsables independientes, según sus propias políticas. No se ceden datos a nadie más salvo obligación legal.</p>

  <h2>5. Transferencias fuera del Espacio Económico Europeo</h2>
  <p>Algunos de estos proveedores pueden tratar datos en Estados Unidos. Se hace con las garantías del RGPD: el Marco de Privacidad de Datos UE-EE. UU. o las cláusulas contractuales tipo de la Comisión Europea. Tus datos de la app se guardan en servidores de Google en Europa.</p>

  <h2>6. Cuánto tiempo</h2>
  <ul>
    <li>Mientras tengas la cuenta.</li>
    <li>Si la borras en «Mi cuenta → Borrar mi cuenta», se eliminan al momento tu presupuesto, tickets, artículos, tesorería, las conexiones con bancos y sus movimientos, y tu usuario. También puedes pedírmelo por correo y lo hago en un máximo de 30 días.</li>
    <li>Si desconectas un banco, se cierra el permiso y se borran los movimientos descargados que no hayas apuntado.</li>
    <li>Los datos de facturación se guardan el tiempo que obliga la ley fiscal.</li>
  </ul>

  <h2>7. Permisos en el móvil</h2>
  <ul>
    <li><strong>Cámara y fotos:</strong> solo cuando pulsas «Cargar ticket», para hacer o elegir la foto del ticket.</li>
    <li><strong>Micrófono:</strong> solo cuando pulsas el micrófono, para dictar un gasto. El dictado lo convierte en texto el servicio de reconocimiento de voz de tu teléfono (en la web, el de tu navegador).</li>
  </ul>
  <p>Puedes quitar estos permisos cuando quieras en los ajustes del teléfono.</p>

  <h2>8. Seguridad</h2>
  <p>Los datos viajan cifrados y se guardan en la nube de Google con acceso restringido: cada usuario solo puede leer y escribir lo suyo. Como administrador, solo consulto los datos de cuenta y de uso cuando hace falta para dar soporte o mantener el servicio. Las claves de los servicios (IA, pagos, banco) nunca están en tu dispositivo.</p>

  <h2>9. Menores</h2>
  <p>La app no está dirigida a menores de 14 años y no deben registrarse.</p>

  <h2>10. Tus derechos</h2>
  <p>Puedes pedir acceso, rectificación, supresión, oposición, limitación y portabilidad, y retirar tu consentimiento, escribiendo a <a href="mailto:{c}">{c}</a>. Desde la app puedes descargar tus datos («Mi cuenta → Descargar mis datos») y borrar tu cuenta. Si crees que no se han respetado tus derechos, puedes reclamar ante la Agencia Española de Protección de Datos (<a href="https://www.aepd.es" target="_blank" rel="noopener">aepd.es</a>).</p>

  <h2>11. Cambios</h2>
  <p>Si cambio algo importante de esta política, te avisaré por correo o dentro de la app.</p>""")


def pmp_condiciones():
    L = C["legal"]
    c = e(L["correo_legal"])
    return pagina("Personal Memory · Condiciones de uso", "/pmp-condiciones.html", f"""
  <p>Estas condiciones regulan el uso de Personal Memory (en adelante, «la app»): la versión web en <a href="https://app.juanradomenech.com/pmp/">app.juanradomenech.com/pmp</a> y la app para iPhone. Al crear una cuenta o entrar con ella las aceptas. Cómo se tratan tus datos está en la <a href="/pmp-privacidad.html">política de privacidad</a>.</p>

  <h2>1. Quién presta el servicio</h2>
  <p>{e(L["titular"])}, NIF {e(L["nif"])}, con domicilio en {e(L["domicilio"])}. Correo de contacto y soporte: <a href="mailto:{c}">{c}</a>.</p>

  <h2>2. Qué es la app</h2>
  <p>Una herramienta para no olvidar las cosas que tienes que hacer: escribes, dictas, fotografías o reenvías por correo lo que tienes pendiente, y una inteligencia artificial lo convierte en tareas colocadas en una línea del tiempo, con su día, su hora y un aviso. Puedes compartir tareas con otras personas.</p>
  <p>La IA puede equivocarse al interpretar una frase, una foto o un correo (por ejemplo, en una fecha o una hora). Revisa lo que importa y corrígelo tocando la tarea.</p>
  <p>Los avisos dependen de que los permitas en tu dispositivo y de que este esté encendido. No uses la app como único recordatorio de citas médicas, plazos legales o cualquier cosa cuyo olvido pueda causarte un perjuicio grave.</p>

  <h2>3. Precio</h2>
  <p>Personal Memory es <strong>gratis</strong>: no tiene planes de pago, ni compras dentro de la app, ni publicidad.</p>

  <h2>4. Tu cuenta</h2>
  <ul>
    <li>Necesitas una cuenta: con tu correo y contraseña, o con Google o Apple. Es la misma cuenta de <a href="/personalfinance.html">Personal Finance PRO</a>. Es personal y debes tener al menos 14 años.</li>
    <li>Guarda bien tu contraseña. Si crees que alguien ha entrado en tu cuenta, cámbiala y escríbeme.</li>
    <li>Puedes borrar la cuenta cuando quieras en «Mi cuenta → Borrar mi cuenta». Al ser la misma cuenta, se borran también tus datos de Personal Finance PRO.</li>
  </ul>

  <h2>5. Compartir tareas</h2>
  <p>Cuando compartes una tarea, las personas que añades ven esa tarea (título, fecha, notas y quién más la comparte) y pueden marcarla como hecha. Solo comparte con quien quieras que la vea. Esas personas reciben un correo avisándoles. Si alguien te comparte una tarea, puedes salir de ella.</p>

  <h2>6. Tareas por correo</h2>
  <p>Puedes crear una dirección propia en @pmp.juanradomenech.com y reenviarle correos para convertirlos en tareas. Solo se aceptan correos enviados desde tu propia dirección o desde las que autorices.</p>

  <h2>7. Uso correcto</h2>
  <p>No uses la app para fines ilegales, para molestar a otras personas compartiéndoles tareas o enviándoles avisos que no quieren, para subir contenido que no tengas derecho a subir, ni para intentar acceder a datos de otras personas, saturar el servicio o copiarlo. Si lo haces, podré suspender la cuenta. Hago un uso razonable de la IA: si una cuenta hiciera un uso claramente abusivo o automatizado, podría limitarla avisando antes por correo.</p>

  <h2>8. Propiedad intelectual</h2>
  <p>La app, su diseño, su código y su marca son de {e(L["titular"])}. Tus datos son tuyos: puedes descargarlos cuando quieras en «Mi cuenta → Descargar mis datos».</p>

  <h2>9. App de iPhone</h2>
  <p>Si usas la app de iPhone, también se aplica el <a href="https://www.apple.com/legal/internet-services/itunes/dev/stdeula/" target="_blank" rel="noopener">contrato de licencia estándar de Apple</a>, en lo que no contradiga estas condiciones.</p>

  <h2>10. Disponibilidad y responsabilidad</h2>
  <p>Pongo los medios razonables para que la app funcione bien y tus datos se guarden de forma segura, pero puede haber interrupciones por mantenimiento o por fallos de los proveedores. Nada de esto limita los derechos que te reconoce la ley como consumidor.</p>

  <h2>11. Cambios en estas condiciones</h2>
  <p>Si cambio algo importante, te avisaré por correo o dentro de la app con al menos 30 días de antelación. Si no estás de acuerdo, puedes dejar de usarla y borrar tu cuenta.</p>

  <h2>12. Ley aplicable</h2>
  <p>Se aplica la ley española. Si eres consumidor, son competentes los juzgados de tu domicilio.</p>""")


def pmp_privacidad():
    L = C["legal"]
    c = e(L["correo_legal"])
    return pagina("Personal Memory · Política de privacidad", "/pmp-privacidad.html", f"""
  <p>Esta política explica qué datos trata Personal Memory («la app»: la web <a href="https://app.juanradomenech.com/pmp/">app.juanradomenech.com/pmp</a> y la app para iPhone), para qué y qué derechos tienes. Las condiciones del servicio están en las <a href="/pmp-condiciones.html">condiciones de uso</a>.</p>

  <h2>1. Responsable</h2>
  <p>{e(L["titular"])}, NIF {e(L["nif"])}, {e(L["domicilio"])}. Correo: <a href="mailto:{c}">{c}</a>.</p>

  <h2>2. Qué datos tratamos</h2>
  <ul>
    <li><strong>Cuenta:</strong> tu nombre, tu correo y, si entras con Google o Apple, el identificador de esa cuenta y tu foto de perfil. Es la misma cuenta de Personal Finance PRO.</li>
    <li><strong>Tus tareas:</strong> título, notas, día, hora, categoría, prioridad, aviso, las personas que mencionas y, si las compartes, el nombre y el correo de las personas con quien las compartes. También tus grupos para compartir.</li>
    <li><strong>Lo que escribes, dictas o fotografías:</strong> el texto se envía a la IA para convertirlo en tareas. Las fotos y los PDF también se envían a la IA para leerlos, pero <strong>no se guardan</strong>: solo se guardan las tareas que salen de ellos.</li>
    <li><strong>Tareas por correo</strong> (si creas tu dirección @pmp.juanradomenech.com): de los correos que le reenvías, el remitente, el asunto, el texto y los adjuntos. Se borran del servidor en cuanto la app los recoge y los convierte en tareas. También se guardan las direcciones que autorizas como remitentes.</li>
    <li><strong>Técnicos:</strong> los datos que usan nuestros proveedores para proteger el servicio frente a abusos (por ejemplo, la verificación de que las peticiones vienen de la app) y el número de avisos por correo enviados cada día.</li>
  </ul>
  <p>La app no usa cookies de publicidad ni de analítica, ni rastrea lo que haces en otras apps o webs. Guarda una copia de tus tareas en el dispositivo para funcionar sin conexión.</p>

  <h2>3. Para qué y con qué base</h2>
  <ul>
    <li><strong>Prestarte el servicio</strong> (guardar y mostrar tus tareas, convertir tus mensajes, fotos y correos en tareas con IA, avisarte, compartir tareas y avisar por correo a quien se las compartes, darte soporte): ejecución del contrato que aceptas al registrarte.</li>
    <li><strong>Correo de cada noche con tus tareas del día</strong> (a las 00:00, solo los días que tienes tareas y solo a cuentas con el correo verificado): interés legítimo en ayudarte a organizar tu día. Puedes desactivarlo cuando quieras en «Mi cuenta» o con el enlace «Dejar de recibirlo» de cada correo.</li>
    <li><strong>Proteger el servicio</strong> frente a fraudes y abusos: interés legítimo.</li>
  </ul>
  <p>No se usan tus datos para publicidad ni se venden. No se toman decisiones automatizadas con efectos jurídicos sobre ti: lo que propone la IA son tareas que tú puedes cambiar o borrar.</p>

  <h2>4. Quién más los trata</h2>
  <p>Solo los proveedores que necesito para prestar el servicio, con contrato de encargo del tratamiento:</p>
  <ul>
    <li><strong>Google</strong> (Google Ireland Limited y Google LLC): Firebase para el acceso, la base de datos y las funciones del servidor; Gemini, la IA que convierte lo que escribes, dictas, fotografías o reenvías en tareas; y reCAPTCHA y App Check, para proteger la app frente a abusos.</li>
    <li><strong>Resend</strong> (Resend, Inc.), en su región de la Unión Europea: recibir los correos que reenvías a tu dirección @pmp enviar los avisos por correo a las personas con quien compartes una tarea y enviarte el correo de cada noche con tus tareas del día.</li>
    <li><strong>GitHub</strong> (GitHub, Inc.): alojamiento de la web de la app, que solo registra los datos técnicos de acceso.</li>
  </ul>
  <p>Las personas con quien compartes una tarea ven esa tarea y tu nombre. No se ceden datos a nadie más salvo obligación legal.</p>

  <h2>5. Transferencias fuera del Espacio Económico Europeo</h2>
  <p>Algunos de estos proveedores pueden tratar datos en Estados Unidos. Se hace con las garantías del RGPD: el Marco de Privacidad de Datos UE-EE. UU. o las cláusulas contractuales tipo de la Comisión Europea. Tus tareas se guardan en servidores de Google en Europa.</p>

  <h2>6. Cuánto tiempo</h2>
  <ul>
    <li>Mientras tengas la cuenta.</li>
    <li>En «Mi cuenta → Borrar mis datos de PMP» puedes borrar tus tareas y grupos sin borrar la cuenta.</li>
    <li>Si borras la cuenta en «Mi cuenta → Borrar mi cuenta», se eliminan al momento tus tareas, grupos, tu dirección @pmp, tus datos de Personal Finance PRO y tu usuario; de las tareas que otras personas te compartieron solo se te quita a ti. También puedes pedírmelo por correo y lo hago en un máximo de 30 días.</li>
  </ul>

  <h2>7. Permisos en el móvil</h2>
  <ul>
    <li><strong>Micrófono y reconocimiento de voz:</strong> solo cuando pulsas el micrófono, para dictar una tarea. La voz la convierte en texto el reconocimiento de voz de Apple (en la web, el de tu navegador); a la app solo llega el texto.</li>
    <li><strong>Cámara y fotos:</strong> solo cuando pulsas la cámara, para hacer o elegir la foto de una carta, una cita o un documento.</li>
    <li><strong>Notificaciones:</strong> para avisarte de tus tareas. Los avisos los programa tu propio teléfono.</li>
  </ul>
  <p>Puedes quitar estos permisos cuando quieras en los ajustes del teléfono.</p>

  <h2>8. Seguridad</h2>
  <p>Los datos viajan cifrados y se guardan en la nube de Google con acceso restringido: cada persona solo puede ver sus tareas y las que le comparten. Como administrador, solo consulto los datos cuando hace falta para dar soporte o mantener el servicio. Las claves de los servicios nunca están en tu dispositivo.</p>

  <h2>9. Menores</h2>
  <p>La app no está dirigida a menores de 14 años y no deben registrarse.</p>

  <h2>10. Tus derechos</h2>
  <p>Puedes pedir acceso, rectificación, supresión, oposición, limitación y portabilidad escribiendo a <a href="mailto:{c}">{c}</a>. Desde la app puedes descargar tus datos («Mi cuenta → Descargar mis datos») y borrar tu cuenta. Si crees que no se han respetado tus derechos, puedes reclamar ante la Agencia Española de Protección de Datos (<a href="https://www.aepd.es" target="_blank" rel="noopener">aepd.es</a>).</p>

  <h2>11. Cambios</h2>
  <p>Si cambio algo importante de esta política, te avisaré por correo o dentro de la app.</p>""")


def cookies():
    if not GA:
        return pagina("Política de cookies", "/cookies.html", '''
  <p>Esta web <strong>no usa cookies</strong>: ni propias ni de terceros, ni de analítica ni de publicidad. Tampoco guarda nada en tu navegador. Por eso no verás ningún aviso de cookies.</p>
  <p>Las tipografías se sirven desde este mismo dominio, sin llamar a servicios externos.</p>''')
    return pagina("Política de cookies", "/cookies.html", '''
  <p>Esta web usa cookies de analítica de <strong>Google Analytics</strong> para saber cuántas personas la visitan, cómo llegan y qué páginas leen. <strong>Solo se activan si las aceptas</strong> en el aviso que aparece al entrar. Si las rechazas, la web funciona igual.</p>
  <h2>Qué cookies se usan</h2>
  <ul>
    <li><strong>_ga</strong> (Google Analytics): distingue a los visitantes de forma anónima. Dura 2 años.</li>
    <li><strong>_ga_&lt;ID&gt;</strong> (Google Analytics): guarda el estado de la sesión. Dura 2 años.</li>
  </ul>
  <p>Además, la web guarda en tu navegador (almacenamiento local, no es una cookie) si aceptaste o rechazaste, para no volver a preguntarte: <strong>jd_cookies</strong>. Es necesaria y no se envía a nadie.</p>
  <h2>Quién las gestiona</h2>
  <p>Google Ireland Limited. Los datos pueden transferirse a Estados Unidos al amparo del Marco de Privacidad de Datos UE-EE. UU. Más información en la <a href="https://policies.google.com/technologies/partner-sites?hl=es" target="_blank" rel="noopener">información de Google sobre cómo usa los datos</a>.</p>
  <h2>Cómo cambiar tu decisión</h2>
  <p>Puedes cambiarla cuando quieras con el botón <strong>«Configurar cookies»</strong> del pie de cualquier página, o borrando las cookies desde los ajustes de tu navegador.</p>''')


def error404():
    return head("Página no encontrada · Juanra Doménech", "Esta página no existe.", "/404.html", False) + f'''</head>
<body>
{cabecera()}
<main id="contenido" class="error">
  <h1>404</h1>
  <p>Esta carretera no lleva a ninguna parte.</p>
  <p><a class="boton boton--lg" href="/">Volver al inicio</a></p>
</main>
{scripts()}
</body>
</html>
'''



def ph_condiciones():
    return pagina("Personal Health · Condiciones de uso", "/ph-condiciones.html", """

  <p>Estas condiciones regulan el uso de Personal Health (en adelante, «la app»): la versión web en <a href="https://app.juanradomenech.com/ph/">app.juanradomenech.com/ph</a> y la app para iPhone. Al crear una cuenta o entrar con ella las aceptas. Cómo se tratan tus datos está en la <a href="/ph-privacidad.html">política de privacidad</a>.</p>

  <h2>1. Quién presta el servicio</h2>
  <p>Juan Ramón Doménech Casanova, NIF 21663949L, con domicilio en Omet, 3 · 03810 Benilloba (Alicante). Correo de contacto y soporte: <a href="mailto:juanra.domenech@gmail.com">juanra.domenech@gmail.com</a>.</p>

  <h2>2. Qué es la app</h2>
  <p>Una herramienta para que el paciente comparta con su médico, antes de la consulta, un resumen de los datos de su wearable. El médico invita al paciente a una cita; el paciente conecta su cuenta de Whoop, revisa el informe, elige qué compartir, añade el motivo y el contexto, y lo envía. El médico recibe un informe que se lee en pocos minutos.</p>

  <h2>3. Lo que la app no es</h2>
  <ul>
    <li><strong>No es un producto sanitario ni hace diagnósticos.</strong> El informe solo describe cómo han cambiado tus datos frente a tu propia media. No interpreta, no da alertas y no prioriza pacientes.</li>
    <li><strong>No sustituye la consulta médica</strong> ni sirve para urgencias. Si te encuentras mal, llama al 112 o acude a tu centro de salud.</li>
    <li>Los datos vienen de tu wearable, que puede medir con error o tener días sin datos. El informe indica cuántos días tienen datos.</li>
    <li>El médico decide si usa o no el informe y cómo, según su criterio profesional.</li>
  </ul>

  <h2>4. Precio y fase de piloto</h2>
  <p>Personal Health es <strong>gratis</strong> durante el piloto: no tiene planes de pago, ni compras dentro de la app, ni publicidad. El piloto es por invitación y con plazas limitadas. Si en el futuro la app tuviera un precio, te lo diría antes y podrías decidir si sigues.</p>

  <h2>5. Tu cuenta</h2>
  <ul>
    <li>Necesitas una cuenta: con tu correo y contraseña, o con Google o Apple. Es personal y debes tener al menos 18 años.</li>
    <li>Al crearla eliges si eres paciente o médico, y no se puede cambiar después.</li>
    <li>Si eres médico, declaras que eres un profesional sanitario colegiado y que usarás los informes solo para atender a los pacientes que te los envían, con el secreto profesional que te obliga.</li>
    <li>Guarda bien tu contraseña. Si crees que alguien ha entrado en tu cuenta, cámbiala y escríbeme.</li>
    <li>Puedes borrar la cuenta cuando quieras en «Mi cuenta → Borrar mi cuenta».</li>
  </ul>

  <h2>6. Conexión con Whoop</h2>
  <p>Para preparar el informe, autorizas a la app a leer tus datos de Whoop (solo lectura). Necesitas tener tu propia cuenta de Whoop, que se rige por sus condiciones. Puedes desconectar Whoop desde la app cuando quieras.</p>

  <h2>7. Compartir un informe</h2>
  <p>Un informe solo llega al médico que te invitó y solo cuando tú pulsas «Enviar». Antes ves exactamente lo que verá. El médico puede verlo hasta 30 días después de la cita. Puedes retirarle el acceso cuando quieras, aunque lo que ya haya anotado o guardado en su consulta queda bajo su responsabilidad.</p>

  <h2>8. Uso correcto</h2>
  <p>No uses la app para fines ilegales, para hacerte pasar por un médico o por otra persona, para invitar a quien no es tu paciente, para intentar acceder a datos de otras personas, ni para saturar o copiar el servicio. Si lo haces, podré suspender la cuenta.</p>

  <h2>9. Propiedad intelectual</h2>
  <p>La app, su diseño, su código y su marca son de Juan Ramón Doménech Casanova. Tus datos son tuyos.</p>

  <h2>10. App de iPhone</h2>
  <p>Si usas la app de iPhone, también se aplica el <a href="https://www.apple.com/legal/internet-services/itunes/dev/stdeula/" target="_blank" rel="noopener">contrato de licencia estándar de Apple</a>, en lo que no contradiga estas condiciones.</p>

  <h2>11. Disponibilidad y responsabilidad</h2>
  <p>Pongo los medios razonables para que la app funcione bien y tus datos se guarden de forma segura, pero puede haber interrupciones por mantenimiento o por fallos de los proveedores (incluido Whoop). Nada de esto limita los derechos que te reconoce la ley como consumidor.</p>

  <h2>12. Cambios en estas condiciones</h2>
  <p>Si cambio algo importante, te avisaré por correo o dentro de la app con al menos 30 días de antelación. Si no estás de acuerdo, puedes dejar de usarla y borrar tu cuenta.</p>

  <h2>13. Ley aplicable</h2>
  <p>Se aplica la ley española. Si eres consumidor, son competentes los juzgados de tu domicilio.</p>
""")


def ph_privacidad():
    return pagina("Personal Health · Política de privacidad", "/ph-privacidad.html", """

  <p>Esta política explica qué datos trata Personal Health («la app»: la web <a href="https://app.juanradomenech.com/ph/">app.juanradomenech.com/ph</a> y la app para iPhone), para qué y qué derechos tienes. La app trata <strong>datos de salud</strong>, que la ley protege de forma especial, y por eso solo los trata con tu consentimiento expreso. Las condiciones del servicio están en las <a href="/ph-condiciones.html">condiciones de uso</a>.</p>
  <p>Personal Health está en fase de piloto, con un número reducido de pacientes y médicos invitados.</p>

  <h2>1. Responsable</h2>
  <p>Juan Ramón Doménech Casanova, NIF 21663949L, Omet, 3 · 03810 Benilloba (Alicante). Correo: <a href="mailto:juanra.domenech@gmail.com">juanra.domenech@gmail.com</a>.</p>
  <p>Cuando un médico abre tu informe, toma notas o lo guarda en PDF para su consulta, ese médico (o su centro) es responsable de lo que hace con esa información según sus propias obligaciones profesionales y de protección de datos.</p>

  <h2>2. Qué datos tratamos</h2>
  <p><strong>Si eres paciente:</strong></p>
  <ul>
    <li><strong>Cuenta:</strong> tu nombre, tu correo y, si entras con Google o Apple, el identificador de esa cuenta. Es una cuenta propia de Personal Health, separada de las demás apps de juanradomenech.com.</li>
    <li><strong>Conexión con Whoop:</strong> la autorización que das a la app para leer tus datos de Whoop (se guarda solo en el servidor, nunca en tu dispositivo) y tu nombre en Whoop.</li>
    <li><strong>Datos de salud que lee la app de Whoop:</strong> de los últimos 146 días, tu sueño (duración y fases), variabilidad de la frecuencia cardiaca, frecuencia cardiaca en reposo, recuperación y carga diaria. La app los lee, calcula medias y <strong>no guarda los datos diarios</strong>: solo guarda el informe resultante (medias semanales de las 8 últimas semanas y tu media de los 90 días anteriores).</li>
    <li><strong>Lo que añades al informe:</strong> qué métricas decides compartir, el motivo de la consulta y el contexto que escribas (por ejemplo, un viaje o una lesión, con sus fechas).</li>
    <li><strong>Invitaciones:</strong> el código de la invitación de tu médico y la fecha de la cita.</li>
  </ul>
  <p><strong>Si eres médico:</strong> tu nombre, correo, especialidad y centro; las invitaciones que creas (nombre del paciente, correo si lo pones y fecha de la cita) y las notas que escribes sobre cada informe.</p>
  <p><strong>Técnicos:</strong> los datos que usan nuestros proveedores para proteger el servicio frente a abusos y los registros técnicos de acceso.</p>
  <p>La app no usa cookies de publicidad ni de analítica, ni rastrea lo que haces en otras apps o webs. No usa inteligencia artificial para analizar tus datos.</p>

  <h2>3. Para qué y con qué base</h2>
  <ul>
    <li><strong>Preparar tu informe y enviárselo al médico que elijas:</strong> tu <strong>consentimiento expreso</strong> (artículos 6.1.a y 9.2.a del RGPD). Lo das al conectar Whoop y, para cada informe, al pulsar «Enviar». Puedes retirarlo cuando quieras: desconectando Whoop, retirando el acceso a un informe o borrando tu cuenta.</li>
    <li><strong>Gestionar tu cuenta y darte soporte:</strong> ejecución del contrato que aceptas al registrarte.</li>
    <li><strong>Proteger el servicio</strong> frente a fraudes y abusos: interés legítimo.</li>
  </ul>
  <p>El informe describe cómo han cambiado tus datos frente a tu propia media. <strong>No hace diagnósticos, no da alertas y no clasifica pacientes.</strong> No se toman decisiones automatizadas sobre ti. Tus datos no se usan para publicidad, no se venden y no se usan para entrenar modelos de IA.</p>

  <h2>4. Quién ve tus datos</h2>
  <ul>
    <li><strong>Tu médico:</strong> solo el informe que tú le envías, tal como lo ves en la vista previa, y solo hasta 30 días después de la cita o hasta que retires el acceso, lo que ocurra antes. No ve tus datos de Whoop directamente ni otros informes.</li>
    <li><strong>Proveedores</strong>, con contrato de encargo del tratamiento:
      <ul>
        <li><strong>Google</strong> (Google Ireland Limited): Firebase para el acceso, la base de datos y las funciones del servidor. La base de datos y el servidor están en <strong>Madrid (región europe-southwest1)</strong>.</li>
        <li><strong>GitHub</strong> (GitHub, Inc.): alojamiento de la web de la app, que solo registra los datos técnicos de acceso.</li>
      </ul>
    </li>
    <li><strong>Whoop</strong> (WHOOP, Inc.) es la fuente de los datos: la app solo lee lo que autorizas. Lo que Whoop hace con tus datos se rige por tu relación con Whoop y su política de privacidad.</li>
  </ul>
  <p>No se ceden datos a nadie más salvo obligación legal.</p>

  <h2>5. Transferencias fuera del Espacio Económico Europeo</h2>
  <p>Tus informes, invitaciones y la autorización de Whoop se guardan en Madrid. Algunos datos de la cuenta (correo e identificador de acceso) y los registros técnicos pueden tratarse en Estados Unidos por Google y GitHub, con las garantías del RGPD: el Marco de Privacidad de Datos UE-EE. UU. o las cláusulas contractuales tipo de la Comisión Europea.</p>

  <h2>6. Cuánto tiempo</h2>
  <ul>
    <li><strong>Datos diarios de Whoop:</strong> no se guardan; se leen para calcular el informe y se descartan.</li>
    <li><strong>Informes:</strong> mientras tengas la cuenta. El médico deja de verlos 30 días después de la cita o cuando retires el acceso.</li>
    <li><strong>Autorización de Whoop:</strong> hasta que desconectes Whoop desde la app (se revoca también en Whoop) o borres tu cuenta.</li>
    <li>Si borras la cuenta en «Mi cuenta → Borrar mi cuenta», se eliminan al momento tus informes, tu perfil, la autorización de Whoop y tu usuario. Si eres médico, se borran también tus invitaciones y los informes que te enviaron, con tus notas. También puedes pedírmelo por correo y lo hago en un máximo de 30 días.</li>
  </ul>

  <h2>7. Seguridad</h2>
  <p>Los datos viajan cifrados y se guardan cifrados en la nube de Google, con reglas de acceso que impiden que nadie vea un informe que no le pertenece o que no le han enviado. La autorización de Whoop solo la puede usar el servidor. Como administrador, solo consulto los datos cuando hace falta para dar soporte o mantener el servicio.</p>

  <h2>8. Menores</h2>
  <p>La app está dirigida a mayores de 18 años. Los menores no deben registrarse.</p>

  <h2>9. Tus derechos</h2>
  <p>Puedes pedir acceso, rectificación, supresión, oposición, limitación y portabilidad, y retirar tu consentimiento en cualquier momento sin que eso afecte a lo tratado antes, escribiendo a <a href="mailto:juanra.domenech@gmail.com">juanra.domenech@gmail.com</a>. Desde la app puedes retirar el acceso a cada informe, desconectar Whoop y borrar tu cuenta. Si crees que no se han respetado tus derechos, puedes reclamar ante la Agencia Española de Protección de Datos (<a href="https://www.aepd.es" target="_blank" rel="noopener">aepd.es</a>).</p>

  <h2>10. Cambios</h2>
  <p>Si cambio algo importante de esta política, te avisaré por correo o dentro de la app y, si afecta a lo que consentiste, te pediré de nuevo tu consentimiento.</p>
""")

# ---------------------------------------------------------------- otros archivos
FAVICON = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs><radialGradient id="b" cx="34%" cy="28%" r="80%"><stop offset="0" stop-color="#a8a8a8"/><stop offset=".42" stop-color="#4a4a4a"/><stop offset="1" stop-color="#1e1e1e"/></radialGradient></defs><circle cx="32" cy="32" r="31.5" fill="url(#b)"/><circle cx="30" cy="28.5" r="16.5" fill="#fff"/><text x="30" y="37.3" text-anchor="middle" font-family="Arial Narrow, Helvetica, Arial, sans-serif" font-weight="700" font-size="25" fill="#000">8</text><ellipse cx="17.5" cy="14" rx="6.5" ry="3.2" fill="#fff" opacity=".45" transform="rotate(-30 17.5 14)"/></svg>'''

REDIRECTS = """# www -> dominio principal
https://www.juanradomenech.com/*  https://juanradomenech.com/:splat  301!
http://www.juanradomenech.com/*   https://juanradomenech.com/:splat  301!
"""

HEADERS = """/*
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self'; font-src 'self'; script-src 'self'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'

/fonts/*
  Cache-Control: public, max-age=31536000, immutable
"""



# ───────── Glam Date (reservas en peluquerías) ─────────
def bd_privacidad():
    return pagina("Glam Date · Política de privacidad", "/bd-privacidad.html", """
  <p>Esta política explica qué datos trata Glam Date («la app»: la web <a href="https://juanradomenech-tech.github.io/beauty-date/bd-7k2m9x/">de reservas</a> y la app para iPhone), para qué y qué derechos tienes. Glam Date sirve para reservar citas en las peluquerías (y barberías, centros de estética…) que se dan de alta en ella. Las condiciones del servicio están en las <a href="/bd-condiciones.html">condiciones de uso</a>.</p>

  <h2>1. Responsables</h2>
  <p><strong>De la app y de tu cuenta:</strong> Juan Ramón Doménech Casanova, NIF 21663949L, Omet, 3 · 03810 Benilloba (Alicante). Correo: <a href="mailto:juanra.domenech@gmail.com">juanra.domenech@gmail.com</a>.</p>
  <p><strong>De tus citas en cada peluquería:</strong> la peluquería con la que reservas (su nombre, dirección y teléfono salen en la app). Ella decide cómo te atiende y qué apunta en tu ficha. Para esos datos, Glam Date es su encargado del tratamiento: los guarda y los trata solo para dar el servicio de reservas, siguiendo sus instrucciones. Puedes ejercer tus derechos ante la peluquería o escribiéndonos, y se lo haremos llegar.</p>

  <h2>2. Qué datos tratamos</h2>
  <ul>
    <li><strong>Cuenta:</strong> tu número de móvil (con él entras, con un código por SMS), tu nombre y, si lo pones, tu correo.</li>
    <li><strong>Tus citas:</strong> día y hora, servicios y productos elegidos, precio, descuentos y cupones aplicados, la nota que escribas para la peluquera y el estado de cada cita (confirmada, cambiada, cancelada, atendida…).</li>
    <li><strong>Tus peluquerías:</strong> las que eliges o añades a tu lista, y los servicios y productos que guardes en favoritos.</li>
    <li><strong>Avisos:</strong> los mensajes sobre tus citas (confirmaciones, cambios, anulaciones y recordatorios) y, si lo permites en el iPhone, el identificador para enviarte notificaciones.</li>
    <li><strong>Si das de alta una peluquería:</strong> sus datos (nombre, tipo, pueblo, dirección, teléfono, horario, servicios, productos y promociones), que son públicos en la app una vez aprobada; y, como peluquera, las citas que creas o cambias y las notas que apuntas de tus clientas.</li>
    <li><strong>Técnicos:</strong> los registros de acceso que guardan nuestros proveedores para que el servicio funcione y sea seguro.</li>
  </ul>
  <p>La app no usa cookies de publicidad ni de analítica, no rastrea lo que haces en otras apps o webs y no pide tu ubicación. Los servicios y productos se pagan en el centro.</p>
  <p><strong>Pagos.</strong> Si un centro pide señal al reservar, pagas con tarjeta en Stripe: los datos de tu tarjeta los trata Stripe y Glam Date no los ve ni los guarda; solo guardamos el importe, si está pagada o devuelta y la referencia del pago para poder devolverla. Si tienes un centro y contratas la suscripción, el pago lo gestiona Apple con tu cuenta de Apple: nosotros solo recibimos de Apple si la suscripción está activa y hasta cuándo, no tus datos de pago.</p>

  <h2>3. Para qué y con qué base</h2>
  <ul>
    <li><strong>Gestionar tu cuenta y tus reservas</strong> (buscar tu peluquería, reservar, cambiar o cancelar citas, avisarte de cambios y recordártelas): ejecución del contrato que aceptas al registrarte.</li>
    <li><strong>Dar de alta y revisar peluquerías</strong> (comprobar que una peluquería existe antes de aprobarla, para que nadie se haga pasar por otra): ejecución del contrato e interés legítimo en que las clientas reserven en peluquerías reales.</li>
    <li><strong>Enviarte avisos de tus citas</strong> por notificación o, si no tienes la app del iPhone, por SMS: ejecución del contrato. Las notificaciones las puedes desactivar en los ajustes del iPhone.</li>
    <li><strong>Cobrar y devolver la señal</strong> de una reserva por cuenta del centro, y <strong>gestionar la suscripción de los centros</strong>: ejecución del contrato; y conservar los justificantes de los pagos: obligación legal.</li>
    <li><strong>Proteger el servicio</strong> frente a fraudes y abusos: interés legítimo.</li>
  </ul>
  <p>No enviamos publicidad ni usamos tus datos para elaborar perfiles.</p>

  <h2>4. Quién ve tus datos</h2>
  <ul>
    <li><strong>Cada peluquería en la que reservas</strong> ve tu nombre, tu móvil y tus citas con ella para poder atenderte, cambiar o anular una cita y avisarte. Una peluquería no ve tus citas en otras peluquerías ni la lista de peluquerías que usas.</li>
    <li><strong>Proveedores</strong> que nos prestan el servicio y solo tratan los datos siguiendo nuestras instrucciones: Supabase (base de datos y servidor, en Fráncfort, Alemania), Twilio (envío de los códigos y avisos por SMS), Apple (notificaciones del iPhone y pago de la suscripción de los centros) y GitHub (alojamiento de la web).</li>
    <li><strong>Stripe</strong>, si el centro pide señal: el pago con tarjeta se hace en Stripe, que lo trata como responsable de sus servicios de pago y para prevenir el fraude, y el dinero va a la cuenta de Stripe del centro.</li>
    <li>Autoridades, solo si la ley nos obliga.</li>
  </ul>
  <p>No vendemos ni cedemos tus datos a nadie más.</p>

  <h2>5. Transferencias fuera del Espacio Económico Europeo</h2>
  <p>Los datos se guardan en la Unión Europea. Twilio, Apple, GitHub y Stripe son empresas de Estados Unidos (o con empresas allí) y pueden tratar algunos datos allí (por ejemplo, tu número para enviarte un SMS). Lo hacen con las garantías del RGPD: el Marco de Privacidad de Datos UE-EE. UU. o las cláusulas contractuales tipo de la Comisión Europea.</p>

  <h2>6. Cuánto tiempo</h2>
  <p>Mientras tengas cuenta. Puedes borrarla cuando quieras desde la app (Cuenta → «Borrar mi cuenta»): se borran al momento tu perfil, tus citas en todas las peluquerías, tu lista de peluquerías, tus favoritos y tus avisos. Aunque no la borres, los avisos se borran solos a los 90 días. Si una peluquería deja Glam Date, sus datos y los de sus citas se borran.</p>

  <h2>7. Seguridad</h2>
  <p>La conexión va cifrada, cada persona solo puede ver sus propios datos (y cada peluquera, solo los de su peluquería) y el acceso a la cuenta exige un código enviado por SMS a tu móvil.</p>

  <h2>8. Menores</h2>
  <p>Para crear una cuenta hay que tener al menos 14 años. Si eres menor de 14, pide a tu madre, padre o tutor que reserve por ti.</p>

  <h2>9. Tus derechos</h2>
  <p>Puedes acceder a tus datos, rectificarlos, borrarlos, oponerte a su tratamiento o limitarlo y pedir su portabilidad escribiendo a <a href="mailto:juanra.domenech@gmail.com">juanra.domenech@gmail.com</a>. Respondemos en un mes como máximo. Tu nombre y tu correo los puedes cambiar tú en la app, y borrar tu cuenta también. Si crees que no hemos tratado bien tus datos, puedes reclamar ante la Agencia Española de Protección de Datos (<a href="https://www.aepd.es">aepd.es</a>).</p>

  <h2>10. Cambios</h2>
  <p>Si cambiamos esta política de forma importante, te avisaremos en la app.</p>
""")


def bd_condiciones():
    return pagina("Glam Date · Condiciones de uso", "/bd-condiciones.html", """
  <p>Estas condiciones regulan el uso de Glam Date («la app»): la web <a href="https://juanradomenech-tech.github.io/beauty-date/bd-7k2m9x/">de reservas</a> y la app para iPhone. Al crear una cuenta o entrar con ella las aceptas. Cómo se tratan tus datos está en la <a href="/bd-privacidad.html">política de privacidad</a>.</p>

  <h2>1. Quién presta el servicio</h2>
  <p>Juan Ramón Doménech Casanova, NIF 21663949L, con domicilio en Omet, 3 · 03810 Benilloba (Alicante). Correo de contacto y soporte: <a href="mailto:juanra.domenech@gmail.com">juanra.domenech@gmail.com</a>.</p>

  <h2>2. Qué es la app</h2>
  <p>Una app para reservar citas en peluquerías, barberías y centros de estética. Buscas tu peluquería (o entras con su enlace o su QR), eliges uno o varios servicios (y, si quieres, productos que te preparan para ese día), el día y la hora, y la reserva queda confirmada al momento. Cada peluquera gestiona las citas de su peluquería desde su panel y puede cambiarlas o anularlas; si lo hace, te avisamos en la app o por SMS.</p>
  <p>Glam Date solo pone en contacto a la clienta con la peluquería: el servicio de peluquería lo presta cada peluquería, que es responsable de él, de sus precios y de sus promociones.</p>

  <h2>3. Cuenta</h2>
  <ul>
    <li>Entras con tu número de móvil y un código que te llega por SMS. Tienes que tener al menos 14 años.</li>
    <li>Los datos que pongas (nombre, correo) tienen que ser tuyos y correctos. Eres responsable de lo que se haga con tu cuenta.</li>
    <li>Puedes borrar tu cuenta cuando quieras desde la app (Cuenta → «Borrar mi cuenta»).</li>
  </ul>

  <h2>4. Reservas, cambios y cancelaciones</h2>
  <ul>
    <li>La duración y el precio de la cita son los de los servicios que elijas. Algunos precios son «desde» y pueden variar según el pelo; te lo confirmará la peluquera.</li>
    <li>Puedes cambiar o cancelar tu cita desde la app hasta el plazo que indique (normalmente, 24 horas antes). Después, llama a la peluquería.</li>
    <li>Como máximo puedes tener 3 citas pendientes a la vez.</li>
    <li>La peluquería puede cambiar o anular una cita por causas justificadas (por ejemplo, un cierre imprevisto). Si cambia la hora, puedes aceptar el cambio o cancelar la cita.</li>
    <li>Si no te presentas a una cita sin avisar, la peluquería puede tenerlo en cuenta en tus próximas reservas.</li>
  </ul>

  <h2>5. Precios, promociones y pagos</h2>
  <ul>
    <li>Para las clientas, la app es gratuita. Los servicios y los productos se pagan en el centro.</li>
    <li id="senal"><strong>Señal al reservar.</strong> Algunos centros piden pagar con tarjeta una parte del precio al reservar (el porcentaje sale antes de confirmar). El pago se hace en Stripe y el dinero va directamente a la cuenta del centro; Glam Date no se queda nada. La reserva espera el pago unos 30 minutos: si no se paga, se anula sola. Si cancelas en el plazo permitido, o si el centro rechaza, anula o elimina la cita, te devolvemos la señal entera a la misma tarjeta (tarda unos días en verse). Si no te presentas o cancelas fuera de plazo, el centro se queda la señal. El resto del precio se paga en el centro.</li>
    <li>Los descuentos, packs y cupones se aplican según sus condiciones (fechas, servicios a los que se aplican, usos máximos). Si a algo le corresponden dos descuentos, se aplica el mejor. Un cupón no se puede cambiar por dinero.</li>
    <li>Los productos se reservan para recogerlos en tu cita y dependen de que haya existencias.</li>
  </ul>

  <h2>6. Uso correcto</h2>
  <p>No puedes usar la app para hacer reservas falsas, molestar a otras personas o intentar acceder a datos que no son tuyos. Si lo haces, podemos suspender tu cuenta.</p>

  <h2>7. Disponibilidad y responsabilidad</h2>
  <p>Intentamos que la app funcione siempre, pero puede haber interrupciones por mantenimiento o fallos técnicos. El servicio de peluquería lo presta cada peluquería, que es responsable de él. No respondemos de daños indirectos derivados del uso de la app, salvo en los casos en que la ley no permita limitar esa responsabilidad.</p>

  <h2 id="peluquerias">8. Condiciones para centros (peluquerías, barberías y centros de belleza)</h2>
  <p>Si das de alta una peluquería (o una barbería, un centro de estética…) en Glam Date, además de lo anterior:</p>
  <ul>
    <li><strong>Alta y aprobación.</strong> Tienes que ser la titular de la peluquería o estar autorizada por ella, y los datos que pongas tienen que ser ciertos. La peluquería no sale en el buscador ni admite reservas hasta que Glam Date la aprueba. Podemos pedirte que lo acredites y no aprobar, o poner en pausa, una peluquería con datos falsos, que suplante a otra o que incumpla estas condiciones; te avisaremos en la app y podrás escribirnos.</li>
    <li><strong>Tu servicio.</strong> Eres responsable de los servicios, precios, horarios, productos y promociones que publicas, de cumplirlos con tus clientas y de la normativa que te aplica como negocio (precios con IVA, información al consumidor, hojas de reclamaciones…).</li>
    <li><strong>Datos de tus clientas.</strong> Eres responsable del tratamiento de los datos de tus clientas y de sus citas contigo. Glam Date es tu encargado del tratamiento (artículo 28 del RGPD) y se compromete a: tratarlos solo para darte el servicio de reservas y avisos, y siguiendo tus instrucciones; mantenerlos en secreto y que solo accedan quienes lo necesiten; protegerlos con las medidas de seguridad descritas en la política de privacidad; usar solo los proveedores que allí se indican (Supabase, Twilio, Apple, GitHub y, si pides señal, Stripe), con las mismas obligaciones; ayudarte a atender los derechos de tus clientas y avisarte sin demora de cualquier fallo de seguridad que les afecte; y, si dejas Glam Date, borrar sus datos o devolvértelos si lo pides antes. En las notas privadas de tus clientas no apuntes datos de salud ni otros datos sensibles salvo que sea imprescindible (por ejemplo, una alergia a un tinte).</li>
    <li><strong>Señal con Stripe (opcional).</strong> Puedes pedir una señal al reservar conectando tu propia cuenta de Stripe y eligiendo el porcentaje. Los cobros van a tu cuenta de Stripe, eres tú quien cobra y pagas las comisiones de Stripe según tu contrato con Stripe; Glam Date no cobra comisión. Te comprometes a respetar las reglas de devolución del punto 5 (Glam Date hace las devoluciones automáticamente desde tu cuenta cuando corresponde) y a no pedir señales por servicios que no vayas a prestar.</li>
    <li><strong>Avisos por SMS.</strong> Los avisos y recordatorios a tus clientas sin la app del iPhone se envían por SMS en nombre de tu peluquería.</li>
    <li id="suscripcion"><strong>Precio: suscripción «Glam Date para centros».</strong> Cada centro tiene 3 meses gratis desde su alta. Después, para seguir recibiendo reservas nuevas de clientas, hace falta la suscripción mensual de 14,99 € (IVA incluido), que se contrata dentro de la app del iPhone con tu cuenta de Apple (Panel → Ajustes → «Tu suscripción»). El pago lo cobra Apple al confirmar la compra y se renueva solo cada mes salvo que la canceles al menos 24 horas antes de que acabe el periodo, desde los ajustes de tu cuenta de Apple; los cobros, renovaciones y reembolsos siguen las condiciones de Apple (<a href="https://www.apple.com/legal/internet-services/itunes/dev/stdeula/" target="_blank" rel="noopener">licencia de uso estándar de Apple</a>). Sin suscripción activa, tus citas y tus datos se mantienen y puedes seguir gestionándolas, pero el centro no admite reservas nuevas de clientas hasta que la contrates. Si cambiamos el precio, te avisaremos con al menos 30 días de antelación y Apple te pedirá que lo aceptes cuando corresponda.</li>
    <li><strong>Baja.</strong> Puedes pedir la baja de tu peluquería cuando quieras escribiendo a <a href="mailto:juanra.domenech@gmail.com">juanra.domenech@gmail.com</a>.</li>
  </ul>

  <h2>9. Cambios en estas condiciones</h2>
  <p>Si las cambiamos de forma importante, te avisaremos en la app antes de que se apliquen.</p>

  <h2>10. Ley aplicable</h2>
  <p>Se aplica la ley española. Si eres consumidor, puedes reclamar ante los juzgados de tu domicilio.</p>
""")

def cabeceras():
    if not GA:
        return HEADERS
    g = "https://www.googletagmanager.com"
    a = ("https://*.google-analytics.com https://*.analytics.google.com https://*.googletagmanager.com "
         "https://*.g.doubleclick.net https://www.google.com")
    return HEADERS.replace("img-src 'self' data:", f"img-src 'self' data: {a}").replace(
        "script-src 'self'", f"script-src 'self' {g}").replace(
        "form-action 'self'", f"connect-src 'self' {a}; form-action 'self'")


def comprobar():
    """Avisos: marcadores pendientes, textos por revisar y rastros que no deben salir."""
    avisos = []
    texto = json.dumps(C, ensure_ascii=False)
    for m in sorted(set(re.findall(r"\[[A-ZÁÉÍÓÚÑ0-9 _]+\]", texto))):
        avisos.append(f"Marcador sin rellenar: {m}")

    def revisar(nodo, ruta):
        if isinstance(nodo, dict):
            if nodo.get("revisar"):
                avisos.append(f"Texto redactado por Claude, por revisar: {ruta}")
            for k, v in nodo.items():
                revisar(v, f"{ruta}.{k}" if ruta else k)
    revisar(C, "")
    if not lleno(C["contacto"].get("correo")):
        avisos.append("Sin correo de contacto: solo se muestra LinkedIn en «Hablemos».")
    if not [x for x in C["ciclista"]["cifras"] if lleno(x.get("numero"))]:
        avisos.append("Ciclista: sin cifras (no se muestran).")
    for m in C["ciclista"].get("marcas", []):
        if lleno(m.get("logo")) and not (BASE / m["logo"]).exists():
            avisos.append(f"Logo pendiente: {m['logo']} (se muestra el nombre «{m['nombre']}» en texto)")
    if not GA:
        avisos.append("Analítica: sin ID de Google Analytics (analitica.ga4_id). No hay cookies ni aviso.")
    if not C["ciclista"].get("retos"):
        avisos.append("Ciclista: sin retos (se muestra «Próximamente»).")

    prohibidas = ["cristiano", "ronaldo", "cr7", "7egend", "typekit"]
    if not C["consultor"].get("ilumya", {}).get("mostrar"):
        prohibidas.append("ilumya")
    for f in SALIDA.rglob("*"):
        if f.is_file() and f.suffix in {".html", ".css", ".js", ".txt", ".xml", ".svg", ""} and not f.name.startswith("OFL"):
            t = f.read_text(encoding="utf-8").lower()
            for p in prohibidas:
                if p in t:
                    avisos.append(f"ERROR: «{p}» aparece en {f.relative_to(SALIDA)}")
    return avisos


def version_local():
    """Carpeta local/: cada página con el CSS, el JS y las fuentes dentro, para abrirla con doble clic."""
    import base64
    LOCAL = BASE / "local"
    if LOCAL.exists():
        shutil.rmtree(LOCAL)
    LOCAL.mkdir()
    css = (SALIDA / "css/estilos.css").read_text(encoding="utf-8")
    css = re.sub(r'url\("\.\./(fonts/[^"]+)"\)', lambda m: 'url("data:font/woff2;base64,'
                 + base64.b64encode((SALIDA / m.group(1)).read_bytes()).decode() + '")', css)
    js = (SALIDA / "js/web.js").read_text(encoding="utf-8")
    fav = "data:image/svg+xml;base64," + base64.b64encode((SALIDA / "favicon.svg").read_bytes()).decode()
    for f in SALIDA.glob("*.html"):
        if f.name == "404.html":
            continue
        h = f.read_text(encoding="utf-8")
        h = re.sub(r'<link rel="preload"[^>]*>\n', "", h)
        h = h.replace('<link rel="stylesheet" href="css/estilos.css">', "<style>\n" + css + "\n</style>")
        h = h.replace('<script src="js/web.js" defer></script>', "<script>\n" + js + "\n</script>")
        if GA:
            cj = (SALIDA / "js/consentimiento.js").read_text(encoding="utf-8")
            h = h.replace('<script src="js/consentimiento.js" defer></script>', "<script>\n" + cj + "\n</script>")
        h = h.replace('href="favicon.svg"', f'href="{fav}"')
        for m in re.findall(r'src="(media/[^"]+)"', h):
            tipo = {"svg": "image/svg+xml", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}.get(m.rsplit(".", 1)[-1].lower(), "application/octet-stream")
            h = h.replace(f'src="{m}"', f'src="data:{tipo};base64,' + base64.b64encode((SALIDA / m).read_bytes()).decode() + '"')
        (LOCAL / f.name).write_text(h, encoding="utf-8")


def urls_limpias():
    """Enlaces internos sin .html (/consultor, /ciclista, /), las mismas URL que el canonical y el sitemap.
    GitHub Pages sirve /consultor desde consultor.html."""
    patron = re.compile(r'(href="|"url": ")/?([a-z0-9-]+)\.html(#[^"]*)?"')
    def cambio(m):
        ruta = "/" if m.group(2) == "index" else "/" + m.group(2)
        return f'{m.group(1)}{ruta}{m.group(3) or ""}"'
    for f in list(SALIDA.glob("*.html")) + list((SALIDA / "js").glob("*.js")):
        t = f.read_text(encoding="utf-8")
        n = patron.sub(cambio, t)
        if n != t:
            f.write_text(n, encoding="utf-8")


# ---------------------------------------------------------------- agentes de IA y SEO técnico
PREGUNTAS_ASISTENTE = {
    "servicios": "¿A qué te dedicas?", "formacion-equipos": "¿Das formación para equipos?", "ilumya": "¿Qué es iLumya?",
    "precios": "¿Cuánto cuesta?", "trayectoria": "¿Cuál es tu trayectoria?", "estudios": "¿Qué has estudiado?",
    "ciclismo": "¿Cómo es tu lado ciclista?",
}


def md_texto(t):
    return re.sub(r"\s+", " ", str(t or "")).strip()


def md_cifras(lista):
    def cifra(c):
        suf = md_texto(c.get("sufijo", ""))
        return md_texto(c["numero"]) + ((" " if suf[:1].isalpha() else "") + suf if suf else "")
    return "".join(f"- **{cifra(c)}** {md_texto(c['texto'])}\n" for c in lista if lleno(c.get("numero")))


def primera_frase(t, maximo=220):
    t = md_texto(t)
    m = re.match(r"(.+?[.!?])(\s|$)", t)
    f = m.group(1) if m else t
    return f if len(f) <= maximo else f[:maximo].rsplit(" ", 1)[0] + "…"


def md_contacto():
    co, l = C["contacto"], []
    if lleno(co.get("agenda_url")):
        l.append(f"- [{md_texto(co.get('agenda_texto') or 'Reservar una reunión')}]({co['agenda_url']})")
    for k, n in (("linkedin", "LinkedIn"), ("strava", "Strava"), ("instagram", "Instagram")):
        if lleno(co.get(k)):
            l.append(f"- [{n}]({co[k]})")
    return "\n".join(l) + "\n"


def consultor_md():
    co, dom = C["consultor"], C["sitio"]["dominio"].rstrip("/")
    p = [f"# {md_texto(co['titulo'])} · Juanra Doménech\n", f"> {md_texto(co['entradilla'])}\n",
         f"Versión en Markdown de {dom}/consultor\n"]
    if lleno(co.get("lema")):
        p.append(f"**{md_texto(co['lema'])}**\n")
    if co.get("cifras"):
        p.append(md_cifras(co["cifras"]))
    il = co.get("ilumya", {})
    if il.get("mostrar"):
        p.append(f"## {md_texto(il.get('titulo', 'iLumya'))}\n\n{md_texto(il.get('frase'))} {md_texto(il.get('texto'))} Web: {il['url']}\n")
    m = co.get("metodo")
    if m:
        p.append(f"## {md_texto(m['titulo'])}\n\n{md_texto(m['intro'])}\n\n" + "".join(
            f"{i}. **{md_texto(x['titulo'])}.** {md_texto(x['texto'])} Te llevas: {md_texto(x['entregable'])}\n" for i, x in enumerate(m["pasos"], 1)))
    pi = co.get("piramide")
    if pi:
        p.append(f"## {md_texto(pi['titulo'])}\n\n{md_texto(pi['intro'])}\n\n"
                 + "".join(f"- **{md_texto(c['texto'])}:** {md_texto(c['detalle'])}\n" for c in pi["capas"])
                 + "".join(f"- **{md_texto(v['titulo'])}.** {md_texto(v['texto'])}\n" for v in pi.get("ventajas", [])))
    cr = co.get("comparativa_rol")
    if cr:
        p.append(f"## {md_texto(cr['titulo'])}\n\n{md_texto(cr['intro'])}\n\n" + "".join(
            f"### {md_texto(c['nombre'])}\n\n" + "".join(f"- {md_texto(x)}\n" for x in c["puntos"]) + "\n" for c in cr["columnas"]))
    pr = co.get("productos")
    if pr:
        p.append(f"## {md_texto(pr['titulo'])}\n\n{md_texto(pr['intro'])}\n\n" + "".join(
            f"- **{md_texto(x['nombre'])}** ({md_texto(x['anos'])}{', ' + md_texto(x['tipo']) if lleno(x.get('tipo')) else ''}): {md_texto(x['texto'])}\n" for x in pr["items"]))
    if co.get("familias") and co.get("mostrar_servicios", True):
        p.append(f"## {md_texto(co.get('servicios_titulo', 'Servicios'))}\n\n{md_texto(co.get('servicios_intro'))}\n\n" + "".join(
            f"### {md_texto(f['nombre'])}: {md_texto(f['pregunta'])}\n\n" + "".join(f"- **{md_texto(s['titulo'])}.** {md_texto(s['frase'])}\n" for s in f["servicios"]) + "\n"
            for f in co["familias"]))
    tray = [t for t in co.get("trayectoria", []) if lleno(t.get("nombre"))]
    if tray:
        p.append("## Trayectoria\n\n" + "".join(f"- **{md_texto(t['anos'])} · {md_texto(t['nombre'])}.** {md_texto(t['texto'])}\n" for t in tray))
    fm = co.get("formacion")
    if isinstance(fm, list) and fm:
        p.append(f"## {md_texto(co.get('formacion_titulo', 'Formación'))}\n\n" + "".join(
            f"### {md_texto(g['grupo'])}\n\n" + "".join(f"- {md_texto(i['anos'])} · {md_texto(i['titulo'])}, {md_texto(i['centro'])}\n" for i in g["items"]) + "\n" for g in fm))
    temas = [t for t in (C.get("asistente") or {}).get("temas", []) if t.get("id") in PREGUNTAS_ASISTENTE and lleno(t.get("texto"))]
    if temas:
        p.append("## Preguntas frecuentes\n\n" + "".join(f"### {PREGUNTAS_ASISTENTE[t['id']]}\n\n{md_texto(t['texto'])}\n\n" for t in temas))
    p.append("## Contacto\n\n" + md_contacto())
    return "\n".join(p)


def ciclista_md():
    ci, dom = C["ciclista"], C["sitio"]["dominio"].rstrip("/")
    p = [f"# Ciclista · Juanra Doménech\n", f"> {md_texto(ci['titulo'])}. {md_texto(ci['entradilla'])}\n",
         f"Versión en Markdown de {dom}/ciclista\n"]
    if ci.get("parrafos"):
        p.append("".join(f"{md_texto(x)}\n\n" for x in ci["parrafos"]))
    if lleno(ci.get("cita")):
        p.append(f"> {md_texto(ci['cita'])}\n")
    if ci.get("cifras"):
        p.append("## Temporada\n\n" + md_cifras(ci["cifras"]) + (f"\n{md_texto(ci['cifras_nota'])}\n" if lleno(ci.get("cifras_nota")) else ""))
    for t in ci.get("historial", []):
        if t.get("anio"):
            p.append(f"## Temporada {t['anio']}\n\n" + md_cifras(t.get("cifras", [])) + (f"\n{md_texto(t['cifras_nota'])}\n" if lleno(t.get("cifras_nota")) else "")
                     + "".join(f"- {md_texto(r.get('ano', ''))} · {md_texto(r['nombre'])}\n" for r in t.get("retos", []) if lleno(r.get("nombre"))))
    hitos = [h for h in ci.get("hitos", []) if lleno(h.get("titulo"))]
    if hitos:
        p.append(f"## {md_texto(ci.get('hitos_titulo', 'Competición'))}\n\n" + "".join(
            f"- **{md_texto(h['titulo'])}** ({md_texto(h.get('etiqueta'))}{', ' + md_texto(h['lugar']) if lleno(h.get('lugar')) else ''}). {md_texto(h.get('texto'))}\n" for h in hitos))
    retos = [r for r in ci.get("retos", []) if lleno(r.get("nombre"))]
    if retos:
        p.append(f"## {md_texto(ci.get('retos_titulo', 'Retos y marchas'))}\n\n" + "".join(
            f"- **{md_texto(r['nombre'])}**{' (' + md_texto(r.get('ano')) + ')' if lleno(r.get('ano')) else ''}{': ' + md_texto(r['dato']) if lleno(r.get('dato')) else ''}. {md_texto(r.get('texto'))}\n" for r in retos))
    ult = [u for u in ci.get("ultimas", []) if lleno(u.get("nombre"))]
    if ult:
        p.append(f"## {md_texto(ci.get('ultimas_titulo', 'Últimas salidas'))}\n\n" + "".join(
            f"- {md_texto(u['fecha'])} · [{md_texto(u['nombre'])}]({u['url']}): {md_texto(u['km'])} km, {md_texto(u['desnivel'])} m de desnivel, {md_texto(u['tiempo'])}, {md_texto(u['velocidad'])} km/h de media\n" for u in ult)
            + (f"\n{md_texto(ci['datos_strava'])}\n" if lleno(ci.get("datos_strava")) else ""))
    marcas = [m["nombre"] for m in ci.get("marcas", []) if lleno(m.get("nombre"))]
    if marcas:
        p.append(f"## {md_texto(ci.get('marcas_titulo', 'Marcas'))}\n\n" + ", ".join(md_texto(m) for m in marcas) + ".\n")
    p.append("## Contacto\n\n" + md_contacto())
    return "\n".join(p)


def llms_txt():
    s, co, dom = C["sitio"], C["consultor"], C["sitio"]["dominio"].rstrip("/")
    il = co.get("ilumya", {})
    apps = [a for a in C.get("apps", {}).values() if a.get("publicar") and a.get("indexar")]
    ci = C["ciclista"]
    t = [f"# {s['nombre']}\n",
         f"> {md_texto(s['descripcion'])}" + (f" Fundador de iLumya Technologies ({il['url']})." if il.get("mostrar") else "") + "\n",
         f"{md_texto(co['entradilla'])}\n",
         "## Páginas\n",
         f"- [{md_texto(co['titulo'])}]({dom}/consultor) ([Markdown]({dom}/consultor.md)): método de trabajo, producto concebido, servicios, trayectoria, formación y preguntas frecuentes",
         f"- [Ciclista]({dom}/ciclista) ([Markdown]({dom}/ciclista.md)): {md_texto(ci['titulo'])}. Temporada, competición, retos y últimas salidas\n"]
    if apps:
        t.append("## Apps\n")
        t += [f"- [{md_texto(a['nombre'])}]({dom}/{a['ruta'].replace('.html', '')}): {md_texto(a.get('lema')).rstrip('.')}. {primera_frase(a.get('descripcion') or a.get('entradilla'))}" for a in apps]
        t.append("")
    t.append("## Contacto\n\n" + md_contacto())
    return "\n".join(t)


def dims_imagen(ruta):
    """Ancho y alto de una imagen (WebP, PNG o JPEG) sin librerías externas."""
    import struct
    b = ruta.read_bytes()
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        k = b[12:16]
        if k == b"VP8X":
            return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
        if k == b"VP8 ":
            w, h = struct.unpack("<HH", b[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if k == b"VP8L":
            v = int.from_bytes(b[21:25], "little")
            return (v & 0x3FFF) + 1, ((v >> 14) & 0x3FFF) + 1
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i < len(b) - 9:
            if b[i] != 0xFF:
                i += 1
                continue
            m = b[i + 1]
            if m in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    return None


def medidas_imagenes():
    """width y height en las imágenes que no los llevan: evita saltos al cargar (CLS)."""
    def poner(m):
        tag = m.group(0)
        if " width=" in tag:
            return tag
        src = re.search(r'src="/?([^"?#]+)"', tag)
        f = SALIDA / src.group(1) if src else None
        d = dims_imagen(f) if f and f.exists() and f.is_file() else None
        return tag[:-1] + f' width="{d[0]}" height="{d[1]}">' if d else tag
    for f in SALIDA.glob("*.html"):
        h = f.read_text(encoding="utf-8")
        n = re.sub(r"<img\b[^>]*>", poner, h)
        if n != h:
            f.write_text(n, encoding="utf-8")


def sitemap_y_robots():
    """lastmod real: si la página no ha cambiado respecto a la publicada (carpeta en la variable WEB_PUBLICADA),
    se mantiene su fecha anterior; si ha cambiado, la de hoy."""
    import os
    dom = C["sitio"]["dominio"].rstrip("/")
    (SALIDA / "robots.txt").write_text(
        f"User-agent: *\nContent-Signal: search=yes, ai-input=yes, ai-train=no\nAllow: /\n\nSitemap: {dom}/sitemap.xml\n", encoding="utf-8")
    pub = Path(os.environ["WEB_PUBLICADA"]) if os.environ.get("WEB_PUBLICADA") else None
    antes = {}
    if pub and (pub / "sitemap.xml").exists():
        antes = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", (pub / "sitemap.xml").read_text(encoding="utf-8")))
    limpia = lambda t: re.sub(r"\?v=[0-9a-f]{8}", "", t)
    urls = ["/", "/consultor", "/ciclista"] + [f"/ciclista-{t['anio']}" for t in C["ciclista"].get("historial", []) if t.get("anio")] + ["/" + a["ruta"].replace(".html", "") for a in C.get("apps", {}).values() if a.get("publicar") and a.get("indexar")]
    filas = []
    for u in urls:
        archivo = "index.html" if u == "/" else u.strip("/") + ".html"
        fecha = HOY.isoformat()
        if pub and (pub / archivo).exists() and dom + u in antes:
            if limpia((pub / archivo).read_text(encoding="utf-8")) == limpia((SALIDA / archivo).read_text(encoding="utf-8")):
                fecha = antes[dom + u]
        filas.append(f"  <url><loc>{dom}{u}</loc><lastmod>{fecha}</lastmod></url>\n")
    (SALIDA / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(filas) + "</urlset>\n", encoding="utf-8")


def main():
    if SALIDA.exists():
        shutil.rmtree(SALIDA)
    shutil.copytree(BASE / "recursos", SALIDA)
    if (BASE / "media").exists():
        shutil.copytree(BASE / "media", SALIDA / "media", dirs_exist_ok=True, ignore=shutil.ignore_patterns("LEEME.txt"))
    paginas = {
        "index.html": index(),
        "consultor.html": consultor(),
        "ciclista.html": ciclista(),
        "aviso-legal.html": aviso_legal(),
        "privacidad.html": privacidad(),
        "cookies.html": cookies(),
        "condiciones-pfp.html": condiciones_pfp(),
        "pfp-condiciones.html": pfp_condiciones(),
        "pfp-privacidad.html": pfp_privacidad(),
        "pmp-condiciones.html": pmp_condiciones(),
        "pmp-privacidad.html": pmp_privacidad(),
        "ph-condiciones.html": ph_condiciones(),
        "ph-privacidad.html": ph_privacidad(),
        "bd-condiciones.html": bd_condiciones(),
        "bd-privacidad.html": bd_privacidad(),
        "404.html": error404(),
    }
    for clave, a in C.get("apps", {}).items():
        if a.get("publicar"):
            paginas[a["ruta"]] = app_pagina(clave)
    for t in C["ciclista"].get("historial", []):
        if t.get("anio"):
            paginas[f"ciclista-{t['anio']}.html"] = temporada_pagina(t)
    for nombre, contenido in paginas.items():
        if nombre != "404.html":  # rutas relativas: funcionan en Netlify y en cualquier carpeta
            contenido = (contenido.replace('href="/"', 'href="index.html"')
                         .replace('href="/', 'href="').replace('src="/', 'src="'))
        (SALIDA / nombre).write_text(contenido, encoding="utf-8")
    dom = C["sitio"]["dominio"].rstrip("/")
    (SALIDA / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    (SALIDA / ".nojekyll").write_text("", encoding="utf-8")  # sin esto GitHub Pages convertiría los .md en HTML
    (SALIDA / "llms.txt").write_text(llms_txt(), encoding="utf-8")
    (SALIDA / "consultor.md").write_text(consultor_md(), encoding="utf-8")
    (SALIDA / "ciclista.md").write_text(ciclista_md(), encoding="utf-8")
    (SALIDA / "_redirects").write_text(REDIRECTS, encoding="utf-8")
    (SALIDA / "_headers").write_text(cabeceras(), encoding="utf-8")

    version_local()
    # Versión en las rutas de CSS y JS para que el navegador no use una copia antigua tras publicar
    import hashlib
    ver = {r: hashlib.md5((SALIDA / r).read_bytes()).hexdigest()[:8] for r in ("css/estilos.css", "js/web.js", "js/consentimiento.js", "js/promo-pfp.js") if (SALIDA / r).exists()}
    for f in SALIDA.glob("*.html"):
        h = f.read_text(encoding="utf-8")
        for r, v in ver.items():
            h = h.replace(f'"{r}"', f'"{r}?v={v}"').replace(f'"/{r}"', f'"/{r}?v={v}"')
        f.write_text(h, encoding="utf-8")
    urls_limpias()
    medidas_imagenes()
    sitemap_y_robots()
    avisos = comprobar()
    print(f"Web generada en {SALIDA}")
    for a in avisos:
        print(" ·", a)
    if any(a.startswith("ERROR") for a in avisos):
        sys.exit(1)


if __name__ == "__main__":
    main()
