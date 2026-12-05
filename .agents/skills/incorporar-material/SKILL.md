---
name: incorporar-material
description: Catalogá y extraé material teórico y antecedentes de finales. Incorporá a la wiki los conceptos de diseño que se puedan fundamentar con fuentes teóricas.
---

# Incorporar material

1. Revisá los archivos pendientes en `fuentes/teoria-pendiente/` y
   `fuentes/practica-pendiente/`. Clasificalos por contenido y procedencia.
   Si un archivo llegó a la carpeta equivocada, usá el destino que
   corresponda por su tipo. Dejá pendientes los casos ambiguos e indicá
   qué dato falta.
2. Leé `fuentes/catalogo.yaml` y asigná el siguiente ID disponible para el
   tipo de fuente. Conservá los IDs existentes y los bytes originales.

   | Tipo | ID | Destino dentro de `fuentes/` |
   |---|---|---|
   | `oficial`, teoría de la cátedra | `OFF-NNN` | `teoria-procesada/` |
   | `externa`, teoría complementaria, incluidos apuntes de autoría sin verificar | `EXT-NNN` | `teoria-procesada/` |
   | `practica`, antecedentes de finales | `PR-NNN` | `practica-procesada/` |

   Verificá que el nombre esté disponible antes de mover cada archivo a
   `originales/`. Registrá `id`, `titulo`, `tipo` y `ruta`. Para
   práctica, registrá `clase` como `consigna`, `informe`, `devolucion`
   u `otro`. Usá `casos` para enlazar piezas del mismo caso cuando el
   contenido confirme la relación. Escribí los identificadores de caso
   en minúsculas, separados por guiones y sin tildes.
3. Guardá el extracto en `extractos/<ID>.md` dentro de la carpeta
   procesada correspondiente. Registrá `extracto` en el catálogo.
   Ambas rutas son relativas a `fuentes/`. Usá
   `herramientas/extraer_pdf.py` para PDF y
   `herramientas/extraer_office.py` para DOCX o PPTX, con el archivo de
   entrada y `--salida`. Copiá el texto plano a Markdown en UTF-8 con el
   encabezado `# Extracto de fuente: <ID>`. Para otros formatos, generá
   un extracto cuando pueda reproducir fielmente el contenido. Si falla
   la extracción, preservá el original y comunicá el problema. Consultá
   el original si una afirmación depende de una figura o de la disposición visual.
4. Para teoría, buscá los conceptos en `wiki/indice.md` y los temas
   existentes. Usá `wiki/plantilla-tema.md` para sintetizar por concepto,
   citar secciones y atribuir desacuerdos. Actualizá el índice al crear
   o mover temas. Para antecedentes, finalizá después de catalogar y extraer.
5. Ejecutá `python herramientas/validar_repo.py` y revisá los cambios,
   incluidos los archivos nuevos. Indicá qué fuentes incorporaste, qué
   cambió en la wiki y qué dudas de clasificación o extracción quedan.
