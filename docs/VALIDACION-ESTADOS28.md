# Validación de bajas y egreso

Versión web **2026.12.28.2**, conjunto **2026-12-28.1**, esquema JSON **3**.
La fecha de captura sigue siendo el 26/12/2026.

## Conciliación

- Se conservan 39 cursos, 37 comisiones, 4 materias, 990 inscripciones y 740 personas.
- De 282 resultados Desaprobado, 179 tienen marca B y 103 no la tienen.
- Hay 345 inscripciones B en todos los resultados; no se restan todas de Desaprobado.
- E se informa aparte: 288 inscripciones y 256 personas únicas en el historial completo.
- Las calificaciones originales y el denominador de aprobación permanecen iguales.
- Los campos nuevos se suprimen donde ya se protegían resultados de cohortes pequeñas.

## Pruebas

**70 pruebas aprobadas:** 29 Python, 10 JavaScript y 31 de navegador, más
21 controles de calidad del conjunto público. Se incluyen:

- B con resultados Aprobado, Regular y Desaprobado para verificar la intersección.
- E con resultado Desaprobado y personas E repetidas en varios cursos.
- Conciliación de estados por inscripción y límites del número de personas únicas.
- Filtros con y sin cohortes pequeñas, ausencia de cifras antiguas en la pantalla.
- Módulo versionado para impedir que un navegador reutilice el esquema anterior.
- Datos incompatibles, errores, reintento, teclado, contraste, móvil y demo estática.

## Publicación

Imagen ARM64 probada con PostgreSQL aislado en OCI. Migración del documento
anterior, reversión y nueva migración ensayadas. Se conserva el archivo privado y
se actualiza solo el documento agregado y la aplicación, con un punto de retorno.
El despliegue incorpora la versión de los módulos en sus URL de caché.

La verificación desde Internet comprueba el snapshot completo, las marcas B/E,
HTTPS, rutas de lectura, filtros, accesibilidad y móvil. Los respaldos externos
anteriores y posteriores se verifican mediante restauración aislada.

El recibo de esta entrega documenta el resultado observado. No se publican
nombres, correos, códigos de estudiante, notas individuales ni credenciales.

## Interpretación

B y E son estados observados, no fechas ni explicaciones causales. E no se
atribuye a esta materia o año. Las personas únicas con E no se suman entre filtros.
El diccionario y [ESTADOS-B-E.md](ESTADOS-B-E.md) describen el contrato y sus límites.

[Recibo de verificación](release-2026.12.28.2.json).

![Resultados publicados](estados28-publico.png)

![Plano de estado y egreso](estados28-egreso.png)

[Vista móvil](estados28-movil.png).
