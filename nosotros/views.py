from django.shortcuts import render

from inicio.contenido import cargar_json


def cargarInicio(request):
    return render(request, 'nosotros.html', {'pagina': cargar_json('nosotros')})
