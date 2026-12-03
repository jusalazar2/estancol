from django.shortcuts import render

from inicio.contenido import cargar_json
from .catalogo import cargar_catalogo


def cargarInicio(request):
    contexto = dict(cargar_catalogo())
    contexto['pagina'] = cargar_json('productos')
    return render(request, 'productos.html', contexto)
