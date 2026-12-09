# Arquitectura candidata

El sistema incluye la atención bajo demanda, los medios de la consulta,
la historia clínica de las teleconsultas propias y el portal de
validación de firmas. El personal autorizado de una farmacia adherida
consulta el portal. La farmacia realiza y registra la dispensa.
[Requisitos de producto](../requisitos-de-producto.md) · PR-001, p. 2.

[Figura de contexto C4](../recursos/contexto-c4.md) · [Figura de contenedores C4](../recursos/contenedores-c4.md).

## Estructura candidata

El **plano de medios** gestiona la señalización y la transmisión de audio
y video. El **núcleo clínico** agrupa módulos de atención, historia
clínica, recetas y acceso a estudios. Se ejecuta en unidades separadas
por función, con permisos y acceso de red acordes a cada una. El cliente
mantiene la llamada y las operaciones clínicas por canales independientes.
Una falla o un despliegue del núcleo puede interrumpir una operación
clínica sin reiniciar el proceso que sostiene la llamada. Los módulos
pueden conservar las transacciones locales para coordinar las escrituras
del núcleo y su auditoría.

Una aplicación que también contiene la señalización comparte el ciclo
de vida con las llamadas. Separar cada módulo clínico en un microservicio
da mayor independencia, con el costo de coordinar operaciones y fallas
entre servicios. La opción modular con unidades aisladas limita los
despliegues que afectan a cada función y concentra los efectos de una
falla de módulo dentro de su unidad de ejecución. Un único proceso
clínico simplificaría el despliegue, pero compartiría CPU, conexiones y
permisos con las solicitudes del portal de farmacias. El rol de
validación se aísla en una zona de ingreso con credenciales acotadas a
recetas y una capacidad propia para que una ráfaga de validaciones no
agote los recursos de la API clínica. El costo es operar varias
unidades y comprobar sus fronteras de red, permisos y dependencias.
En preproducción se debe ensayar el reinicio de la API clínica con
200 consultas activas y medir cierres y congelamientos respecto de una
línea de base, además de comprobar la denegación de accesos entre zonas.
[Propuesta de descomposición](../decisiones/propuesta/descomposicion-del-sistema.md) · PR-001, p. 2 · EXT-001, secciones «Estilos Arquitectónicos» y «Microservicios» · PR-005, devolución del informe Clases Virtuales.

### Límites de ejecución y de datos

| Decisión del borrador | Alternativa y criterio de elección | Consecuencia que se verifica |
|---|---|---|
| Un código base y un pipeline para los roles clínicos | Repositorios y versiones independientes permitirían a cada rol evolucionar solo. Los roles actuales necesitan contratos y cambios de esquema coordinados. Un pipeline común simplifica esa coordinación y puede generar imágenes reducidas para los roles expuestos o privilegiados. | Se comprueba que la imagen de farmacia incluya solo los módulos necesarios y que una versión del núcleo pueda convivir con la anterior durante el despliegue. |
| `api-clinica` reúne atención, historia, recetas y metadatos de estudios | Una API por dominio aislaría la carga, pero cruzar servicios en cada cambio de estado complicaría guardar la operación, la deduplicación y la auditoría juntas. El proceso compartido conserva esa transacción. | Una dependencia lenta puede ocupar recursos de otros módulos. Se aíslan los pools de las integraciones y se prueba el efecto de un prestador lento sobre el guardado y la llamada. |
| PostgreSQL compartido con esquemas y roles por módulo | Una base por módulo aislaría más el almacenamiento y agregaría replicación, respaldo y coordinación de escrituras. Un esquema y un usuario comunes simplificarían el acceso a costa de permisos demasiado amplios. La propuesta conserva transacciones locales y limita los privilegios por módulo. | Se comprueba que el rol de validación invoque solo las funciones de recetas autorizadas, que no pueda leer la historia clínica y que una restauración conserve las restricciones. |
| Rol de validación separado de emisión y custodia | Incorporar el portal al proceso clínico permitiría compartir conexiones, credenciales y despliegue. Separarlo protege la atención frente a ráfagas de uso del mostrador y limita los efectos de una falla al interpretar un PDF. | Se ensaya concurrencia del portal con la atención clínica y se prueba desde su zona que el historial y el HSM no sean accesibles. |
| Operaciones de plataforma con acceso a HSM en un rol acotado | Dar acceso al HSM a toda la API simplificaría el llamado, pero ampliaría el conjunto de procesos capaces de usar claves. Se reserva ese permiso para operaciones autorizadas y se vincula cada pedido a su propósito. | Un problema del rol o del HSM puede demorar la tarea de firma. El firmador del médico y su contingencia siguen sujetos a la integración externa propuesta. |
| Señalización separada del orquestador y de los SFU | Un único proceso podría aceptar conexiones, decidir destinos y enviar medios. Reiniciarlo o saturarlo afectaría toda la sala. La señalización intercambia mensajes, el orquestador confirma la asignación y el SFU reenvía el contenido cifrado. | Se prueba que la caída de la señalización conserve medios sanos y que dos solicitudes concurrentes no autoricen destinos distintos. |
| Cliente de consulta con canales independientes para clínica y medios | Transportar observaciones y estudios por el camino de la llamada acoplaría descargas y fallas al servicio de medios. Se mantienen HTTPS para operaciones clínicas y WebRTC para audio y video. | Ambos canales compiten por la conexión del usuario. Se ensaya la prioridad de medios mientras se abre un estudio y durante un reintento clínico. |

