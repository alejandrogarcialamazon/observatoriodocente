# Validación y despliegue de las etapas 3 y 4

Versión web: **2026.12.27.2**. Conjunto: **2026-12-27.1**, esquema JSON **2**.
Desplegada y comprobada el **27/12/2026** en la VM existente de OCI.
[Recibo público de verificación](release-2026.12.27.2.json).

## Aplicación y contenido

- Cabecera horizontal con logo y fotografía aportados, iconos SVG locales,
  tonos petróleo/ocre y mayor ancho útil. Indicadores compactos y gráficos en
  el primer tramo de la pantalla, con títulos descriptivos.
- Navegación por teclado, foco del diálogo, tabla desplazable, movimiento reducido
  y pantallas de 320, 390, 768, 1024 y 1920 píxeles comprobados.
- Reglas de accesibilidad axe verificadas en escritorio, diálogo, lectura guiada
  y prácticas expandidas en móvil. No constituye certificación formal WCAG.
- Clasificación editorial sin duplicar cursos, perfil basado en el historial y
  tres prácticas originales identificadas como muestras.
- Demo estática generada desde el mismo HTML, CSS y módulos de la aplicación;
  solo cambia el origen de los datos.
- Se conservan materias unificadas, inscriptos completos y ausencia de CSV.

## Comprobaciones automatizadas

**62 pruebas aprobadas:** 26 Python, 8 JavaScript y 28 de navegador. Los 19
controles públicos de QA continúan correctos. Las pruebas cubren errores y
reintento, datos incompatibles, filtros, cohortes pequeñas, horas desconocidas,
foco, contraste, móvil, demo estática, prácticas y transacción de migración.

La integración real detectó y corrigió la lectura de saltos de línea en el
secreto del lector al inicializar una base nueva. Se verificó la autenticación
TCP y sus privilegios; el workflow añade esta comprobación con PostgreSQL recién
creado. Los valores de las contraseñas no se muestran ni se distribuyen.

## Validación real en OCI

- Imagen ARM64 construida con dependencias fijadas. Sus fuentes coinciden con
  las verificadas localmente, mediante el digest publicado en el recibo.
- Proyecto temporal con base, redes y secretos propios, accesible solo por
  loopback. Migración del documento anterior, reversión y segunda migración
  ensayadas antes de promover la imagen.
- Respaldo externo anterior al cambio, con descifrado y restauración aislada
  correctos de 39 cursos y el archivo privado completo.
- Captura privada conciliada mediante digest, sin exportar sus registros.
  Se actualizó únicamente `published.dashboard`; el archivo original se conservó.
- Contenedor de aplicación actualizado. Los contenedores de base, proxy y demás
  servicios conservaron su identidad. Roles separados, UID sin root, raíz de
  solo lectura y límite HTTP 429 comprobados en producción.
- Verificación HTTPS desde Internet: cabeceras, rutas permitidas, rechazo de
  escritura, estadísticas idénticas al snapshot, filtros, detalle, prácticas,
  accesibilidad y vista móvil.
- Respaldo externo posterior al despliegue también restaurado correctamente.
  Imagen y documento anteriores retenidos para reversión.

## Evidencia visual del sitio público

![Escritorio](etapas34-publico.png)

![Enfoque y prácticas](etapas34-muestras.png)

[Captura móvil](etapas34-movil.png).

## Límites del registro

La captura del portal sigue siendo manual y conserva su fecha original. Las
horas faltantes no se estiman. Las muestras no prueban una metodología histórica
ni un resultado de aprendizaje. Suprimir resultados de cohortes pequeñas no
acredita anonimización formal. La validación no equivale a una auditoría integral
de seguridad; se conservan los controles y el procedimiento de recuperación.
