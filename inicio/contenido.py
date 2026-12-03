"""Carga de textos del sitio desde archivos JSON (inicio/data/*.json) y resolución de enlaces.

Los JSON se vuelven a leer solos cuando cambian (no hay que reiniciar el servidor).

Los enlaces se escriben en el JSON con un prefijo que dice a dónde apuntan:

    pagina:productos            -> página interna (nombre de la URL en estancol/urls.py)
    pagina:inicio#contacto      -> página interna + ancla
    producto:Liviana_eco        -> un producto del catálogo (productos/data/catalogo.json)
    categoria:Estanterias       -> una categoría del catálogo
    ancla:contacto              -> un id de la misma página
    https://... / http://...    -> sitio externo
    mailto:correo@dominio.com   -> correo
    tel:+573001234567           -> teléfono
    whatsapp:573001234567       -> chat de WhatsApp
    mapa:Carrera 69 No 31-83    -> búsqueda en Google Maps

Si un enlace no es válido, se escribe una advertencia en el registro y se usa «#».
`python manage.py validar_enlaces` revisa todo el sitio y lista los enlaces rotos.
"""
import json
import logging
import re
from pathlib import Path
from urllib.parse import quote

from django.urls import NoReverseMatch, reverse

log = logging.getLogger("estancol.contenido")

CARPETA_DATOS = Path(__file__).resolve().parent / "data"
_cache = {}

_RE_CORREO = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
_RE_TEL = re.compile(r"^\+?[0-9 ()\-]{6,20}$")


class ContenidoInvalido(ValueError):
    """Un archivo JSON de contenido está mal escrito (el mensaje dice dónde)."""


def cargar_json(nombre):
    """Lee inicio/data/<nombre>.json; solo vuelve a leerlo si el archivo cambió."""
    ruta = CARPETA_DATOS / f"{nombre}.json"
    mtime = ruta.stat().st_mtime
    guardado = _cache.get(nombre)
    if guardado is None or guardado[0] != mtime:
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise ContenidoInvalido(
                f"{ruta.name} no es un JSON válido (línea {e.lineno}, columna {e.colno}): {e.msg}") from e
        _cache[nombre] = (mtime, datos)
    return _cache[nombre][1]


def _ids_productos():
    from productos.catalogo import cargar_catalogo
    cat = cargar_catalogo()["categorias"]
    return {p["id"] for c in cat for p in c["productos"]}, {c["uid"] for c in cat}


def resolver_enlace(valor):
    """Devuelve (href, problema). `problema` es None si el enlace es válido."""
    if not isinstance(valor, str) or not valor.strip():
        return "#", "enlace vacío"
    valor = valor.strip()

    if valor.startswith(("http://", "https://")):
        if not re.match(r"^https?://[^\s/]+\.[^\s/]+", valor):
            return "#", f"dirección web mal escrita: {valor}"
        return valor, None

    if valor.startswith("mailto:"):
        correo = valor[len("mailto:"):]
        if not _RE_CORREO.match(correo):
            return "#", f"correo inválido (revise tildes o espacios): {correo}"
        return valor, None

    if valor.startswith("tel:"):
        if not _RE_TEL.match(valor[len("tel:"):]):
            return "#", f"teléfono inválido: {valor}"
        return valor, None

    if ":" not in valor:
        return "#", f"enlace sin prefijo (use pagina:, producto:, https://, ...): {valor}"

    tipo, _, resto = valor.partition(":")

    if tipo == "pagina":
        nombre, _, ancla = resto.partition("#")
        try:
            href = reverse(nombre)
        except NoReverseMatch:
            return "#", f"no existe la página «{nombre}»"
        return href + (f"#{ancla}" if ancla else ""), None

    if tipo == "producto":
        productos, _ = _ids_productos()
        if resto not in productos:
            return "#", f"no existe el producto «{resto}» en catalogo.json"
        return f"{reverse('productos')}#{resto}", None

    if tipo == "categoria":
        _, categorias = _ids_productos()
        if resto not in categorias:
            return "#", f"no existe la categoría «{resto}» en catalogo.json"
        return f"{reverse('productos')}#{resto}", None

    if tipo == "ancla":
        return f"#{resto}", None

    if tipo == "whatsapp":
        numero, _, texto = resto.partition("?text=")
        if not re.match(r"^[0-9]{10,15}$", numero):
            return "#", f"número de WhatsApp inválido (solo dígitos con indicativo): {numero}"
        return f"https://wa.me/{numero}" + (f"?text={quote(texto)}" if texto else ""), None

    if tipo == "mapa":
        return "https://www.google.com/maps/search/?api=1&query=" + quote(resto), None

    return "#", f"tipo de enlace desconocido «{tipo}:»"