[Descomposición](../decisiones/propuesta/descomposicion-del-sistema.md) · [Protección de claves](../decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md) · EXT-001, secciones «Microservicios» y «Bases de Datos».

### Comunicación entre componentes

Los mensajes efímeros de señalización usan NATS autooperado. Para el
trabajo que requiere reintento, el núcleo escribe una entrada de
*outbox* en la misma transacción que cambia el dato clínico. Un
publicador separado la envía a JetStream y los consumidores
deduplican por identificador. En mensajes de integración circulan
referencias opacas y cada consumidor autorizado obtiene los datos por
su canal.

Usar solo NATS Core simplificaría la entrega inmediata, pero un
consumidor desconectado perdería las notificaciones que necesita
procesar después. RabbitMQ con colas de quórum es viable para el
trabajo durable. Se prefiere NATS con JetStream porque reúne los
mensajes efímeros y la reentrega durable en una plataforma
autooperada, con cuentas que aíslan medios de datos clínicos. Esto
acota la operación frente a combinar un broker durable con otro
canal de señalización. La decisión se apoya en las garantías de
entrega y el aislamiento, ya que la estimación de unas 3,3
eventos de negocio por segundo en régimen sostenido no exige
elegir por volumen.

Publicar al broker dentro de la operación clínica introduciría dos
confirmaciones independientes. El *outbox* permite confirmar el
dato y el evento juntos en PostgreSQL. Si el broker cae, se
acumula trabajo y el publicador puede repetir envíos. Los
consumidores usan el identificador de evento para evitar repetir
efectos. La prueba corta JetStream tras confirmar una escritura y
comprueba que, al reponerlo, se recuperen los eventos pendientes y
cada consumidor produzca un solo efecto por evento. El espejo
asíncrono puede quedar atrasado, de modo que la asignación de salas
requiere su propio registro con quórum.
[Propuesta de descomposición](../decisiones/propuesta/descomposicion-del-sistema.md) · EXT-001, «Estilos Arquitectónicos» · [NATS, Core y JetStream](https://docs.nats.io/concepts/jetstream).

| Decisión complementaria | Justificación frente a la alternativa | Consecuencia que se verifica |
|---|---|---|
| Publicador separado y reentrega idempotente | Un proceso único que guarda y envía tendría que esperar al broker o perder el evento ante una respuesta fallida. Separar el envío permite reintentar después de confirmar. Descartar todo duplicado en el broker sería insuficiente si el consumidor ejecuta la acción y pierde su acuse. | Se corta el publicador tras publicar y el consumidor tras guardar su efecto. Al reanudar, cada identificador debe producir un solo efecto de negocio. |
| Mensajes con referencias opacas | Incluir el dato clínico en los eventos evitaría una lectura al consumidor, pero lo replicaría en streams, respaldos y nodos de borde. El consumidor autorizado obtiene el dato por un canal controlado. | Se agrega una lectura y su posible falla. Se verifica que los streams queden libres de texto clínico y que una cuenta de medios no pueda resolver referencias de salud. |
| Cuentas NATS por zona y enlaces de borde limitados a medios | Un espacio de mensajes único simplificaría las suscripciones, pero un nodo de borde podría recibir eventos ajenos a sus funciones. Los permisos por cuenta y las exportaciones explícitas recortan ese acceso. | Se deben versionar los permisos y probar publicaciones y suscripciones prohibidas desde un nodo real de borde. |
| Persistencia de eventos separada de la autoridad de salas | Un espejo JetStream permite recuperar eventos ya replicados y puede estar atrasado. Si se usara para decidir destinos, dos generaciones podrían competir durante una partición. La asignación usa operaciones atómicas en etcd de medios. | Se compara la revisión antes de cambiar un destino y se prueba que una copia atrasada no autorice otra asignación. |
| Escenario de 3,3 eventos de negocio por segundo | La estimación divide 200 salas sostenidas por 10 minutos de consulta y supone 10 eventos por consulta. Sirve para comparar el esfuerzo de operar un broker con el volumen de negocio. | Es una media ilustrativa. Se miden aparte las ráfagas de reconexión, los avisos de salud y las redeliveries tras una caída. |

[Asignación de servidores de medios](../decisiones/propuesta/asignacion-de-servidores-de-medios.md) · [Descomposición del sistema y supuestos de volumen](../decisiones/propuesta/descomposicion-del-sistema.md#subsección-broker).

### Identidad, autorización y auditoría

La propuesta de seguridad separa probar la identidad de una persona
de decidir qué puede hacer en una consulta o farmacia. Sus opciones
siguen sujetas a validar las integraciones de alta, matrícula y
habilitación de establecimientos. El médico asignado puede leer el
historial mientras la consulta esté confirmada y abierta. El alcance
actual prescinde del acceso excepcional de emergencia fuera de ese
flujo. [Propuesta de identidad](../decisiones/propuesta/identidad-y-control-de-acceso.md#elección) · PR-001, p. 2.

| Decisión candidata | Alternativas y razón de la preferencia | Compromiso y verificación |
|---|---|---|
| Keycloak autooperado, con verificación externa en el alta y credencial local para operar | Las cuentas exclusivamente locales simplifican la integración a costa de trasladar al equipo toda la comprobación inicial de identidad. Exigir un proveedor estatal en cada inicio de sesión reutilizaría esa verificación, pero impediría nuevos ingresos durante sus caídas. El esquema híbrido aprovecha el alta verificada y conserva un camino local de autenticación. | Se operan dos caminos de alta y el IdP propio. Se corta el proveedor externo y se comprueba el ingreso de una persona ya enrolada y el estado visible de un alta todavía pendiente. |
| Roles generales y autorización local ligada a la consulta | El rol de médico es demasiado amplio para proteger la historia de un paciente concreto. Un motor de permisos remoto centralizaría la política, pero su caída o latencia afectaría cada acceso. La propuesta combina roles en Keycloak, token de consulta ligado al cliente y política evaluada en proceso. La reserva habilita el establecimiento de medios. El médico asignado puede leer el historial del paciente desde la confirmación. | Se prueban el rechazo durante la reserva, el acceso auditado tras confirmar, la revocación al cierre y el rechazo al reutilizar el token desde otro cliente. |
| WebAuthn para el personal de farmacias | Frente a TOTP, la credencial ligada al origen reduce el riesgo de phishing. mTLS por mostrador añadiría el control del equipo, con altas y renovación de certificados por establecimiento que podrían bloquear validaciones legítimas. La cuenta individual se vincula a la farmacia habilitada. | Cada usuario necesita un autenticador compatible y un camino seguro de recuperación. Se prueba que una cuenta suspendida o ajena al establecimiento pierda el permiso efectivo. |
| Auditoría *append-only* en la transacción y sellado Merkle por lotes | El registro común de actividad facilita el diagnóstico, pero puede quedar desfasado de una operación clínica confirmada. Una cadena de hashes actualizada en cada escritura serializaría cambios sobre su cabecera. El registro transaccional con sellado posterior conserva la atomicidad y desplaza el sellado fuera de la escritura clínica. | Hay una ventana entre escritura y sellado y se necesita custodiar la raíz firmada con credenciales separadas. En modo degradado, la lectura autorizada del historial propio requiere el acuse del quórum de JetStream del sitio sobreviviente antes de devolver los datos. |

Para los servicios internos se elige mTLS nativo con OpenBao PKI.
La raíz se mantiene fuera de línea y hay emisoras separadas para
servicios y dispositivos de medios. El equipo automatiza la renovación
de certificados y ensaya su expiración y revocación. Los túneles
WireGuard protegen el tráfico entre AMBA y Córdoba por rutas
independientes. mTLS autentica a los dos servicios de cada conexión.
[Propuesta de protección del tráfico](../decisiones/propuesta/proteccion-del-trafico.md#protección-entre-servicios-y-sitios).

Los clientes de la videollamada verifican la credencial del otro
dispositivo y que corresponda al paciente o al médico asignado.
Renuevan las claves de medios cuando pierden el estado criptográfico
o cambia un dispositivo o la autorización. La plataforma prescinde
de grabaciones y conserva las métricas agregadas de videollamadas durante
90 días en el despliegue inicial. Los datos imprescindibles
para investigar incidentes se guardan por separado y se borran
automáticamente a los 7 días desde la captura. Si hace falta registrar
una IP para un incidente, se captura en el ingreso de señalización de
HAProxy de forma puntual.
[Propuesta de protección del tráfico](../decisiones/propuesta/proteccion-del-trafico.md#tratamiento-de-metadatos).

| Decisión candidata | Alternativa y motivo | Costo o verificación |
|---|---|---|
| Keycloak en lugar de desarrollar un IdP | Un IdP propio daría control del protocolo y las sesiones. Keycloak permite integrar OIDC y autenticación multifactor con un producto autooperado y reduce el código de autenticación que debe mantener el equipo. | Se debe probar el alta y la baja local, el failover y el efecto de perder el proveedor de identidad sobre conexiones ya autorizadas. |
| Autenticación local con passkey preferida y TOTP alternativo | Una sola modalidad simplificaría soporte. Las passkeys ligan el acceso al origen, mientras TOTP da una alternativa a pacientes con equipos incompatibles. SMS depende de la línea telefónica y expone el acceso a una toma de control de esa línea. | El soporte alternativo exige comprobar la recuperación de cuentas y las pruebas de phishing de cada modalidad. WebAuthn obligatorio en farmacias conserva su regla propia. |
| Token ligado al cliente con DPoP y política OPA en proceso | Un token portador es simple de propagar, pero quien lo obtiene puede presentarlo. La prueba ligada a la clave del cliente reduce ese riesgo. Evaluar OPA en proceso conserva políticas versionadas sin añadir una llamada remota por acceso. | Se exige comprobar expiración, revocación y rechazo de una prueba desde otro cliente. El desafío de la señalización sobre WSS es una aplicación del diseño que debe probarse aparte de HTTP. |
| Certificados de servicio de vida acotada y mTLS dentro de la red | Confiar en la red privada facilitaría las conexiones y dejaría que un proceso con acceso a esa red imite otro servicio. mTLS autentica a los dos extremos y permite verificar sus roles. | Renovar más seguido reduce exposición y aumenta dependencia de la PKI. La vida exacta se confirma con ensayos de renovación y caída del emisor. |
| Raíz firmada en almacenamiento de auditoría con credenciales independientes | Mantener todo el historial bajo las mismas credenciales de base simplificaría su consulta, pero una intrusión podría alterar el dato y su evidencia. Usar un registro independiente para cada operación obligaría a coordinar dos escrituras. El sellado por lotes permite separar la evidencia conservando la atomicidad del registro original. | Se debe probar que el administrador de la base no pueda reescribir la raíz ya registrada. El intervalo de sellado y la auditoría degradada quedan por validar. |

[Identidad y control de acceso](../decisiones/propuesta/identidad-y-control-de-acceso.md) · [RFC 9449, DPoP](https://www.rfc-editor.org/rfc/rfc9449.html).

### Contratos con clientes y dependencias externas

| Límite elegido | Criterio frente a la alternativa | Condición o ensayo |
|---|---|---|
| Canal de espera separado de la sala de medios | Abrir una sala para cada pedido adelantaría la conexión y consumiría capacidad antes de tener médico. Se asignan medios al admitir, porque la cola puede crecer con independencia del pico de consultas activas. | Se somete a carga la espera por separado y se prueba que dos médicos no puedan confirmar el mismo pedido. |
| Mantener el vínculo de consulta y renegociar el transporte | Abrir otra consulta al cambiar de red simplificaría el estado de medios, pero separaría las operaciones clínicas de la atención que las originó. Se conserva la identidad de la consulta y se verifica el cliente y la generación de sala al retomar. | Se prueba un cambio de red dentro del plazo y un intento de retomar después del cierre por desconexión. |
| Firma externa mediante un contrato de emisión y estados pendientes | La firma embebida trasladaría custodia y soporte de credenciales al núcleo. La integración remota candidata separa la firma del acto de guardar una receta, a costa de depender de la API del prestador. | Se verifica identidad del prescriptor, recuperación del mismo pedido tras un timeout y posibilidad de seguir atendiendo si el prestador falla. |
| Portal propio para farmacias | Integrar todos los sistemas de mostrador evitaría usar un portal aparte y multiplicaría contratos de integración y credenciales. El acceso web ofrece una interfaz común para verificar la firma y auditar su resultado, mientras cada farmacia conserva su flujo de dispensa. | Se evalúa el tiempo desde la presentación de la receta hasta el resultado y se comprueba que la zona del portal solo pueda acceder a evidencia de recetas. |
| Ingesta y entrega de estudios separadas del video | Incorporar cuadros del estudio a la propia llamada reutilizaría el transporte, pero competiría con la voz y la imagen de los participantes y degradaría el detalle. Un canal propio permite controlar la descarga y limitarla durante la consulta. | Se prueba prioridad de medios al abrir un estudio. El origen, visor y persistencia se describen como propuestas del bloque de datos. |
| Llamadas externas con espera acotada y pools diferenciados | Reintentar de inmediato desde el proceso clínico es simple mientras la dependencia está sana. Si falla, los reintentos pueden ocupar las conexiones y demorar otras operaciones. La propuesta aísla los recursos y usa cortacircuitos donde el flujo permite diferir, como en firma. | Se inyectan demoras en un prestador y se comprueba que el sistema muestre el estado pendiente, sin agotar el presupuesto de otras operaciones. |

[Admisión](../decisiones/propuesta/admision-y-recuperacion-de-consultas.md) · [Registro y validación de recetas](../decisiones/propuesta/registro-y-validacion-de-recetas.md) · [Estudios](../decisiones/propuesta/acceso-y-visualizacion-de-estudios.md) · EXT-001, «Patrones a Nivel de Comunicación».

### Desarrollo y entrega

Una integración al final de etapas separadas simplificaría el
seguimiento de entregas por componente, pero recién mostraría si
funcionan juntas la admisión, la señalización y la recuperación de
una sala cuando estuvieran implementadas todas las piezas. Se
prefieren iteraciones por escenarios para comprobar primero los
riesgos que pueden cambiar la arquitectura, como una asignación doble
o un sitio que tarda en recuperar el video. Cada cambio pasa por CI
para verificar fronteras de módulos, contratos y compatibilidad de
esquemas. Antes de promoverlo se ensayan carga y fallas con datos
sintéticos. Mantener preproducción y los ensayos aumenta el trabajo
del equipo y le permite comprobar el efecto del cambio antes de
usarlo en una consulta real.
[Propuesta de despliegue](../decisiones/propuesta/orquestacion-y-despliegue.md) · EXT-001, «Attribute Driven Design» · PR-001, p. 1.

| Tecnología candidata | Comparación y criterio para elegir |
|---|---|
| Java con Spring Boot y Spring Modulith en el núcleo | Java permite usar las bibliotecas de firma y validación PAdES que evalúa el bloque de datos. Un Spring Boot modular con controles escritos por el equipo da flexibilidad, mientras Modulith permite verificar dependencias permitidas y ciclos entre módulos en CI. Su adopción agrega una dependencia que se debe comprobar con los roles aislados y el conjunto de bibliotecas de firma. |
| Node.js con TypeScript para el control de medios | Un solo entorno Java simplificaría la operación, pero con mediasoup requeriría un adaptador o cambiar el SFU. La API de Node.js da acceso directo a su control. TypeScript frente a JavaScript sin tipos añade compilación y ayuda a descubrir cambios incompatibles en los contratos. Los mensajes de red aún requieren validación al recibirlos. Se sostiene si los ensayos de clientes, carga y reconexión justifican dos entornos. |
| Java 25 LTS como recomendación para evaluar | Java 21 LTS es la referencia inicial y tiene precedentes en PR-004, p. 9. Java 25 amplía el horizonte publicado de disponibilidad de Temurin y Java 27 implica un ciclo de cambio más corto. Se elige la versión solo tras comprobar Spring Boot, Modulith y la biblioteca de PAdES juntos en la imagen OCI objetivo. |

[Propuesta de descomposición](../decisiones/propuesta/descomposicion-del-sistema.md) · [Spring Modulith, verificación](https://docs.spring.io/spring-modulith/reference/verification.html) · [mediasoup, API de control](https://mediasoup.org/documentation/v3/scalability/) · [Adoptium, soporte de Temurin](https://adoptium.net/es/support).

## Organización de las vistas

Un único diagrama mezclaría las responsabilidades del software con
servidores, redes y comportamiento temporal. Se usa 4+1 para seguir
los escenarios por vistas complementarias. C4 delimita el sistema y
los ejecutables en la vista lógica. Las secuencias se reservan para
orden, concurrencia y recuperación, que un diagrama de contenedores
por sí solo dejaría implícitos. Esta división obliga a comprobar
que los mismos componentes y decisiones tengan el mismo significado
en las figuras y el texto.

| Vista 4+1 | Qué explica en este informe |
|---|---|
| Lógica | Responsabilidades y límites mediante el contexto y los contenedores C4. Se baja a componentes donde hace falta explicar responsabilidades críticas. |
| Procesos | Interacciones, concurrencia, reintentos y recuperación en [Puntos críticos](puntos-criticos.md). |
| Desarrollo | Módulos, artefactos y tecnologías a partir de la descomposición que se confirme. |
| Física | Sitios, servidores, plataformas, protocolos y capacidad normal y ante fallas en [Vista física](vista-fisica.md). |
| Escenarios | Casos que recorren las vistas, como la pérdida de un sitio durante la consulta y la validación de una receta. |

PR-001, p. 1 · EXT-001, secciones «Estándar 4+1» y «Estándar C4».

## Decisiones relacionadas

El estado de cada decisión se determina por su carpeta. Las propuestas reúnen
las elecciones recomendadas por el debate entre rendimiento y operación frente
a seguridad y cumplimiento, pendientes de aceptación por el equipo.

### Aceptadas

- [Activación del desborde de medios](../decisiones/aceptado/activacion-del-desborde-de-medios.md)
- [Espera por saturación de medios](../decisiones/aceptado/espera-por-saturacion-de-medios.md)
- [Plazos de drenaje de medios](../decisiones/aceptado/plazos-de-drenaje-de-medios.md)
- [Ubicación del testigo de quórum](../decisiones/aceptado/ubicacion-del-testigo-de-quorum.md)

### Propuestas

Se listan en orden de dependencia.

#### Infraestructura y estructura

- [Plataforma de infraestructura](../decisiones/propuesta/plataforma-de-infraestructura.md)
- [Descomposición del sistema](../decisiones/propuesta/descomposicion-del-sistema.md)
- [Despliegue geográfico y continuidad](../decisiones/propuesta/despliegue-geografico-y-continuidad.md)
- [Orquestación y despliegue](../decisiones/propuesta/orquestacion-y-despliegue.md)
- [Monitoreo y verificación operativa](../decisiones/propuesta/monitoreo-y-verificacion-operativa.md)

#### Seguridad

- [Identidad y control de acceso](../decisiones/propuesta/identidad-y-control-de-acceso.md)
- [Custodia de claves y firma de recetas](../decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md)
- [Protección del tráfico](../decisiones/propuesta/proteccion-del-trafico.md)

#### Videollamada

- [Topología de transmisión de video](../decisiones/propuesta/topologia-de-transmision-de-video.md)
- [Admisión y recuperación de consultas](../decisiones/propuesta/admision-y-recuperacion-de-consultas.md)
- [Asignación de servidores de medios](../decisiones/propuesta/asignacion-de-servidores-de-medios.md)
- [Balanceo de la señalización](../decisiones/propuesta/balanceo-de-senalizacion.md)
- [Adaptación a conectividad limitada](../decisiones/propuesta/adaptacion-a-conectividad-limitada.md)

#### Datos clínicos, recetas y estudios

- [Historia clínica: alcance y persistencia](../decisiones/propuesta/historia-clinica-alcance-y-persistencia.md)
- [Registro y validación de recetas](../decisiones/propuesta/registro-y-validacion-de-recetas.md)
- [Acceso y visualización de estudios](../decisiones/propuesta/acceso-y-visualizacion-de-estudios.md)
