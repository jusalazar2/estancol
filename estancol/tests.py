from unittest.mock import patch

from django.test import Client, SimpleTestCase
from django.urls import reverse


class DominioTests(SimpleTestCase):
    def test_dominio_con_y_sin_www(self):
        for host in ('estanterias.co', 'www.estanterias.co'):
            with self.subTest(host=host):
                respuesta = Client().get('/', secure=True, HTTP_HOST=host)
                self.assertEqual(respuesta.status_code, 200)

    def test_formulario_csrf_mismo_origen_y_correo_simulado(self):
        for host in ('estanterias.co', 'www.estanterias.co'):
            with self.subTest(host=host):
                cliente = Client(enforce_csrf_checks=True)
                respuesta = cliente.get(reverse('contactenos'), secure=True, HTTP_HOST=host)
                self.assertEqual(respuesta.status_code, 200)
                token = cliente.cookies['csrftoken'].value
                datos = {
                    'nombre_empresa': 'Empresa de prueba', 'telefono': '1234567890',
                    'correo': 'prueba@example.com', 'pais': 'Colombia', 'municipio': 'Bogotá',
                    'direccion': 'Dirección de prueba', 'tipo_estanteria': 'Cantilever',
                    'capacidad_carga': 'No especificada', 'observaciones': 'Proyecto de prueba',
                }
                with patch('contactenos.views.EmailMessage') as email:
                    respuesta = cliente.post(reverse('enviar_correo'), datos, secure=True,
                                             HTTP_HOST=host, HTTP_ORIGIN='https://' + host,
                                             HTTP_X_CSRFTOKEN=token)
                    self.assertRedirects(respuesta, reverse('contactenos'), fetch_redirect_response=False)
                    email.return_value.send.assert_called_once_with()

    def test_csrf_rechaza_origen_no_autorizado(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.get(reverse('contactenos'), secure=True, HTTP_HOST='www.estanterias.co')
        respuesta = cliente.post(reverse('enviar_correo'), {'correo': 'prueba@example.com'}, secure=True,
                                 HTTP_HOST='www.estanterias.co', HTTP_ORIGIN='https://origen-ajeno.example',
                                 HTTP_X_CSRFTOKEN=cliente.cookies['csrftoken'].value)
        self.assertEqual(respuesta.status_code, 403)
