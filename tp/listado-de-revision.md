# Listado de revisión del informe final

Revisión consolidada de tres evaluaciones. Las casillas reflejan el estado inicial del listado. Marcá un ítem con `[x]` cuando el cambio esté verificado. Si el equipo lo descarta o lo posterga, dejá el motivo junto al ítem. Usá el identificador para referenciarlo en commits o discusiones.

La fuente canónica del informe es [LaTeX](latex/informe.tex). El [índice de trabajo](indice.md) apunta a sus secciones. Las observaciones sobre ambos formatos corresponden al momento de la revisión.

## P0 — Bloqueantes de entrega

- [x] **P0-01** Incorporar al informe en LaTeX la [introducción](latex/secciones/introduccion.tex) y la [conclusión](latex/secciones/conclusion.tex) de los borradores Markdown.
- [x] **P0-02** Configurar `\encargosfalse` en `latex/informe.tex` y resolver las seis marcas `\pendiente` detectadas en la revisión. La carátula también se comprueba en P0-03.
- [x] **P0-03** Verificar los nombres completos y los legajos del equipo en la carátula e incorporar la fecha de entrega confirmada, 9 de diciembre de 2026.
- [x] **P0-04** Unificar Ceph RGW como almacenamiento de objetos en el informe y las decisiones. Regenerar los diagramas del núcleo en [C4](recursos/c4-contenedores-nucleo.png) y en la [vista física](recursos/vista-fisica-nucleo.png), y verificarlos en el PDF compilado.
- [x] **P0-05** Consolidar el informe en [LaTeX](latex/informe.tex) y verificar que el [índice](indice.md) siga el orden de compilación. Se integró el contenido vigente de los borradores, se actualizaron las referencias y se archivaron los [12 borradores Markdown](borradores-del-informe/).

## P1 — Coherencia técnica

- [x] **P1-01** Documentar RTO y RPO por plano y el máximo tolerable de indisponibilidad de escrituras clínicas. Explicitar y justificar desde el negocio la prioridad de consistencia sobre disponibilidad (CP sobre AP) cuando falta la copia remota, incluido el impacto sobre la prescripción.
- [x] **P1-02** Revisar la base y el umbral de activación del desborde. El 70 % de 200 equivale a 140 salas y cae por debajo del pico de referencia de 167 citado por la revisión. Alinear el disparador con el carácter opcional del desborde y con la reserva de recuperación.
- [x] **P1-03** Documentar el RPO de admisión con `synchronous_commit=local`. Precisar qué transiciones pueden perderse al caer el sitio primario y qué operaciones confirmadas cubre la garantía clínica.
- [x] **P1-04** Describir las escrituras de auditoría y del *outbox* en la validación de farmacia. Definir cuándo se puede responder si falta la copia remota o el quórum requerido.
- [x] **P1-05** Unificar el objetivo de validación en farmacia y el escenario de medición. La revisión encontró valores de p95 de 1 y 2 segundos.
- [x] **P1-06** Unificar el bitrate de referencia de video (2 frente a 2,5 Mbps por sentido) y revisar el margen del umbral de entrada al nivel 0, actualmente de 2 Mbps o más.
- [x] **P1-07** Alinear los tiempos de detección de pérdida de RTP (1, 2 y 10 segundos en distintos pasajes). Distinguir los disparadores que correspondan a fallas diferentes.
- [x] **P1-08** Desglosar el presupuesto de latencia boca a oído de 150 ms por sentido para una ruta de desborde con 80 ms de RTT.
- [x] **P1-09** Documentar la verificación de SFrame, MLS y mediasoup, y la condición para reabrir la alternativa P2P con TURN si falla la compatibilidad de extremo a extremo.
- [x] **P1-10** Cuantificar la vista física con cantidad de hosts, ancho de banda por sitio y capacidad útil de Ceph (aproximadamente 315 TB según la estimación citada). Revisar que el inventario identifique HSM, OpenBao y Ceph, y explicar la asimetría de OpenBao entre sitios.
- [x] **P1-11** Corregir la recuperación ante la caída de un *worker* de mediasoup para describir la creación de nuevos transportes. Precisar el corte que sufren las salas alojadas en un borde que cae.

## P2 — Justificación y cobertura

