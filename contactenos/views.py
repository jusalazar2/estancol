from django.shortcuts import render, redirect
from django.core.mail import EmailMessage
from django.contrib import messages
from django.conf import settings

def cargarInicio(request):
    return render(request, 'contactenos.html')

def enviar_correo(request):
    if request.method == 'POST':
        # 1. Capturar los datos del formulario usando el atributo 'name'
        nombres = request.POST.get('nombres')
        apellidos = request.POST.get('apellidos')
        correo = request.POST.get('correo')
        direccion = request.POST.get('direccion')
        pais = request.POST.get('pais')
        municipio = request.POST.get('municipio')
        barrio = request.POST.get('barrio')
        observaciones = request.POST.get('observaciones')

        # 2. Estructurar el cuerpo del correo
        asunto = f'Nuevo mensaje de contacto de {nombres} {apellidos}'
        cuerpo = f"""
        Has recibido un nuevo mensaje de contacto:
        
        Nombres: {nombres} {apellidos}
        Correo: {correo}
        Dirección: {direccion}, {barrio}, {municipio}, {pais}
        
        Observaciones:
        {observaciones}
        """

        try:
            # 3. Enviar el correo
            email = EmailMessage(
                subject=asunto,
                body=cuerpo,
                from_email=settings.EMAIL_HOST_USER,
                to=[correo], # Reemplaza con el correo donde recibirás los mensajes
                reply_to=[correo] if correo else None 
            )
            email.send()
            
            # Mensaje de éxito
            messages.success(request, 'Tus datos han sido enviados exitosamente. ¡Nos contactaremos pronto!')
        except Exception as e:
            messages.error(request, f'Hubo un error al enviar tu mensaje. Intenta más tarde.')

        # Redirigir de vuelta a la página del formulario
        return redirect('contactenos')

    return render(request, 'contactenos.html')