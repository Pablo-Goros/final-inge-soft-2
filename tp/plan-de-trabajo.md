# Plan de trabajo para el final de Telemedicina

El equipo define primero los criterios comunes y reparte las decisiones de
arquitectura. El martes cierra las decisiones y arma una versión completa
del informe. El miércoles la revisa y la envía. La [consigna](consigna.md)
define el alcance de la entrega y el [índice del informe](indice.md)
ordena las secciones que hay que preparar.

## Cronograma

Todas las fechas corresponden a diciembre de 2026 y los horarios son de
Argentina.

| Momento | Resultado esperado |
|---|---|
| **Lunes 7 · reunión** | Acordar los cuatro criterios comunes, repartir los bloques de decisiones y asignar quién redacta cada sección, quién prepara los diagramas y quién integra el informe. |
| **Martes 8 · 13:00** | Cerrar las decisiones de arquitectura y registrar su justificación, sus supuestos y sus consecuencias. Se puede adelantar la redacción de lo que ya esté acordado. |
| **Martes 8 · 23:59** | Tener una primera versión completa del informe con los diagramas, los flujos críticos, los riesgos y las referencias. |
| **Miércoles 9 · durante el día** | Hacer una revisión cruzada. Cada integrante revisa un bloque escrito por otra persona y comprueba que las decisiones, los diagramas y los escenarios de falla coincidan. |
| **Miércoles 9 · 21:00** | Hora interna sugerida para exportar, revisar y enviar el PDF. |
| **Miércoles 9 · 23:59** | Límite de entrega por correo electrónico. |
| **Jueves 10 · 19:00** | Defensa oral. Antes de la defensa, ensayar la explicación de las decisiones más difíciles de justificar. |

## Cuatro acuerdos para la reunión

Registrar lo que acuerde el equipo en [Supuestos](informe/supuestos.md) y
trasladar los objetivos medibles a
[Atributos de calidad](informe/atributos-de-calidad.md). Distinguir en ambos
casos los requisitos de la consigna de los supuestos del equipo.

1. **Alcance.** Definir qué tipos de consulta y participantes cubre la
   plataforma, qué respuesta ofrece ante una emergencia o una desconexión
   total y qué integraciones externas podemos dar por disponibles.
