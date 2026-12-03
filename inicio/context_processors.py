from .contenido import cargar_json


def sitio(request):
    """Textos comunes a todas las páginas (barra superior, pie, WhatsApp): inicio/data/sitio.json."""
    return {"sitio": cargar_json("sitio")}
