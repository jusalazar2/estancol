import ssl
from django.shortcuts import render, redirect
from django.core.mail import EmailMessage
from django.contrib import messages
from django.conf import settings
from inicio.contenido import cargar_json


def cargarInicio(request):
    return render(request, 'contactenos.html', {
        'contacto': cargar_json('contacto'),
        'formulario': cargar_json('inicio')['contacto']['formulario'],
    })

def enviar_correo(request):
    if request.method == 'POST':
        # 1. Capturar los nuevos datos comerciales
        nombre_empresa = request.POST.get('nombre_empresa')
        telefono = request.POST.get('telefono')
        correo = request.POST.get('correo')
        pais = request.POST.get('pais')
        municipio = request.POST.get('municipio')
        direccion = request.POST.get('direccion')
        tipo_estanteria = request.POST.get('tipo_estanteria')
        capacidad_carga = request.POST.get('capacidad_carga')
        observaciones = request.POST.get('observaciones')

        # 2. Estructurar un correo profesional para el área de ventas
        asunto = f'NUEVA COTIZACIÓN WEB - {nombre_empresa}'
        cuerpo = f"""
Se ha recibido una nueva solicitud de cotización desde la página web.

=========================================
      DATOS DEL CLIENTE / EMPRESA
=========================================
Nombre / Razón Social : {nombre_empresa}
Teléfono de contacto  : {telefono}
Correo electrónico    : {correo}
Ubicación             : {direccion}, {municipio}, {pais}

=========================================
      DETALLES DEL REQUERIMIENTO
=========================================
Tipo de Estantería    : {tipo_estanteria}
Carga por nivel       : {capacidad_carga}

OBSERVACIONES / MEDIDAS:
-----------------------------------------
{observaciones}
"""

        # 3. Guardar contexto SSL original
        contexto_ssl_original = ssl.create_default_context

        try:
            # 4. Evadir certificado de Hestia
            ssl.create_default_context = ssl._create_unverified_context
            
            # 5. Enviar correo
            email = EmailMessage(
                subject=asunto,
                body=cuerpo,
                from_email=settings.EMAIL_HOST_USER,
                to=['proyectos@estanteriasdecolombia.com'],
                reply_to=[correo] if correo else None
            )
            email.send()
            
            messages.success(request, '¡Tu solicitud de cotización ha sido enviada exitosamente! Un asesor se contactará contigo muy pronto.')
        except Exception as e:
            print(f"==== ERROR DE CORREO: {e} ====")
            messages.error(request, 'Hubo un error al enviar tu solicitud. Intenta más tarde.')
        finally:
            # 6. Restaurar seguridad SSL
            ssl.create_default_context = contexto_ssl_original

        return redirect('contactenos')

    return cargarInicio(request)