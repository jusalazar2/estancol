from .catalogo import cargar_catalogo


def catalogo_menu(request):
    """Pone el catálogo en todas las plantillas (lo usa el menú «Catalogo» de base.html)."""
    return {"menu_catalogo": cargar_catalogo()["categorias"]}
