import logging

from django import template

from inicio.contenido import resolver_enlace

register = template.Library()
log = logging.getLogger("estancol.contenido")


@register.filter
def enlace(valor):
    """{{ item.enlace|enlace }} -> URL final. Si el enlace es inválido avisa en el registro y devuelve «#»."""
    href, problema = resolver_enlace(valor)
    if problema:
        log.warning("Enlace inválido en el contenido (%s): %s", valor, problema)
    return href


@register.filter
def externo(valor):
    """True si el enlace sale del sitio (para abrirlo en otra pestaña)."""
    return isinstance(valor, str) and valor.startswith(("http://", "https://"))


@register.filter
def a_json(valor):
    """Serializa un dict/lista a JSON (para atributos data-* que lee JavaScript)."""
    import json
    return json.dumps(valor, ensure_ascii=False)
