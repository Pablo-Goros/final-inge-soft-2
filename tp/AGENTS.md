# Trabajo final

## Partir de la consigna vigente

1. Leé [consigna.md](consigna.md) para identificar el sistema asignado, los
   requisitos y los entregables. Consultá el [índice](indice.md) para
   ubicar las secciones del informe. Marcá los requisitos pendientes de
   confirmar como preguntas abiertas o supuestos explícitos.
2. Consultá la wiki y sus fuentes teóricas para fundamentar el diseño.
   Al usar un antecedente del catálogo, identificá el caso y la pieza
   correspondiente, sea la consigna, el informe del equipo o la devolución.
   Aplicá los requisitos de la consigna vigente.
3. Revisá las secciones afectadas y las decisiones aceptadas antes de proponer
   un cambio. Si la propuesta entra en conflicto con una decisión previa,
   indicá cuál debe revisarse y por qué.

## Diseñar y justificar

- Vinculá cada decisión significativa con el requisito, la restricción o
  el atributo de calidad que la motiva. Para los atributos que guían el
  diseño, describí el escenario, las condiciones de operación y la respuesta
  observable que esperás del sistema.
  - Cuantificá cuando el valor haga falta para dimensionar la solución, elegir
    entre alternativas o verificar el nivel de servicio. Usá el volumen anual de
    consultas para estimar la demanda y el pico de concurrencia para dimensionar
    el video según la [carga de referencia acordada](requisitos-de-producto.md#carga-de-referencia-y-recuperación).
    Si la continuidad de una consulta depende de cuánto dura el corte, definí
    el máximo tolerable. Indicá la fuente de cada cifra o marcala como supuesto.
    Si un valor necesario queda por definir, registralo como pregunta abierta.
  - Priorizá un criterio cualitativo cuando el resultado esperado se pueda
    comprobar directamente. Por ejemplo, si se reintenta guardar una observación
    clínica, verificá que quede registrada una sola vez. Dejá el ajuste del
    *jitter* del reintento para la implementación y fijá un valor en el diseño
    solo si afecta el nivel de servicio que se quiere verificar.
- Compará alternativas viables según los requisitos, los atributos de calidad,
  la carga, las restricciones y los modos de falla del caso. Identificá las
  dependencias y condiciones operativas necesarias para cumplir los requisitos.
  Describí los flujos críticos de punta a punta, incluidas las fallas que afectan
  el nivel de servicio requerido, y explicá cómo se verificaría la opción
  elegida en una implementación futura.
- Registrá las decisiones que afectan varias secciones en archivos
  individuales en `decisiones/propuesta/` o `decisiones/aceptado/`: la carpeta
  determina el estado. Incluí contexto, alternativas, elección, justificación,
  consecuencias y verificación. Cuando el equipo acepte una propuesta, movela
  a `aceptado/` y actualizá sus enlaces entrantes y salientes, incluidos los
  del informe. Enlazá las decisiones desde las secciones correspondientes.

## Editar y revisar el informe

- Editá el informe en `latex/secciones/` y las referencias en
  `latex/bibliografia.bib`. Mantené una sección principal por archivo.
  Definí el orden en `latex/informe.tex` y sincronizá `indice.md` cuando
  cambien el orden, los títulos o las rutas. Consultá `informe/` para
  cotejar los borradores previos durante la revisión de P0-05.
- Coordiná los cambios a archivos compartidos y usá los mismos términos
  en el texto, las decisiones y los diagramas.
- Guardá las figuras en `recursos/` y usá enlaces relativos. Cuando la
  consigna requiera varias vistas, indicá qué explica cada una y mantené
  coherentes sus diagramas y descripciones.
- Antes de cerrar un cambio, verificá que los requisitos, las decisiones,
  las secciones y los diagramas afectados coincidan. Dejá visibles los
  supuestos y las preguntas abiertas en el archivo correspondiente.