2. **Carga de referencia.** Acordar demanda habitual y pico, distribución
   geográfica y uso de estudios, recetas y video. El equipo debe resolver
   la diferencia entre las 200 consultas simultáneas del pico epidémico
   que [propone Pablo](#decisiones-de-carga-de-referencia-de-pablo) y las
   10.000 del supuesto de la
   [propuesta de infraestructura](decisiones/propuesta/plataforma-de-infraestructura.md).
3. **Objetivos de servicio.** Fijar condiciones de red y falla bajo las
   que se evalúa el sistema. Acordar cómo medir «cero fluctuación»,
   validación de recetas «al instante» y continuidad, incluidos los
   tiempos de recuperación y la pérdida de datos tolerable por operación.
4. **Límites de seguridad y cumplimiento.** Acordar qué datos deben quedar
   protegidos, frente a qué actores y qué riesgos residuales acepta el
   equipo. Identificar qué se debe verificar para decidir sobre respaldo
   telefónico, desborde fuera del país y contingencias de firma.

### Decisiones de alcance de Pablo

Estas son mis decisiones de alcance para discutir con el grupo. Quedan
pendientes de acuerdo por el equipo.

1. **Participantes.** Una conexión para el paciente y una para el médico.
   Un acompañante presencial puede compartir el dispositivo del paciente.
2. **Atención bajo demanda.** Los pacientes solicitan atención y esperan
   en una cola por orden de llegada. El primer médico disponible en
   aceptar toma al paciente que más tiempo lleva esperando. El servidor
   confirma una sola asignación si dos médicos aceptan a la vez. El flujo
   se centra en disponibilidad y asignación, sin gestión de turnos.
3. **Reconexión.** Conservar el lugar en la cola o permitir retomar la misma
   consulta durante un plazo a definir. Distinguir operaciones confirmadas
   de pendientes para evitar repetir acciones como la emisión de una receta.
4. **Historia clínica.** Limitarla a los datos generados en las teleconsultas
   de la plataforma. El alcance propuesto no depende de acceder a historias
   clínicas de hospitales u otros prestadores.
5. **Firma digital.(a confirmar)** El médico autoriza la firma mediante un prestador
   externo. Verificar que el prestador admita la integración necesaria.
6. **Farmacias.** Validar recetas en un portal propio con cuentas para el
   personal autorizado. Así cada farmacia puede validar sin integrar su software.
7. **Estudios (pendiente).** Una opción es que el paciente adjunte archivos
   antes de entrar a la cola o mientras espera. También se evaluará que la
   plataforma obtenga los estudios de sus fuentes. Ver el punto 5 de
   [carga de referencia](#decisiones-de-carga-de-referencia-de-pablo).

### Decisiones de carga de referencia de Pablo

Posturas de Pablo para discutir con el grupo, pendientes de acuerdo por
el equipo.

1. **Demanda habitual y pico.** Usar 700.000 consultas completadas al año
   como supuesto de adopción inicial nacional. Se reduce la estimación
   inicial dado que el volumen anual publicado por IOMA mide solicitudes.
   Adoptar 200 consultas activas simultáneas en el pico epidémico. La
   referencia es el máximo de 5.000 consultas diarias informado por
   Llamando al Doctor durante la segunda ola. Si el 20 % se inicia en la
   hora más cargada, con una media de 10 minutos se estiman unas 167 salas
   activas y se redondea a 200. El 20 % es un supuesto de trabajo.
   [Referencias de demanda](referencias-de-carga.md#1-demanda-habitual-y-pico).
2. **Duración y simultaneidad.** Usar 10 minutos de duración media por
   consulta, en línea con los estudios de atención aguda por video. Calcular
   por separado las consultas activas y los pacientes en espera. Quedan
   pendientes el perfil horario de llegadas y la dotación médica por franja.
   [Referencias de duración](referencias-de-carga.md#2-duración-simultaneidad-y-cola).
3. **Distribución geográfica.** Usar dos sitios nacionales, AMBA y
   Córdoba, con operadores independientes y video activo en ambos.
   Dimensionar la reserva nacional para recuperar hasta 200 consultas
   activas si cae uno de los sitios. Agregar nodos regionales que
   reenvíen medios cifrados donde la calidad de las rutas o la demanda
   regional lo justifiquen. Quedan por acordar los umbrales de calidad
   y el tiempo de reconexión.
4. **Video.** Adaptar cada sentido por separado. Si se degrada la subida
   de uno de los participantes, reducir la calidad de la imagen que
   envía y sostener la del otro mientras su enlace lo permita. Priorizar
   el audio ante congestión. Queda por confirmar Full HD como perfil
   nominal y por acordar cómo medir «cero fluctuación» en las condiciones
   de red cubiertas.
5. **Estudios (pendiente).** Pablo pidió revisar el origen de los estudios.
   Queda por elegir entre la carga opcional por el paciente y la obtención
   por la plataforma. El origen determina quién transfiere los archivos,
   cuándo pueden estar disponibles y de qué sistemas depende el acceso.
   Quedan pendientes el perfil de carga, los formatos y tamaños, la
   conservación y la visualización en alta resolución durante el video.
6. **Recetas.** Suponer que el 60 % de las consultas emite receta y que se
   firma un documento por consulta que prescribe. La proporción aproxima
   lo observado en dos muestras de telemedicina. Con 200 salas ocupadas y
   10 minutos de duración media, equivale a unas 12 firmas por minuto
   en régimen sostenido. Queda pendiente el perfil horario de validación
   en farmacia. [Referencias de recetas](referencias-de-carga.md#6-recetas).

## Reparto de las 14 decisiones

Asignar una persona por bloque en la reunión. La plataforma ya tiene
escrita la **opción C** y queda pendiente de ratificación por el equipo.
Las demás decisiones tienen una recomendación para revisar. El estado de
cada decisión se consulta en la sección de
[arquitectura candidata](informe/arquitectura.md#decisiones-relacionadas).

| Bloque | Responsable |
|---|---|
| Infraestructura y estructura | Por asignar |
| Videollamadas | Por asignar |
| Seguridad | Por asignar |
| Datos clínicos e integraciones | Por asignar |
| Integración y envío del informe | Por asignar |

### Infraestructura y estructura

- [Plataforma de infraestructura](decisiones/propuesta/plataforma-de-infraestructura.md).
  Ratificar el uso de colocation nacional para el núcleo clínico y la
  capacidad habitual de video, con IaaS para picos. Validar el umbral de
  activación y el tiempo de espera admisible cuando se agota la capacidad.
- [Descomposición del sistema](decisiones/propuesta/descomposicion-del-sistema.md).
  Confirmar los límites entre núcleo clínico y medios, los componentes que
  se despliegan por separado y cómo intercambian eventos y datos.
- [Despliegue geográfico y continuidad](decisiones/propuesta/despliegue-geografico-y-continuidad.md).
  Elegir sitios, nodos regionales y ubicación del testigo de quórum.
  Dimensionar la reserva nacional ante la caída de un sitio y definir qué
  operaciones siguen disponibles durante la recuperación.
- [Orquestación y despliegue](decisiones/propuesta/orquestacion-y-despliegue.md).
  Elegir herramientas de operación y acordar cómo actualizar y revertir
  versiones con el menor impacto sobre las llamadas en curso.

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
  compatibilidad de clientes y tratamiento de metadatos. Definir bajo qué
  condiciones se admite capacidad de video fuera del país.
- [Custodia de claves y firma de recetas](decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md).
  Confirmar dónde se protegen las claves de plataforma, cómo firma el
  profesional y qué pasa si falla un certificador. Verificar las
  contingencias admisibles por jurisdicción.

### Datos clínicos e integraciones

- [Historia clínica](decisiones/propuesta/historia-clinica-alcance-y-persistencia.md).
  Acordar qué datos son propios y cuáles se traen de terceros, cómo se
  registran y corrigen observaciones y qué se puede leer o escribir ante
  fallas. Definir firma y retención.
- [Registro y validación de recetas](decisiones/propuesta/registro-y-validacion-de-recetas.md).
  Acordar el canal de farmacia, cómo se verifica una receta y cómo se
  evita dispensarla dos veces. Definir rechazos, reintentos y reglas por
  jurisdicción.
- [Acceso y visualización de estudios](decisiones/propuesta/acceso-y-visualizacion-de-estudios.md).
  Definir de dónde vienen los estudios, qué se copia y por cuánto tiempo,
  qué visor y almacenamiento se usan y cómo se protege el ancho de banda
  de la videollamada al abrir un estudio.

## Coordinación y cierre del informe

- **Infraestructura y video** revisan juntos la reserva nacional, el
  desborde y los tiempos de reconexión ante la caída de un sitio.
- **Video y seguridad** acuerdan el cifrado de la llamada y, si se incluye
  respaldo telefónico, el alcance de esa excepción.
- **Seguridad y datos clínicos** revisan juntos la emisión, la firma, la
  validación en farmacia y la dispensa como un flujo completo.

Cada responsable aporta el flujo principal de su bloque, el comportamiento
ante fallas, cómo se verificaría el diseño y los diagramas que correspondan
para las vistas C4 y 4+1. Al aceptar una decisión, moverla a
`decisiones/aceptado/` y actualizar sus enlaces, incluidos los de este
plan y del informe, según las [reglas del trabajo final](AGENTS.md).
