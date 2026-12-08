# Plan de trabajo para el final de Telemedicina

Esta guía organiza el reparto de tareas y la revisión del
informe. La [consigna](consigna.md) define la entrega, los
[requisitos de producto](requisitos-de-producto.md) reúnen el alcance y los
supuestos vigentes, y el [índice del informe](indice.md) enlaza las secciones
y las decisiones de arquitectura. Registrá los acuerdos en esos documentos
según las [reglas del trabajo final](AGENTS.md).

## Reparto de temas de arquitectura

Asignar una persona por bloque. Los temas de abajo sirven como punto de
partida para el reparto. Consultar el estado de cada decisión en
[Arquitectura candidata](informe/arquitectura.md#decisiones-relacionadas).

| Bloque | Responsable |
|---|---|
| Infraestructura y estructura | Pablo |
| Videollamadas | Mateo |
| Seguridad | Manuel |
| Datos clínicos e integraciones | Lucas |
| Integración y envío del informe | Por asignar |

### Infraestructura y estructura

- [Plataforma de infraestructura](decisiones/propuesta/plataforma-de-infraestructura.md).
  Ratificar el uso de colocation nacional para el núcleo clínico y la
  capacidad habitual de video. Revisar el umbral de activación del desborde
  en Argentina, limitado a IaaS si se usa nube pública, y el tiempo de espera
  admisible al agotarse la capacidad.
- [Descomposición del sistema](decisiones/propuesta/descomposicion-del-sistema.md).
  Confirmar los límites entre núcleo clínico y medios, los componentes que
  se despliegan por separado y cómo intercambian eventos y datos.
- [Despliegue geográfico y continuidad](decisiones/propuesta/despliegue-geografico-y-continuidad.md).
  Revisar el despliegue en los sitios acordados, los nodos regionales y la
  ubicación del testigo de quórum.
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
  compatibilidad de clientes y tratamiento de metadatos.
- [Custodia de claves y firma de recetas](decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md).
  Confirmar dónde se protegen las claves de plataforma, cómo firma el
  profesional y qué pasa si falla un certificador. Verificar las
  contingencias admisibles por jurisdicción.

### Datos clínicos e integraciones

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
