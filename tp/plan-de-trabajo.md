# Plan de trabajo para el final de Telemedicina

Esta guía organiza el reparto de tareas y la revisión del
informe. La [consigna](consigna.md) define la entrega, los
[requisitos de producto](requisitos-de-producto.md) reúnen el alcance y los
supuestos vigentes, y el [índice del informe](indice.md) enlaza las secciones
y las decisiones de arquitectura. Registrá los acuerdos en esos documentos
según las [reglas del trabajo final](AGENTS.md).

## Reparto de temas de arquitectura

Asignar una persona por bloque. Los temas de abajo sirven como punto de
partida para el reparto. Consultar las decisiones [aceptadas](decisiones/aceptado/)
y las [propuestas](decisiones/propuesta/).

| Bloque | Responsable |
|---|---|
| Infraestructura y estructura | Pablo |
| Videollamadas | Mateo |
| Seguridad | Manuel |
| Datos clínicos e integraciones | Lucas |
| Integración y envío del informe | Todo el equipo |

### Estado de las decisiones

El estado de cada decisión está indicado por su carpeta. En
[aceptado](decisiones/aceptado/) están los cuatro acuerdos documentados
sobre activación del desborde, espera por saturación, plazos de drenaje y
ubicación del testigo. Las 16 decisiones de arquitectura candidata están
en [propuesta](decisiones/propuesta/).

### Infraestructura y estructura

- [Plataforma de infraestructura](decisiones/propuesta/plataforma-de-infraestructura.md).
  Revisar el despliegue propuesto en colocation nacional para el núcleo
  clínico y la capacidad habitual de video. Aplicar la
  [activación del desborde](decisiones/aceptado/activacion-del-desborde-de-medios.md)
  y el [plazo de espera aceptado](decisiones/aceptado/espera-por-saturacion-de-medios.md).
- [Descomposición del sistema](decisiones/propuesta/descomposicion-del-sistema.md).
  Confirmar los límites entre núcleo clínico y medios, los componentes que
  se despliegan por separado y cómo intercambian eventos y datos.
- [Despliegue geográfico y continuidad](decisiones/propuesta/despliegue-geografico-y-continuidad.md).
  Revisar el despliegue en los sitios acordados, los nodos regionales y la
  [ubicación acordada para el testigo](decisiones/aceptado/ubicacion-del-testigo-de-quorum.md).
  Dimensionar la reserva nacional ante la caída de un sitio y definir qué
  operaciones siguen disponibles durante la recuperación.
- [Orquestación y despliegue](decisiones/propuesta/orquestacion-y-despliegue.md).
  Elegir herramientas de operación y acordar cómo actualizar y revertir
  versiones con el menor impacto sobre las llamadas en curso. Aplicar
  los [plazos de drenaje acordados](decisiones/aceptado/plazos-de-drenaje-de-medios.md).

- [Monitoreo y verificación operativa](decisiones/propuesta/monitoreo-y-verificacion-operativa.md).
  Confirmar las sondas por plano y las pruebas de detección de fallas.

### Videollamadas

- [Topología de transmisión de video](decisiones/propuesta/topologia-de-transmision-de-video.md).
  Resolver si se adopta un SFU con mediasoup y coturn de respaldo. Acordar
  qué dispositivos y participantes se soportan y qué hacer con clientes
  incompatibles con el cifrado por cuadro.
- [Asignación de servidores de medios](decisiones/propuesta/asignacion-de-servidores-de-medios.md).
  Definir cómo se eligen el servidor principal y el de reserva, cómo se
  admiten llamadas nuevas y cómo se reasignan las salas ante una falla.
- [Balanceo de señalización](decisiones/propuesta/balanceo-de-senalizacion.md).
  Acordar cómo se distribuyen las conexiones, a qué sitio queda asociada
  cada sala y cómo se recupera su estado si cae un nodo o un sitio.
- [Adaptación a conectividad limitada](decisiones/propuesta/adaptacion-a-conectividad-limitada.md).
  Fijar cuándo bajar la calidad, pasar a audio, reconectar o pausar.
  Resolver si habrá respaldo telefónico y qué operaciones clínicas se
  pueden dejar pendientes para reenviar.

### Seguridad

- [Identidad y control de acceso](decisiones/propuesta/identidad-y-control-de-acceso.md).
  Definir altas, credenciales, permisos por consulta, verificación de
  profesionales y farmacias, acceso de emergencia y auditoría.
- [Protección del tráfico](decisiones/propuesta/proteccion-del-trafico.md).
  Acordar cifrado de medios y conexiones internas, gestión de claves,
  compatibilidad de clientes y tratamiento de metadatos.
- [Custodia de claves y firma de recetas](decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md).
  Confirmar dónde se protegen las claves de plataforma, cómo firma el
  profesional y qué pasa si falla un certificador. Verificar las
  contingencias admisibles por jurisdicción.

### Datos clínicos e integraciones