- [x] **P2-01** Alinear el informe con el estado de las decisiones. El [plan de trabajo](plan-de-trabajo.md#estado-de-las-decisiones) registra los cuatro acuerdos en `aceptado/` y las 16 decisiones de la arquitectura candidata en `propuesta/`.
- [x] **P2-02** Cerrar la elección entre JDK 21 y 25, precisar los frameworks y justificar la convivencia de Java y Node.js. Base propuesta de Temurin 25, Spring Boot 4.0, Spring Modulith 2.0 y Node.js 24 LTS. Los ensayos de compatibilidad quedan documentados en la [decisión de descomposición](decisiones/propuesta/descomposicion-del-sistema.md#entornos-de-ejecución).
- [x] **P2-03** Alinear la redacción sobre *simulcast* con la elección del flujo por emisor. Identificar qué queda por comprobar en pruebas. Una codificación VP8 por emisor. El [punto crítico de video](latex/secciones/puntos-criticos.tex) fija los ensayos de adaptación, continuidad de audio y cifrado.
- [x] **P2-04** Completar el análisis de riesgos, no riesgos y *trade-offs* desde el negocio. Incluir la matriz de riesgos, el costo de sostener dos núcleos de 200 salas frente a unas 13 consultas simultáneas en promedio y la carga de operar alrededor de 20 tecnologías autogestionadas. La [sección de riesgos](latex/secciones/riesgos-no-riesgos-y-trade-offs.tex) cruza probabilidad e impacto y calcula la utilización de la reserva. Los costos requieren cotizaciones y dotación reales.
- [x] **P2-05** Revisar la cobertura del marco regulatorio aplicable, incluidas las leyes 25.326 y 26.529, la receta electrónica y la firma digital. Vincular las obligaciones relevantes con decisiones de diseño. El [marco regulatorio del informe](latex/secciones/arquitectura.tex) vincula las normas con custodia, acceso, firma e interoperabilidad. La integración y las reglas por jurisdicción quedan como condiciones de puesta en producción.
- [x] **P2-06** Explicitar la interpretación de «cero fluctuación» y «protección absoluta», junto con el alcance del sistema ante emergencias médicas. La [introducción](latex/secciones/introduccion.tex) identifica los objetivos medibles y el alcance de la derivación ante emergencias.
- [x] **P2-07** Completar el modelo de amenazas y documentar los volúmenes de almacenamiento que condicionan el diseño. Modelo de amenazas en la [arquitectura](latex/secciones/arquitectura.tex) y estimaciones por conjunto de datos en la [vista física](latex/secciones/vista-fisica.tex).
- [x] **P2-08** Completar los umbrales verificables de los atributos de calidad y formular los escenarios con sus seis partes. Los [escenarios](latex/secciones/atributos-de-calidad.tex) incluyen fuente, estímulo, entorno, artefacto, respuesta y medida. Los umbrales se documentan como objetivos de diseño para ensayos futuros.
- [x] **P2-09** Revisar las citas que no sustentan la afirmación a la que están asociadas. En particular, comprobar la atribución de los RTO a PR-001 y precisar el localizador de EXT-001 cuando corresponda. La [vista física](latex/secciones/vista-fisica.tex) atribuye los RTO y RPO al diseño. Las citas de PR-001 y EXT-001 llevan página o sección según la afirmación.

## P3 — Redacción y referencias

- [x] **P3-01** Reemplazar las expresiones internas por una descripción directa de la arquitectura candidata. Los acuerdos del equipo se identifican por su ubicación en el registro de decisiones.
- [x] **P3-02** Pasar a prosa cinco tablas explicativas. Se conservan como tablas las comparaciones de alternativas, los inventarios y las matrices de consulta.
- [x] **P3-03** Revisar la redacción de la carga de eventos y la promoción del primario. El informe expresa la tasa como unos 200 eventos por minuto y explicita el aislamiento del primario anterior. Se corrigieron el texto fuera de margen y los encabezados de tabla repetidos antes de su primera fila.
- [x] **P3-04** Referenciar todas las figuras y tablas que permanecen en el informe. Se comprobó el destino de los 64 enlaces en el PDF. El modelo 4+1 cita a Kruchten y se retiraron de la [bibliografía](latex/bibliografia.bib) las entradas sin uso `PR-006` y `PR-009`.
- [x] **P3-05** Consolidar las fuentes vigentes de la vista física en [vistas-4-mas-1.md](recursos/vistas-4-mas-1.md) y trasladar las versiones históricas al [archivo de borradores](borradores-del-informe/recursos/). La figura regenerada identifica el testigo de quórum en Gran Mendoza (Cuyo), con el establecimiento sujeto a verificación de independencia.
