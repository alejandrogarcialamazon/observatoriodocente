# Bajas y marcas de egreso

Edición 2026-12-28.1, esquema JSON 3. La captura de origen sigue siendo la del
26/12/2026: la columna administrativa ya estaba guardada en el archivo privado.
No se cambian calificaciones ni se vuelve a consultar el portal.

## Dentro de Desaprobado

| Subgrupo | Inscripciones |
|---|---:|
| Desaprobado con marca B (baja) | 179 |
| Desaprobado sin marca B | 103 |
| Total Desaprobado | 282 |

La marca B aparece en 345 inscripciones en total, incluidas algunas aprobadas y
regulares. Por eso se cuenta la intersección **Desaprobado ∩ B**, no se restan
todas las B de las desaprobaciones. El porcentaje general aprobado/promocionado
sigue usando el mismo denominador y las calificaciones originales.

B expresa la marca de baja observada. No permite inferir cuándo ocurrió la baja
ni atribuirle una causa al resultado académico.

## En un plano independiente: E

Hay **288 inscripciones con E** correspondientes a **256 personas únicas**.
Las personas se deduplican por código institucional exclusivamente en el entorno
privado. El conjunto público solo contiene cifras agregadas.

E describe la marca de egreso visible al capturar el portal. No prueba que el
egreso haya ocurrido en esa materia o año. Una persona con E puede conservar
resultados Desaprobado en registros históricos; no se reclasifican como aprobados.

Para el historial completo se informan registros y personas únicas. Los filtros
por año, materia y plan cuentan inscripciones con E, sin sumar personas únicas
entre cursos. La cifra de personas se muestra únicamente para el historial completo.

## Campos y validación

- `student_states`: mapa de recuentos B, E y other; su suma coincide con inscriptos.
- `failed_withdrawals`: Desaprobado con B, limitado por ambos recuentos.
- `summary.graduates_unique`: personas con al menos un registro E; no se publica
  una lista de personas ni sus identificadores.
- Los nuevos desgloses se ocultan en cohortes pequeñas y totales protegidos;
  los inscriptos exactos continúan visibles. No se agrega descarga CSV.

La validación incluye casos sintéticos con B aprobado/regular, E desaprobado,
una misma persona E en varios cursos, filtros, nulos por protección y errores de
conciliación. La interfaz, la demo estática, los datos y el diccionario comparten
la edición publicada.