- [Admisión y recuperación de consultas](decisiones/propuesta/admision-y-recuperacion-de-consultas.md).
  Revisar la asignación única, la recuperación y el alcance de la
  persistencia de admisión.

- [Historia clínica](decisiones/propuesta/historia-clinica-alcance-y-persistencia.md).
  Definir cómo se registran y corrigen observaciones de las teleconsultas
  propias y qué se puede leer o escribir ante fallas. Revisar firma y retención.
- [Registro y validación de recetas](decisiones/propuesta/registro-y-validacion-de-recetas.md).
  Revisar cómo se verifica la firma en el portal propio y cómo se manejan
  rechazos y reintentos. La farmacia realiza y registra la dispensa según
  los [requisitos de producto](requisitos-de-producto.md#3-validación-en-farmacias).
- [Acceso y visualización de estudios](decisiones/propuesta/acceso-y-visualizacion-de-estudios.md).
  Definir de dónde vienen los estudios, qué se copia y por cuánto tiempo,
  qué visor y almacenamiento se usan y cómo se protege el ancho de banda
  de la videollamada al abrir un estudio.

## Reparto del informe

Cada sección del informe tiene un editor que unifica la redacción. Los
responsables de bloque escriben su parte y el editor la integra con una
sola voz. La carátula, el índice, la bibliografía, la revisión final y el
PDF quedan a cargo de todo el equipo.

| Persona | Contenido propio | Diagramas | Edita |
|---|---|---|---|
| Pablo | Estructura en Arquitectura candidata; punto crítico «Despliegue con consultas activas» | Secuencia de su punto crítico | [Arquitectura candidata](latex/secciones/arquitectura.tex) y [Vista física](latex/secciones/vista-fisica.tex) |
| Mateo | Medios en Arquitectura candidata; punto crítico «Transporte de video y adaptación de la llamada» | C4 de contexto, contenedores y componentes; plantilla común de diagramas; secuencia de su punto crítico | [Funcionalidad requerida](latex/secciones/funcionalidad.tex), con las funciones ordenadas por importancia |
| Manuel | Identidad y auditoría en Arquitectura candidata; puntos críticos «Validación de firma en farmacias» y «Caída del prestador de firma digital» | Vistas lógica, de desarrollo y física de 4+1; aprobación de las secuencias de todos, que forman las vistas de procesos y escenarios; secuencias de sus puntos críticos | [Atributos de calidad](latex/secciones/atributos-de-calidad.tex) |
| Lucas | Historia clínica, recetas y estudios en Arquitectura candidata; puntos críticos «Atención bajo demanda y reconexión», «Falla del control de salas», «Escrituras clínicas durante la caída de un sitio» y «Estudios durante la consulta» | Secuencias y estados de sus puntos críticos | [Supuestos](latex/secciones/supuestos.tex) y [Riesgos, no riesgos y trade-offs](latex/secciones/riesgos-no-riesgos-y-trade-offs.tex) |

### Formato común

- Cada componente de Arquitectura candidata detalla la implementación
  elegida, las opciones analizadas, las razones de la elección, las
  debilidades, los atributos de calidad que resuelve y las referencias.
- Cada punto crítico detalla el problema, la solución, el diagrama UML,
  el comportamiento ante fallas y la justificación.
- Los diagramas usan la plantilla de Mateo: misma herramienta, mismo estilo
  y los nombres de componentes y estados definidos en las propuestas.
- La vista física se dibuja una sola vez, en la vista física de 4+1.
  Pablo le pasa a Manuel los servidores, protocolos y zonas.
- Cada persona le pasa a Lucas de tres a cinco supuestos y riesgos de su
  bloque.

### Cronograma

| Momento | Tarea |
|---|---|
| 8/12, primero | Mateo publica la plantilla de diagramas con los nombres de componentes |
| 8/12, noche | Cada persona sube su contenido, sus secuencias y sus supuestos y riesgos |
| 9/12, 13 h | Mateo y Manuel cruzan C4 con las vistas lógica y de desarrollo; Manuel aprueba las secuencias |
| 9/12, 15 h | Los editores cierran sus secciones |
| 9/12, 20 h | Revisión final de todo el equipo y armado del PDF |
| 9/12, antes de las 24 h | Envío por correo |

## Coordinación y cierre del informe

- **Infraestructura y video** revisan juntos la reserva nacional, el
  desborde y los tiempos de reconexión ante la caída de un sitio.
- **Video y seguridad** acuerdan el cifrado de la llamada y, si se incluye
  respaldo telefónico, el alcance de esa excepción.
- **Seguridad y datos clínicos** revisan juntos la emisión, la firma, la
  verificación en el portal como un flujo completo.

Cada responsable aporta el flujo principal de su bloque, el comportamiento
ante fallas, cómo se verificaría el diseño y los diagramas que correspondan
para las vistas C4 y 4+1. Al aceptar una decisión, moverla a
`decisiones/aceptado/` y actualizar sus enlaces, incluidos los de este
plan y del informe, según las [reglas del trabajo final](AGENTS.md).
