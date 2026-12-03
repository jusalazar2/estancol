from django.test import TestCase

from .contenido import cargar_json, resolver_enlace


class ResolverEnlaceTests(TestCase):
    def test_enlaces_validos(self):
        casos = {
            "pagina:productos": "/productos/",
            "pagina:inicio#contacto": "/#contacto",
            "producto:Liviana_eco": "/productos/#Liviana_eco",
            "categoria:Estanterias": "/productos/#Estanterias",
            "ancla:contacto": "#contacto",
            "https://www.estanterias.co": "https://www.estanterias.co",
            "mailto:proyectos@estanteriasdecolombia.com": "mailto:proyectos@estanteriasdecolombia.com",
            "tel:+573202545789": "tel:+573202545789",
            "whatsapp:573232235789": "https://wa.me/573232235789",
        }
        for valor, esperado in casos.items():
            href, problema = resolver_enlace(valor)
            self.assertIsNone(problema, valor)
            self.assertEqual(href, esperado)

    def test_enlaces_invalidos(self):
        for valor in ("pagina:no_existe", "producto:NoExiste", "categoria:Nada", "mailto:a@estanterías.com",
                      "tel:abc", "whatsapp:123", "http://x", "sin-prefijo", "raro:algo", "", None):
            href, problema = resolver_enlace(valor)
            self.assertEqual(href, "#", valor)
            self.assertTrue(problema, valor)


class PaginaInicioTests(TestCase):
    def test_inicio_muestra_el_contenido_del_json(self):
        pagina, sitio = cargar_json("inicio"), cargar_json("sitio")
        html = self.client.get("/").content.decode()
        self.assertIn(pagina["portada"][0]["titulo"], html)
        self.assertIn(pagina["acerca"]["titulo"], html)
        self.assertIn(sitio["pie"]["contacto_titulo"], html)
        for p in pagina["productos"]["items"]:
            self.assertIn(p["titulo"], html)

    def test_menu_compartido_conserva_anclas_y_controles(self):
        from productos.catalogo import cargar_catalogo
        for ruta in ("/", "/nosotros/", "/productos/", "/contactenos/"):
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(ruta)
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, "css/encabezado-moderno.css")
                self.assertContains(respuesta, "js/encabezado-moderno.js")
                self.assertContains(respuesta, 'data-bs-auto-close="outside"')
                for categoria in cargar_catalogo()["categorias"]:
                    self.assertContains(respuesta, 'href="/productos/#%s"' % categoria["uid"])
                    for producto in categoria["productos"]:
                        self.assertContains(respuesta, 'href="/productos/#%s"' % producto["id"])

    def test_pie_compartido_se_alimenta_de_json(self):
        sitio = cargar_json('sitio')
        for ruta in ('/', '/nosotros/', '/productos/', '/contactenos/'):
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(ruta)
                self.assertContains(respuesta, 'css/pie-moderno.css')
                self.assertContains(respuesta, sitio['pie']['descripcion'])
                self.assertContains(respuesta, sitio['pie']['boton_texto'])
                for dato in sitio['pie']['enlaces'] + sitio['pie']['contacto']:
                    self.assertContains(respuesta, dato['texto'])
                self.assertContains(respuesta, 'href="/contactenos/"')

    def test_enlaces_de_inicio_json_apuntan_a_destinos_validos(self):
        def enlaces(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if k == "enlace":
                        yield v
                    else:
                        yield from enlaces(v)
            elif isinstance(x, list):
                for v in x:
                    yield from enlaces(v)

        for valor in enlaces(cargar_json("inicio")):
            self.assertIsNone(resolver_enlace(valor)[1], valor)
