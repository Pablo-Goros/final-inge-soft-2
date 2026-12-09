# Listado de revisión del informe final

Revisión consolidada de tres evaluaciones. Las casillas reflejan el estado inicial del listado. Marcá un ítem con `[x]` cuando el cambio esté verificado. Si el equipo lo descarta o lo posterga, dejá el motivo junto al ítem. Usá el identificador para referenciarlo en commits o discusiones.

La fuente canónica del informe es [LaTeX](latex/informe.tex). El [índice de trabajo](indice.md) apunta a sus secciones. Las observaciones sobre ambos formatos corresponden al momento de la revisión.

## P0 — Bloqueantes de entrega

- [x] **P0-01** Incorporar en LaTeX la [introducción](informe/introduccion.md) y la [conclusión](informe/conclusion.md), que ya tienen texto en Markdown.
- [ ] **P0-02** Configurar `\encargosfalse` en `latex/informe.tex` y resolver las seis marcas `\pendiente` detectadas en la revisión. La carátula también se comprueba en P0-03.
- [ ] **P0-03** Completar la carátula con el apellido de Manuel, los legajos de Manuel, Mateo y Pablo, y la fecha de entrega confirmada. **Avance:** la carátula de LaTeX ya incluye los nombres completos y los legajos de todo el equipo. Falta la fecha exacta de entrega.
- [ ] **P0-04** Unificar la tecnología elegida para objetos como Ceph RGW. Revisar `puntos-criticos.md`, `arquitectura.tex`, `contenedores-c4.md`, `identidad-y-control-de-acceso.md` y `orquestacion-y-despliegue.md`. Volver a generar `c4-contenedores-nucleo.png` y `vista-fisica-nucleo.png`.
- [ ] **P0-05** Definir una fuente canónica para el informe. Alinear el orden de secciones de la versión de entrega con `tp/indice.md` y resolver la divergencia entre LaTeX y Markdown. **Avance:** LaTeX es la fuente canónica y el índice sigue el orden de compilación. Queda cotejar los borradores Markdown, integrar en LaTeX el contenido vigente que falte y actualizar las referencias a los borradores que se retiren.

## P1 — Coherencia técnica

- [ ] **P1-01** Documentar RTO y RPO por plano y el máximo tolerable de indisponibilidad de escrituras clínicas. Explicitar y justificar desde el negocio la prioridad de consistencia sobre disponibilidad (CP sobre AP) cuando falta la copia remota, incluido el impacto sobre la prescripción.
- [ ] **P1-02** Revisar la base y el umbral de activación del desborde. El 70 % de 200 equivale a 140 salas y cae por debajo del pico de referencia de 167 citado por la revisión. Alinear el disparador con el carácter opcional del desborde y con la reserva de recuperación.
- [ ] **P1-03** Documentar el RPO de admisión con `synchronous_commit=local`. Precisar qué transiciones pueden perderse al caer el sitio primario y qué operaciones confirmadas cubre la garantía clínica.
- [ ] **P1-04** Describir las escrituras de auditoría y del *outbox* en la validación de farmacia. Definir cuándo se puede responder si falta la copia remota o el quórum requerido.
- [ ] **P1-05** Unificar el objetivo de validación en farmacia y el escenario de medición. La revisión encontró valores de p95 de 1 y 2 segundos.
- [ ] **P1-06** Unificar el bitrate de referencia de video (2 frente a 2,5 Mbps por sentido) y revisar el margen del umbral de entrada al nivel 0, actualmente de 2 Mbps o más.
- [ ] **P1-07** Alinear los tiempos de detección de pérdida de RTP (1, 2 y 10 segundos en distintos pasajes). Distinguir los disparadores que correspondan a fallas diferentes.
- [ ] **P1-08** Desglosar el presupuesto de latencia boca a oído de 150 ms por sentido para una ruta de desborde con 80 ms de RTT.
- [ ] **P1-09** Documentar la verificación de SFrame, MLS y mediasoup, y la condición para reabrir la alternativa P2P con TURN si falla la compatibilidad de extremo a extremo.
- [ ] **P1-10** Cuantificar la vista física con cantidad de hosts, ancho de banda por sitio y capacidad útil de Ceph (aproximadamente 315 TB según la estimación citada). Revisar que el inventario identifique HSM, OpenBao y Ceph, y explicar la asimetría de OpenBao entre sitios.
- [ ] **P1-11** Corregir la recuperación ante la caída de un *worker* de mediasoup para describir la creación de nuevos transportes. Precisar el corte que sufren las salas alojadas en un borde que cae.

## P2 — Justificación y cobertura

- [ ] **P2-01** Resolver el estado de las propuestas. La revisión encontró votos vacíos en 12 de 15 decisiones. Mover las que apruebe el equipo a `aceptado/`, actualizar sus enlaces y alinear la redacción del informe con el estado real de cada decisión.
- [ ] **P2-02** Cerrar la elección entre JDK 21 y 25, precisar los frameworks y justificar la convivencia de Java y Node.js.
- [ ] **P2-03** Alinear la redacción sobre *simulcast* con la elección del flujo por emisor. Identificar qué queda por comprobar en pruebas.
- [ ] **P2-04** Completar el análisis de riesgos, no riesgos y *trade-offs* desde el negocio. Incluir la matriz de riesgos, el costo de sostener dos núcleos de 200 salas frente a unas 13 consultas simultáneas en promedio y la carga de operar alrededor de 20 tecnologías autogestionadas.
- [ ] **P2-05** Revisar la cobertura del marco regulatorio aplicable, incluidas las leyes 25.326 y 26.529, la receta electrónica y la firma digital. Vincular las obligaciones relevantes con decisiones de diseño.
- [ ] **P2-06** Explicitar la interpretación de «cero fluctuación» y «protección absoluta», junto con el alcance del sistema ante emergencias médicas.
- [ ] **P2-07** Completar el modelo de amenazas y documentar los volúmenes de almacenamiento que condicionan el diseño.
- [ ] **P2-08** Completar los umbrales verificables de los atributos de calidad y formular los escenarios con sus seis partes.
- [ ] **P2-09** Revisar las citas que no sustentan la afirmación a la que están asociadas. En particular, comprobar la atribución de los RTO a PR-001 y precisar el localizador de EXT-001 cuando corresponda.

## P3 — Redacción y referencias

- [ ] **P3-01** Reemplazar expresiones internas como «bloque de datos propone», «Borrador» y «propuesta» donde corresponda describir la arquitectura del informe.
- [ ] **P3-02** Pasar a prosa las tablas de dos o tres columnas cuando la presentación tabular no ayude a comparar ni consultar los datos.
- [ ] **P3-03** Corregir «unas 3,3 eventos», «quórum e aislamiento» y los saltos de línea defectuosos.
- [ ] **P3-04** Referenciar en el texto las figuras y las 12 tablas que la revisión encontró sin mención. Revisar las entradas bibliográficas sin uso `PR-006`, `PR-009` y `kruchten1995`.
- [ ] **P3-05** Resolver la duplicación de las fuentes de la vista física en `recursos/` y unificar «Testigo independiente» y «Sitio candidato» según la decisión vigente.
