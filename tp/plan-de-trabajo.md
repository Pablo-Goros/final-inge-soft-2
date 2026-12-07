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
   geográfica y uso de estudios, recetas y video. Las 10.000 consultas
   simultáneas son el supuesto de pico de la
   [propuesta de infraestructura](decisiones/propuesta/plataforma-de-infraestructura.md).
3. **Objetivos de servicio.** Fijar condiciones de red y falla bajo las
   que se evalúa el sistema. Acordar cómo medir «cero fluctuación»,
   validación de recetas «al instante» y continuidad, incluidos los
   tiempos de recuperación y la pérdida de datos tolerable por operación.
4. **Límites de seguridad y cumplimiento.** Acordar qué datos deben quedar
   protegidos, frente a qué actores y qué riesgos residuales acepta el
   equipo. Identificar qué se debe verificar para decidir sobre respaldo
   telefónico, desborde fuera del país y contingencias de firma.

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
