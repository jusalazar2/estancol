from unittest.mock import patch

from django.test import Client, TestCase
from django.urls import reverse

from inicio.contenido import cargar_json


class ContactoTests(TestCase):
    def test_formulario_compartido_en_inicio_y_contacto(self):
        campos = cargar_json('inicio')['contacto']['formulario']['secciones']
        for pagina in ('inicio', 'contactenos'):
            with self.subTest(pagina=pagina):
                respuesta = self.client.get(reverse(pagina))
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, 'css/contacto-moderno.css')
                self.assertContains(respuesta, 'action="/enviar_correo/" method="POST"')
                self.assertContains(respuesta, 'name="csrfmiddlewaretoken"')
                formulario = cargar_json('inicio')['contacto']['formulario']
                self.assertContains(respuesta, formulario['antetitulo'])
                self.assertContains(respuesta, formulario['ayuda'])
                for seccion in campos:
                    for campo in seccion['campos']:
                        self.assertContains(respuesta, 'name="%s"' % campo['nombre'])
                        self.assertContains(respuesta, 'for="cotizacion-%s"' % campo['nombre'])

    def test_get_endpoint_tambien_muestra_contacto(self):
        respuesta = self.client.get(reverse('enviar_correo'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, cargar_json('contacto')['titulo'])
        self.assertContains(respuesta, 'name="nombre_empresa"')

    def test_iconos_del_selector_tema_estan_disponibles(self):
        for ruta in (reverse('contactenos'), reverse('enviar_correo')):
            respuesta = self.client.get(ruta)
            for icono in ('check2', 'circle-half', 'moon-stars-fill', 'sun-fill'):
                self.assertContains(respuesta, 'id="%s"' % icono, count=1)

    def test_post_csrf_correo_simulado_y_redireccion(self):
        cliente = Client(enforce_csrf_checks=True)
        url = reverse('enviar_correo')
        datos = {
            'nombre_empresa': 'Empresa de prueba', 'telefono': '1234567890',
            'correo': 'prueba@example.com', 'pais': 'Colombia', 'municipio': 'Bogotá',
            'direccion': 'Dirección de prueba', 'tipo_estanteria': 'Cantilever',
            'capacidad_carga': 'No especificada', 'observaciones': 'Proyecto de prueba',
        }
        with patch('contactenos.views.EmailMessage') as email:
            self.assertEqual(cliente.post(url, datos).status_code, 403)
            cliente.get(reverse('contactenos'))
            respuesta = cliente.post(url, datos, HTTP_X_CSRFTOKEN=cliente.cookies['csrftoken'].value)
            self.assertRedirects(respuesta, reverse('contactenos'), fetch_redirect_response=False)
            email.return_value.send.assert_called_once_with()
            argumentos = email.call_args.kwargs
            self.assertEqual(argumentos['reply_to'], ['prueba@example.com'])
            for valor in datos.values():
                self.assertIn(valor, argumentos['body'] if valor != 'Empresa de prueba' else argumentos['subject'])
            self.assertContains(cliente.get(reverse('contactenos')), 'solicitud de cotización ha sido enviada')

    def test_fallo_de_correo_simulado_conserva_redireccion_y_mensaje(self):
        with patch('contactenos.views.EmailMessage') as email:
            email.return_value.send.side_effect = RuntimeError('fallo simulado')
            respuesta = self.client.post(reverse('enviar_correo'), {'correo': 'prueba@example.com'})
        self.assertRedirects(respuesta, reverse('contactenos'), fetch_redirect_response=False)
        self.assertContains(self.client.get(reverse('contactenos')), 'Hubo un error al enviar tu solicitud')
