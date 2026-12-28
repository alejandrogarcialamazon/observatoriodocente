# Cabecera fija · 28/12/2026

Versión web 2026.12.28.3. La cabecera conserva el menú visible al desplazarse en escritorio y móvil. El espacio de los enlaces internos se adapta a la altura real del encabezado, también al cambiar el tamaño de la ventana. Se conserva la navegación por teclado y la preferencia de movimiento reducido.

## Validación

- 74 pruebas correctas: 29 Python, 10 JavaScript y 35 de navegador.
- Cabecera en el borde superior durante el desplazamiento y títulos visibles al navegar a Cursos, Prácticas y Datos, en 390 y 1440 píxeles.
- Ajuste de altura comprobado al pasar de escritorio a móvil; layouts de 320 a 1920 píxeles y controles axe de accesibilidad correctos.
- Sitio público HTTPS comprobado: versión, cabeceras de seguridad, rutas, filtros, detalle, ausencia de CSV y coincidencia completa del documento estadístico con el snapshot versionado.
- Imagen ARM64 candidata ensayada con acceso de lector y sin puertos publicados. Sólo se recreó la aplicación; base, proxy y demás contenedores preservados. Imagen, fuentes y configuración anteriores conservadas para reversión.

El conjunto sigue en 2026-12-28.1, esquema 3: 39 cursos, 4 materias y 990 inscripciones. Este cambio no modifica datos, credenciales ni respaldos programados.

![Menú visible al navegar en móvil](menu28-movil.png)

![Menú visible al navegar en escritorio](menu28-escritorio.png)
