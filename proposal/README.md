# Vista estática del diseño publicado

Se genera desde el HTML, CSS, JavaScript y reglas de la aplicación con
`python scripts/build_public_artifacts.py`. Comparte la misma implementación;
únicamente cambia la URL de los datos para usar el snapshot público local.

Servir mediante HTTP: `python3 -m http.server 3000 --bind 127.0.0.1 --directory proposal`.
Abrir `http://127.0.0.1:3000/`. No requiere acceso al portal ni datos privados.

Los archivos generados no se editan directamente. `--check` y las pruebas
verifican que permanezcan alineados con la aplicación y su conjunto público.
