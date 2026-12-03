import copy
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.contrib.staticfiles import finders
from django.test import SimpleTestCase
from django.urls import reverse

from inicio import contenido


class NosotrosTests(SimpleTestCase):
    def test_pagina_muestra_contenido_y_enlaces_del_json(self):
        datos = contenido.cargar_json('nosotros')
        respuesta = self.client.get(reverse('nosotros'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, datos['portada']['titulo'])
        self.assertContains(respuesta, datos['presentacion']['parrafos'][0])
        self.assertContains(respuesta, datos['proposito']['mision']['texto'])
        self.assertContains(respuesta, datos['proposito']['vision']['texto'])
        self.assertContains(respuesta, datos['tecnologia']['descripcion'])
        for certificacion in datos['calidad']['certificaciones']:
            self.assertContains(respuesta, certificacion['nombre'])
        self.assertContains(respuesta, '/static/' + datos['calidad']['imagen'])
        self.assertContains(respuesta, datos['calidad']['imagen_alt'])
        self.assertContains(respuesta, reverse('productos'))
        self.assertContains(respuesta, reverse('contactenos'))
        self.assertContains(respuesta, '/static/css/nosotros-moderno.css')

    def test_relee_cambios_del_json_sin_reiniciar(self):
        datos = copy.deepcopy(contenido.cargar_json('nosotros'))
        with tempfile.TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / 'nosotros.json'
            datos['portada']['titulo'] = 'Título inicial de prueba'
            archivo.write_text(json.dumps(datos, ensure_ascii=False), encoding='utf-8')
            sitio = contenido.cargar_json('sitio')
            (Path(carpeta) / 'sitio.json').write_text(json.dumps(sitio, ensure_ascii=False), encoding='utf-8')
            with patch.object(contenido, 'CARPETA_DATOS', Path(carpeta)):
                contenido._cache.pop('nosotros', None)
                try:
                    self.assertContains(self.client.get(reverse('nosotros')), 'Título inicial de prueba')
                    anterior = archivo.stat().st_mtime
                    datos['portada']['titulo'] = 'Título actualizado de prueba'
                    archivo.write_text(json.dumps(datos, ensure_ascii=False), encoding='utf-8')
                    os.utime(archivo, (anterior + 2, anterior + 2))
                    self.assertContains(self.client.get(reverse('nosotros')), 'Título actualizado de prueba')
                finally:
                    contenido._cache.pop('nosotros', None)
                    contenido._cache.pop('sitio', None)

    def test_imagenes_y_enlaces_del_json_existen(self):
        datos = contenido.cargar_json('nosotros')
        for seccion in ('portada', 'presentacion', 'tecnologia', 'calidad'):
            self.assertTrue(finders.find(datos[seccion]['imagen']), datos[seccion]['imagen'])
        for boton in (datos['portada']['boton'], datos['portada']['boton_secundario'], datos['contacto']['boton']):
            self.assertIsNone(contenido.resolver_enlace(boton['enlace'])[1])
