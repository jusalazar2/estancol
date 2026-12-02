from django.shortcuts import render

from .catalogo import cargar_catalogo


def cargarInicio(request):
    return render(request, 'productos.html', cargar_catalogo())
