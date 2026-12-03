"""Revisa que todos los enlaces, anclas e imágenes del sitio apunten a algo que existe.

    python manage.py validar_enlaces                  # revisa las 5 páginas
    python manage.py validar_enlaces --externos       # además comprueba que los sitios externos respondan
    python manage.py validar_enlaces --paginas inicio productos

Termina con código 1 si encuentra errores (sirve para automatizarlo).
"""
import logging
import os
import posixpath
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import unquote, urldefrag, urljoin, urlparse

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.management.base import BaseCommand
from django.test import Client
from django.urls import Resolver404, resolve, reverse

PAGINAS = ["inicio", "nosotros", "productos", "servicios", "contactenos"]
RE_URL_CSS = re.compile(r"url\(\s*['\"]?([^'\")]+?)['\"]?\s*\)")
RE_CORREO = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
RE_TEL = re.compile(r"^\+?[0-9 ()\-]{6,20}$")


class Recolector(HTMLParser):
    """Junta de una página: referencias (enlaces, imágenes, scripts...) y los ids que sirven de ancla."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.refs = []   # (etiqueta, url, texto_o_contexto)
        self.ids = set()
        self._en_style = False
        self._a_actual = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for clave in ("id", "name", "data-id"):  # data-id: productos abre su ventana por /productos/#Id
            if a.get(clave):
                self.ids.add(a[clave])
        if tag == "style":
            self._en_style = True
        if a.get("style"):
            for u in RE_URL_CSS.findall(a["style"]):
                self.refs.append(("estilo", u, ""))
        if tag in ("a", "area", "link") and a.get("href") is not None:
            if a.get("data-bs-toggle") is not None or "data-submenu" in a:   # solo abren un menú: no son enlaces
                return
            self.refs.append((tag, a["href"], ""))
            if tag == "a":
                self._a_actual = len(self.refs) - 1
        elif tag in ("img", "script", "source", "video", "audio", "iframe") and a.get("src"):
            self.refs.append((tag, a["src"], ""))
        elif tag == "image":
            h = a.get("href") or a.get("xlink:href")
            if h:
                self.refs.append(("svg-image", h, ""))

    def handle_endtag(self, tag):
        if tag == "style":
            self._en_style = False
        if tag == "a":
            self._a_actual = None

    def handle_data(self, data):
        if self._en_style:
            for u in RE_URL_CSS.findall(data):
                self.refs.append(("css", u, ""))
        elif self._a_actual is not None and data.strip():
            et, u, t = self.refs[self._a_actual]
            self.refs[self._a_actual] = (et, u, (t + " " + data.strip()).strip())


def raices_estaticas():
    raices = []
    for f in finders.get_finders():
        if hasattr(f, "storages"):
            raices += [s.location for s in f.storages.values()]
        if hasattr(f, "locations"):
            raices += [str(loc) for _, loc in f.locations]
    return raices


def existe_exacto(raices, relativa):
    """Existe el archivo respetando mayúsculas/minúsculas (como en un servidor Linux)."""
    partes = [p for p in relativa.split("/") if p]
    for raiz in raices:
        actual, ok = raiz, True
        for p in partes:
            if not os.path.isdir(actual) or p not in os.listdir(actual):
                ok = False
                break
            actual = os.path.join(actual, p)
        if ok and os.path.isfile(actual):
            return True
    return False


def revisar_json(nombre):
    """Recorre un JSON de contenido y devuelve (ruta, valor, problema) de cada enlace inválido."""
    from inicio.contenido import cargar_json, resolver_enlace

    def recorrer(x, ruta):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "enlace":
                    _, problema = resolver_enlace(v)
                    if problema:
                        yield f"{ruta}.{k}".lstrip("."), v, problema
                else:
                    yield from recorrer(v, f"{ruta}.{k}")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                yield from recorrer(v, f"{ruta}[{i}]")

    return list(recorrer(cargar_json(nombre), ""))


class Command(BaseCommand):
    help = "Valida que enlaces, anclas e imágenes del sitio apunten a algo que existe."

    def add_arguments(self, parser):
        parser.add_argument("--paginas", nargs="+", default=PAGINAS, help="Nombres de URL a revisar")
        parser.add_argument("--externos", action="store_true", help="Comprueba que los sitios externos respondan")

    def handle(self, *args, **o):
        hosts = [h for h in settings.ALLOWED_HOSTS if h and not h.startswith("*") and ":" not in h]
        self.cliente = Client(HTTP_HOST=hosts[0] if hosts else "localhost")
        self.raices = raices_estaticas()
        self.estatico = "/" + settings.STATIC_URL.strip("/") + "/"
        self.cache = {}       # ruta -> (html, ids)
        self.externos = {}    # url -> resultado
        errores, avisos = [], []
        logging.getLogger("estancol.contenido").setLevel(logging.CRITICAL)  # el informe ya los muestra

        for archivo in ("sitio", "inicio", "nosotros", "productos", "contacto"):
            for donde, valor, msg in revisar_json(archivo):
                errores.append((f"{archivo}.json", "json", valor, f"{donde}: {msg}", ""))

        for nombre in o["paginas"]:
            try:
                ruta = reverse(nombre)
            except Exception:
                errores.append((nombre, "página", nombre, "no existe esa página en urls.py", ""))
                continue
            html, ids = self.pagina(ruta)
            if html is None:
                errores.append((ruta, "página", ruta, f"no carga (código {ids})", ""))
                continue
            rec = Recolector()
            rec.feed(html)
            vistos, n_ok = set(), 0
            problemas_pagina = 0
            for tag, url, texto in rec.refs:
                if (tag, url, texto) in vistos:
                    continue
                vistos.add((tag, url, texto))
                nivel, msg = self.comprobar(ruta, tag, url, ids, o["externos"])
                if nivel == "error":
                    errores.append((ruta, tag, url, msg, texto)); problemas_pagina += 1
                elif nivel == "aviso":
                    avisos.append((ruta, tag, url, msg, texto)); problemas_pagina += 1
                else:
                    n_ok += 1
            self.stdout.write(f"{ruta:<16} {len(vistos):>4} referencias, {n_ok:>4} correctas, {problemas_pagina} con problemas")

        def mostrar(titulo, lista, estilo):
            if not lista:
                return
            self.stdout.write(estilo(f"\n{titulo} ({len(lista)})"))
            for item in lista:
                ruta, tag, url, msg, texto = item
                texto = f" «{texto}»" if texto else ""
                self.stdout.write(f"  {ruta}  <{tag}>{texto}  {url}\n      -> {msg}")

        mostrar("ERRORES: enlaces o archivos que NO existen", errores, self.style.ERROR)
        mostrar("AVISOS", avisos, self.style.WARNING)
        if errores:
            self.stdout.write(self.style.ERROR(f"\n{len(errores)} error(es), {len(avisos)} aviso(s)."))
            sys.exit(1)
        self.stdout.write(self.style.SUCCESS(f"\nTodo correcto. {len(avisos)} aviso(s)."))

    # ------------------------------------------------------------------
    def pagina(self, ruta):
        """(html, ids) de una ruta interna, o (None, código) si no carga."""
        if ruta not in self.cache:
            r = self.cliente.get(ruta, follow=True)
            if r.status_code != 200:
                self.cache[ruta] = (None, r.status_code)
            else:
                rec = Recolector()
                rec.feed(r.content.decode("utf-8", "replace"))
                self.cache[ruta] = (r.content.decode("utf-8", "replace"), rec.ids)
        return self.cache[ruta]

    def comprobar(self, origen, tag, url, ids_origen, externos):
        """Devuelve (nivel, mensaje): nivel es 'ok', 'aviso' o 'error'."""
        url = url.strip()
        if url in ("", "#"):
            return "aviso", "enlace vacío (apunta a «#»): no lleva a ninguna parte"
        if url.startswith(("javascript:", "data:", "blob:")):
            return "ok", ""
        if url.startswith("mailto:"):
            c = url[7:].split("?")[0]
            return ("ok", "") if RE_CORREO.match(c) else ("error", f"correo inválido «{c}» (¿tildes o espacios?)")
        if url.startswith("tel:"):
            return ("ok", "") if RE_TEL.match(url[4:]) else ("error", "teléfono inválido")
        if url.startswith(("http://", "https://", "//")):
            return self.externo(url, externos)

        absoluta, fragmento = urldefrag(urljoin(origen, url))
        ruta = posixpath.normpath("/" + unquote(urlparse(absoluta).path).lstrip("/"))
        if absoluta.endswith("/") and not ruta.endswith("/"):
            ruta += "/"

        if url.startswith("#"):   # ancla de la misma página
            return ("ok", "") if unquote(url[1:]) in ids_origen else ("error", f"no existe el id «{url[1:]}» en esta página")

        if ruta.startswith(self.estatico):
            rel = ruta[len(self.estatico):]
            return ("ok", "") if existe_exacto(self.raices, rel) else (
                "error", f"no existe el archivo «{rel}» (revise mayúsculas/minúsculas)")

        # Página interna
        destino = ruta
        try:
            resolve(destino)
        except Resolver404:
            if not destino.endswith("/"):
                destino += "/"
            try:
                resolve(destino)
            except Resolver404:
                return "error", f"no existe la página «{ruta}»"
        html, ids = self.pagina(destino)
        if html is None:
            return "error", f"la página «{destino}» responde con error {ids}"
        if fragmento and unquote(fragmento) not in ids:
            return "error", f"la página «{destino}» no tiene «{fragmento}» (producto o sección inexistente)"
        return "ok", ""

    def externo(self, url, comprobar):
        if url.startswith("//"):
            url = "https:" + url
        if not re.match(r"^https?://[^\s/]+\.[^\s/]+", url):
            return "error", "dirección web mal escrita"
        if not comprobar:
            return "ok", ""
        if url not in self.externos:
            self.externos[url] = self._pedir(url)
        return self.externos[url]

    @staticmethod
    def _pedir(url):
        cab = {"User-Agent": "Mozilla/5.0 (validador de enlaces de Estancol)"}
        for metodo in ("HEAD", "GET"):
            try:
                req = urllib.request.Request(url, headers=cab, method=metodo)
                with urllib.request.urlopen(req, timeout=8) as r:
                    return ("ok", "") if r.status < 400 else ("error", f"responde {r.status}")
            except urllib.error.HTTPError as e:
                if e.code in (403, 405, 429, 999):
                    if metodo == "HEAD":
                        continue
                    return "aviso", f"el sitio bloquea revisiones automáticas (código {e.code}); ábralo a mano"
                return "error", f"responde {e.code}"
            except Exception as e:  # sin red, DNS, certificado...
                if metodo == "GET":
                    return "error", f"no se pudo abrir: {type(e).__name__}"
        return "error", "no se pudo abrir"
