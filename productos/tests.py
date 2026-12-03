import copy
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.contrib.staticfiles import finders
from django.test import SimpleTestCase
from django.urls import reverse

from inicio.contenido import cargar_json
from . import catalogo


class CatalogoTests(SimpleTestCase):
    def test_renderiza_todos_los_datos_y_conserva_enlaces(self):
        datos = catalogo.cargar_catalogo()
        interfaz = cargar_json('productos')
        respuesta = self.client.get(reverse('productos'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, interfaz['portada']['titulo'])
        self.assertContains(respuesta, interfaz['catalogo']['buscar'])
        self.assertContains(respuesta, '/static/css/productos-moderno.css')
        self.assertContains(respuesta, '/static/js/productos-moderno.js')
        for categoria in datos['categorias']:
            self.assertContains(respuesta, 'data-filtro="%s"' % categoria['uid'])
            for producto in categoria['productos']:
                self.assertContains(respuesta, 'data-id="%s"' % producto['id'])
                self.assertContains(respuesta, 'id="producto-%s"' % producto['uid'])
                self.assertTrue(finders.find(producto['imagen']))
                if producto['ficha_tecnica']:
                    self.assertTrue(finders.find(producto['ficha_tecnica']))
        for descarga in datos['descargas']:
            self.assertContains(respuesta, descarga['titulo'])
            self.assertTrue(finders.find(descarga['archivo']))
        for proyecto in datos['proyectos']:
            self.assertContains(respuesta, 'id="proyecto-%s"' % proyecto['uid'], count=1)
            for imagen in proyecto['imagenes']:
                self.assertTrue(finders.find(imagen), imagen)

    def test_valida_productos_y_proyectos(self):
        with self.assertRaises(catalogo.CatalogoInvalido):
            catalogo._normalizar({'categorias': [{'titulo': 'Ejemplo', 'elementos': [{'id': 'x'}]}]})
        with self.assertRaises(catalogo.CatalogoInvalido):
            catalogo._normalizar({'categorias': [{'titulo': 'Ejemplo', 'elementos': [{'id': 'x', 'titulo': 'X', 'proyectos': ['ausente']}]}]})
        with self.assertRaises(catalogo.CatalogoInvalido):
            catalogo._normalizar({'categorias': [{'titulo': 'Ejemplo', 'elementos': [{'id': 'x', 'titulo': 'X'}, {'id': 'x', 'titulo': 'Otro'}]}]})

    def test_relee_catalogo_al_cambiar_archivo(self):
        original = json.loads(catalogo.RUTA_CATALOGO.read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / 'catalogo.json'
            datos = copy.deepcopy(original)
            datos['categorias'][0]['titulo'] = 'Categoria inicial'
            ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding='utf-8')
            with patch.object(catalogo, 'RUTA_CATALOGO', ruta):
                catalogo._cache.update(mtime=None, datos=None)
                try:
                    self.assertEqual(catalogo.cargar_catalogo()['categorias'][0]['titulo'], 'Categoria inicial')
                    anterior = ruta.stat().st_mtime
                    datos['categorias'][0]['titulo'] = 'Categoria actualizada'
                    ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding='utf-8')
                    os.utime(ruta, (anterior + 2, anterior + 2))
                    self.assertEqual(catalogo.cargar_catalogo()['categorias'][0]['titulo'], 'Categoria actualizada')
                finally:
                    catalogo._cache.update(mtime=None, datos=None)
