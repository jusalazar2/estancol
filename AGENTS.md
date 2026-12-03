# Guía del proyecto Estancol

## Qué es
Sitio corporativo en español de Estancol para presentar soluciones de estantería industrial y mobiliario, proyectos, información de la empresa y recibir solicitudes de cotización. Es una aplicación Django 5.0.3 con plantillas renderizadas en el servidor; no es una SPA. No asumir que todas las páginas ya tienen su contenido en JSON: Inicio, datos comunes, Nosotros y catálogo sí; otras secciones todavía contienen texto en sus plantillas.

## Estructura y recorrido
- `estancol/urls.py`: rutas `/` (inicio), `/nosotros/`, `/productos/`, `/servicios/`, `/contactenos/`, `/enviar_correo/` y administración `/admin/`.
- `inicio/templates/base.html`, `_encabezado.html` y `_pie.html`: estructura compartida, menú, pie, selector de tema y widget de WhatsApp. Encabezado en `inicio/static/css/encabezado-moderno.css` y `inicio/static/js/encabezado-moderno.js`; pie en `inicio/static/css/pie-moderno.css`. Contextos globales en `inicio/context_processors.py` y `productos/context_processors.py`.
- `inicio/views.py` y `inicio/templates/inicio.html`: página principal. Contenido editable en `inicio/data/inicio.json`.
- `nosotros/views.py` y `nosotros/templates/nosotros.html`: página institucional, con estilos en `nosotros/static/css/nosotros-moderno.css` y contenido en `inicio/data/nosotros.json`.
- `productos/views.py`, `productos/catalogo.py` y `productos/templates/productos.html`: catálogo, menú jerárquico, búsqueda, filtros, fichas, galerías y descargas. Productos, proyectos y descargas en `productos/data/catalogo.json`; textos de interfaz en `inicio/data/productos.json`. Estilos y lógica en `productos/static/css/productos-moderno.css` y `productos/static/js/productos-moderno.js`. Los identificadores de productos y categorías sirven como anclas y deben mantenerse estables.
- `servicios/`: página de servicios. `contactenos/`: página y vista que recibe solicitudes, envía correo y redirige; contenido en `inicio/data/contacto.json` y estilos en `contactenos/static/css/contacto-moderno.css`. El formulario compartido está en `inicio/templates/_formulario.html` y sus campos y textos se editan en `inicio/data/inicio.json`.
- `estancol/settings.py`: configuración Django, SQLite (`db.sqlite3`), aplicaciones, archivos estáticos y correo. Las aplicaciones tienen sus propios directorios `static/`; `staticfiles/` es la salida de `collectstatic` y contiene archivos versionados previamente. Editar fuentes, no duplicados generados, salvo que el despliegue lo requiera expresamente.

## Contenido y enlaces
- `inicio/data/sitio.json`: marca, menú, pie y WhatsApp compartidos. `inicio/data/nosotros.json`: textos, imágenes y enlaces de Nosotros. `inicio/data/productos.json`: textos de la página de Productos; el contenido del catálogo se edita en `productos/data/catalogo.json`. Guardar JSON válido en UTF-8; no insertar HTML como contenido.
- `inicio/contenido.py` carga los JSON de `inicio/data/` y los guarda en caché por fecha de modificación; se releen al cambiar sin reiniciar el servidor. `productos/catalogo.py` hace lo mismo para el catálogo. Una modificación debe desplegarse al servidor donde corre Django; el navegador no lee directamente estos archivos.
- Usar el filtro `{% load enlaces %}` y `|enlace` para enlaces configurables. Formatos: `pagina:nosotros`, `pagina:inicio#contacto`, `producto:Liviana_eco`, `categoria:Estanterias`, `ancla:id`, `https://...`, `mailto:...`, `tel:...`, `whatsapp:...` y `mapa:...`. Enlaces inválidos generan advertencia y `#`. Para imágenes usar `{% load static %}` y `{% static ruta %}`.
- Las afirmaciones comerciales y certificaciones proceden del contenido existente; verificar con el responsable antes de añadir cifras, fechas o certificaciones nuevas.

## Desarrollo y pruebas
- Dependencias: `requerements.txt` (nombre real del archivo; contiene Django 5.0.3). Crear entorno virtual con una versión compatible de Python, instalar con `python -m pip install -r requerements.txt` y ejecutar `python manage.py runserver`.
- Comprobaciones: `python manage.py check`, `python manage.py test` y `python manage.py validar_enlaces --paginas nosotros`. El último también valida los JSON comunes y puede señalar problemas preexistentes fuera de Nosotros. Sin `--externos` no consulta páginas externas.
- Tras cambiar CSS o imágenes, en un despliegue que sirva `STATIC_ROOT`, ejecutar `python manage.py collectstatic` según el procedimiento del servidor; no modificar de forma indiscriminada los archivos recolectados.
- No enviar correos reales durante pruebas: usar el backend de pruebas o mocks. No imprimir ni copiar secretos.

## Precauciones
- Hay configuración y credenciales sensibles en código y el correo de contacto desactiva la verificación TLS durante el envío. Tratarlo como deuda de seguridad: no reproducir valores en documentación o logs; coordinar rotación y reparación por separado.
- Preservar cambios del usuario y revisar rama/estado Git antes de trabajar. No asumir que el entorno virtual existente está operativo o sea portable entre máquinas.
