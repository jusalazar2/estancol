"""Carga del catálogo de productos desde productos/data/catalogo.json.

Para agregar o cambiar productos, categorías, proyectos o descargas basta con editar
el JSON: el archivo se vuelve a leer automáticamente cuando cambia (sin reiniciar).
"""
import json
import re
from pathlib import Path

RUTA_CATALOGO = Path(__file__).resolve().parent / "data" / "catalogo.json"

_cache = {"mtime": None, "datos": None}


class CatalogoInvalido(ValueError):
    """El JSON del catálogo tiene un error de contenido (con un mensaje claro)."""


def _uid(texto):
    """Identificador seguro para usar en ids de HTML (sin tildes, espacios ni símbolos)."""
    return re.sub(r"[^A-Za-z0-9_-]", "-", texto)


def _normalizar(crudo):
    proyectos = {}
    for pid, p in crudo.get("proyectos", {}).items():
        imagenes = p.get("imagenes", [])
        proyectos[pid] = {
            "id": pid,
            "uid": _uid(pid),
            "titulo": p.get("titulo", pid),
            "portada": p.get("portada") or (imagenes[0] if imagenes else ""),
            "imagenes": imagenes,
        }

    ids_vistos = set()

    def producto(p, ubicacion):
        if "id" not in p or "titulo" not in p:
            raise CatalogoInvalido(f"Un producto de «{ubicacion}» necesita al menos 'id' y 'titulo'.")
        if p["id"] in ids_vistos:
            raise CatalogoInvalido(f"El id de producto «{p['id']}» está repetido.")
        ids_vistos.add(p["id"])
        faltan = [i for i in p.get("proyectos", []) if i not in proyectos]
        if faltan:
            raise CatalogoInvalido(
                f"El producto «{p['id']}» usa proyectos que no existen en 'proyectos': {', '.join(faltan)}.")
        return {
            "id": p["id"],
            "uid": _uid(p["id"]),
            "titulo": p["titulo"],
            "encabezado": p.get("encabezado") or p["titulo"],
            "nombre": p.get("nombre") or p["titulo"],
            "descripcion": p.get("descripcion", ""),
            "imagen": p.get("imagen", ""),
            "ficha_tecnica": p.get("ficha_tecnica", ""),
            "proyectos": [proyectos[i] for i in p.get("proyectos", [])],
            "contacto": bool(p.get("contacto", False)),
        }

    categorias = []
    for c in crudo.get("categorias", []):
        if "titulo" not in c:
            raise CatalogoInvalido("Una categoría no tiene 'titulo'.")
        elementos, planos = [], []
        for e in c.get("elementos", []):
            if "subcategoria" in e:
                prods = [producto(p, e["subcategoria"]) for p in e.get("productos", [])]
                elementos.append({"subcategoria": e["subcategoria"], "uid": _uid(e["subcategoria"]),
                                  "productos": prods})
                planos.extend(prods)
            else:
                p = producto(e, c["titulo"])
                elementos.append({"producto": p})
                planos.append(p)
        categorias.append({"titulo": c["titulo"], "uid": _uid(c["titulo"]),
                           "elementos": elementos, "productos": planos})

    # Proyectos que realmente se usan, sin repetir (un proyecto puede salir en varios productos).
    usados = {}
    for c in categorias:
        for p in c["productos"]:
            for pr in p["proyectos"]:
                usados.setdefault(pr["id"], pr)

    return {
        "categorias": categorias,
        "proyectos": list(usados.values()),
        "descargas": crudo.get("descargas", []),
    }


def cargar_catalogo():
    """Devuelve el catálogo normalizado; relee el JSON solo si el archivo cambió."""
    mtime = RUTA_CATALOGO.stat().st_mtime
    if _cache["mtime"] != mtime:
        try:
            crudo = json.loads(RUTA_CATALOGO.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise CatalogoInvalido(
                f"catalogo.json no es un JSON válido (línea {e.lineno}, columna {e.colno}): {e.msg}") from e
        _cache["datos"] = _normalizar(crudo)
        _cache["mtime"] = mtime
    return _cache["datos"]
