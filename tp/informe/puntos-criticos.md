# Puntos críticos

## Atención bajo demanda y reconexión

Un **pedido en espera** conserva su orden de llegada mientras esté
vigente. Si dos médicos toman el mismo pedido, se confirma una sola
asignación. Una **consulta activa** vincula a un paciente y a un médico.
Cuando se interrumpe la llamada, la **reconexión** retoma esa misma
consulta durante el plazo permitido. Al vencer el plazo se registra el
cierre por desconexión. Las operaciones clínicas confirmadas se
conservan y sus reintentos deben evitar duplicarlas.
[Requisitos de producto](../requisitos-de-producto.md#alcance-acordado).

La prueba de concurrencia debe hacer competir a dos médicos por un
pedido y comprobar una sola asignación. Al simular la pérdida de
conexión, debe comprobar la retención del lugar o la recuperación de la
consulta según el estado inicial, el cierre al vencer el plazo y el
efecto único de cada operación clínica reintentada. El diseño conserva el
pedido en espera durante 2 minutos y la asignación de una consulta
confirmada durante 5 minutos desde la interrupción. Los 30 segundos del
objetivo ante caída de sitio miden el corte de medios en condiciones
cubiertas. Los plazos de retención requieren validación asistencial.

Se atienden los pedidos conectados durante la ausencia de un paciente.
Si vuelve dentro de los dos minutos, recupera su antigüedad entre los
pedidos que siguen pendientes. Una asignación ya confirmada sigue su curso.

Bloquear la cola hasta que vuelva el primer paciente ausente dejaría
médicos disponibles sin atender pedidos conectados. Enviar al
paciente al final castigaría cortes breves de acceso. Saltar el
pedido ausente conservando su marca de llegada permite avanzar y
retomar la antigüedad entre quienes siguen esperando. La consulta
activa tiene un plazo mayor porque ya vincula al médico y a la
atención iniciada. Una retención demasiado larga reduciría la
disponibilidad de ese profesional. Ambos plazos se contrastan con
las reconexiones observadas y la dotación médica.

El núcleo toma el primer pedido elegible mediante una reserva temporal
y atómica para un médico. El orquestador prepara el principal y reserva
capacidad de recuperación. La consulta se confirma después del
primer intercambio cifrado en ambos sentidos, dentro de los
30 segundos de la reserva y con el intento aún vigente. Si falla o
vence, se libera capacidad y el pedido conserva su posición. Si se
pierde la respuesta tras preparar la sala, el reintento consulta el
estado del intento y evita crear otra.

Confirmar cuando el médico acepta simplificaría los estados, pero
dejaría una consulta confirmada si falla la preparación del SFU.
Preparar antes de reclamar el turno permitiría que dos médicos
consuman capacidad para el mismo paciente. La reserva atómica y
temporal permite comprobar los medios antes de confirmar. Exige
reconciliar el turno y la sala ante un vencimiento o una respuesta
perdida. La prueba hace llegar una confirmación tardía después de
ofrecer el turno a otro médico y comprueba que solo se confirme el
intento vigente. Se ensaya una ventana inicial de 30 segundos
porque una reserva sin vencimiento retendría un médico y capacidad
de medios aunque el intento quede huérfano. Una ventana menor
liberaría antes esos recursos, con más caducidades en conexiones
válidas que deban establecer un relay. El ensayo distingue este
plazo de la retención del lugar y de la reconexión de una consulta
ya iniciada.
[Propuesta de admisión](../decisiones/propuesta/admision-y-recuperacion-de-consultas.md) · [Diagrama de secuencia](../recursos/admitir-consulta.md).

## Validación de firma en farmacias

El personal autorizado ingresa al portal para **validar la firma
digital**. La **auditoría de validación** identifica al actor, la receta,
el resultado y el momento de la operación. La **dispensa** comprende la
entrega del medicamento y su registro corresponde a la farmacia. Dos
validaciones de una receta son dos consultas al portal y por sí solas
no acreditan entregas. El portal recupera el PDF firmado que ya conserva
la plataforma mediante la CUIR y el hash leídos del QR. Si el código es
ilegible, el ingreso manual usa CUIR y DNI. El personal de farmacia pasa por
autenticación y autorización antes de consultar la receta. Quedan por
verificar qué evidencia permite responder durante una caída y qué
tiempo de respuesta se puede comprometer.

Pedir el PDF a la farmacia permitiría comprobar el ejemplar aportado,
con el costo de admitir archivos externos en la zona de ingreso.
Con el QR, la validación comprueba la versión firmada de la plataforma y
depende del registro y del almacén de documentos. El ingreso
manual cubre un QR ilegible y requiere acotar reintentos y evitar
respuestas que permitan enumerar recetas. El portal propio evita
desarrollar una integración inicial por cada sistema de farmacia y
requiere que el flujo sea usable desde el mostrador. Incorporar la
dispensa permitiría controlar transiciones en un registro central,
pero cambiaría la responsabilidad acordada y agregaría una escritura
a la validación.

La propuesta prefiere EU DSS frente a implementar la verificación
directamente sobre PDFBox y Bouncy Castle. Una biblioteca de PAdES ya
modela revisiones del documento y evidencia de firma, lo que reduce
código de verificación propio. Se acepta mantener la dependencia y
probar documentos válidos, alterados y con evidencia insuficiente.
Las reglas firmadas y versionadas permiten reconstruir qué política
produjo cada resultado. Frente a reglas dispersas en código, se
requiere un responsable que apruebe y distribuya sus cambios.
[Propuesta de registro y validación](../decisiones/propuesta/registro-y-validacion-de-recetas.md) · PR-001, p. 2.

## Transporte de video y adaptación de la llamada

P2P con TURN es viable para dos participantes y puede ahorrar tránsito
propio si ambos consiguen una ruta directa. Depende más del trayecto
entre sus accesos y da menos control sobre dónde observar y recuperar
la sesión. Se prefiere un **SFU nacional** para elegir un destino por
sala, observar cada tramo y adaptar lo que se reenvía a cada receptor.
Una MCU facilitaría combinar señales, pero la mezcla requiere procesar
contenido que el diseño protege de extremo a extremo. El SFU conserva
cifrados los cuadros, a cambio de dimensionar el ingreso y egreso de
todos los servidores que cursan llamadas.

Se propone **mediasoup** para conservar el control de la señalización,
la selección de destinos y el failover. LiveKit autoalojado reduciría
código propio con las funciones de sesión de su SDK. El costo sería
adaptar la reserva y el ingreso al modelo de ruteo del servidor.
Mediasoup deja la coordinación de la sala a cargo del equipo. Para
los casos en que ICE requiere relay se elige **coturn** frente a
implementar TURN propio. Preferir la ruta directa al SFU cuando es
viable ahorra un salto y capacidad de relay. Se ensaya la llamada con
ruta directa, UDP bloqueado y pérdida de un relay, con cifrado de
cuadro en cada ruta.
[Propuesta de topología](../decisiones/propuesta/topologia-de-transmision-de-video.md) · PR-001, p. 2 · PR-005, devolución de Clases Virtuales · [mediasoup, documentación de escalado](https://mediasoup.org/documentation/v3/scalability/).

Sostener una resolución fija cuando baja el ancho de banda arriesga
congestión y congelamientos. Reducir ambos sentidos penaliza al
participante con enlace sano. Se adapta por sentido y se prioriza el
audio para mantener la conversación. Simulcast permite al SFU elegir
capas compatibles con los metadatos visibles y agrega carga de
subida. SVC reduce los flujos independientes y exige verificar el
códec y el procesamiento con cifrado activo. La estrategia de capas
queda sujeta a pruebas por dispositivo y red. Ante pérdida total
de IP se pausa la consulta. Un respaldo telefónico podría mantener
voz, pero exigiría sacar el contenido del canal protegido de
extremo a extremo. La prueba degrada un solo enlace y mide cuánto
tiempo se sostiene el audio mientras cede la imagen afectada.
[Propuesta de adaptación](../decisiones/propuesta/adaptacion-a-conectividad-limitada.md) · [Escenarios de rendimiento](atributos-de-calidad.md#3-rendimiento).

## Falla del control de salas

Cuando falla la autoridad que confirma los turnos o el destino de
medios, la admisión de nuevas consultas se suspende. Las llamadas
sanas siguen en su nodo. Las interrumpidas tienen prioridad al
recuperarse y usan un destino cuya asignación puede comprobarse. La
asignación por cachés locales permitiría avanzar durante la falla,
con riesgo de que los participantes lleguen a destinos distintos
o de que se use capacidad reservada. Durante un ensayo de partición
se comprueba que las llamadas sanas se mantengan, que se congelen
las altas y que cada consulta recuperada tenga un único destino.

Durante la admisión, el control asigna a la sala un servidor principal
y uno de reserva. Para un principal en un núcleo, su reserva corresponde
al otro núcleo. La reserva tiene capacidad disponible y los transportes
se instancian al conmutar. Ante un corte, la señalización del sitio
sobreviviente valida el destino de reserva, ambos clientes negocian
transportes nuevos y se verifica que el contenido siga cifrado.
Elegir el destino una vez ocurrida la falla ahorraría reservarlo
por sala, pero concentraría selección y verificación de capacidad en
la ráfaga de reconexiones. Preestablecer transportes en ambos sitios
acortaría la negociación duplicando estado activo. La preasignación
sobre capacidad encendida elimina la búsqueda en plena falla y
conserva el costo de renegociar los transportes. El ensayo de pérdida
de sitio mide la recuperación de medios y prueba también una rotación
de claves en curso. Un clúster etcd de medios separado del clínico
conserva principal, reserva y generación. El orquestador cambia la
generación con dos de los tres votos, y la señalización valida esa
asignación antes de mover la sala. Con una copia asíncrona del
registro, el sitio alternativo podría leer una generación anterior.
El quórum permite confirmar un solo cambio de destino por generación
y agrega latencia a esa confirmación. Separarlo del clínico evita
supeditar el cambio de SFU a la recuperación del primario de datos.

Para los cuadros se evalúa SFrame, porque DTLS-SRTP por salto protege
el transporte, pero dejaría los medios legibles en el SFU. SFrame
conserva el contenido cifrado y deja disponibles los metadatos de
reenvío. MLS agrega acuerdo autenticado y renovación de claves del
lado cliente. Un acuerdo efímero específico para dos participantes
tendría menos piezas, pero la aplicación tendría que resolver la
autenticación, la sustitución de dispositivos y el desacuerdo al
renovar claves. La alternativa con MLS exige validar soporte en
cliente y medir el costo de reconstruir el grupo. Los clientes
autenticados reutilizan claves si prueban un estado común y vigente.
Si se perdió el estado de una rotación, abren un grupo nuevo con
claves nuevas y conservan la misma consulta. La consulta sigue en
pausa si no se puede verificar a ambos clientes. Rotar siempre
simplificaría el tratamiento de estados dudosos, pero sumaría
tiempo incluso a una reconexión ordinaria. Reusar claves sin probar
la época de ambos arriesga un estado incompatible. La prueba mide
la negociación en ambos caminos y comprueba que el SFU, la
señalización y TURN no puedan descifrar los cuadros.
[Propuesta de asignación](../decisiones/propuesta/asignacion-de-servidores-de-medios.md#modo-degradado-sin-autoridad-de-asignación) · PR-005, devolución de Clases Virtuales · [RFC 9605, SFrame](https://www.rfc-editor.org/rfc/rfc9605.html) · [RFC 9420, MLS](https://www.rfc-editor.org/rfc/rfc9420.html).

## Escrituras clínicas durante la caída de un sitio

[Diagrama de secuencia](../recursos/escritura-clinica-ante-falla.md).

El médico ve una operación clínica como **confirmada** cuando se
persiste en ambos sitios. Si se interrumpe la replicación, la
aplicación deja las escrituras nuevas **pendientes** y las reintenta
con la misma clave de operación. Si se perdió la respuesta a una
escritura, ese identificador permite reconocer el efecto ya
confirmado. Recuperar un primario habilita las funciones compatibles
con los permisos y la política de lectura. La confirmación de nuevas
escrituras espera una segunda copia. Confirmar solo en el sitio
sobreviviente reduciría la espera clínica y expondría esas
operaciones a una segunda caída. La prueba interrumpe cada sitio en
forma alternada antes y después de confirmar y comprueba persistencia,
ausencia de confirmaciones sin copia remota y efecto único tras reintentar.
[Propuesta de continuidad](../decisiones/propuesta/despliegue-geografico-y-continuidad.md) · EXT-001, «Bases de Datos».

Si el corte dura hasta el cierre, el médico puede enviar después una
observación que quedó en la bandeja, aunque el servidor todavía no la haya
recibido. Usa un permiso para agregar la observación a esa consulta. Se
mantienen el identificador del envío, la auditoría y la exigencia de copia
remota para confirmar. El historial permanece cerrado y la entrada queda
marcada como diferida con la hora de recepción del servidor. El envío
requiere un permiso vigente dentro de las 24 h desde el cierre.
Si vence el plazo y la observación nunca se envió, la bandeja avisa al
médico que no se incorporó a la historia clínica. El borrador queda
cifrado en el dispositivo hasta que el médico lo descarte. Si corresponde
dar seguimiento, se registra una entrada nueva en una atención posterior
confirmada y se conserva el cierre de la consulta original.
[Permisos posteriores al cierre](../decisiones/propuesta/identidad-y-control-de-acceso.md#permisos-posteriores-al-cierre).

### Modelo de historia clínica

El bloque de datos propone entradas *append-only* en PostgreSQL, con
identificadores relacionales para paciente, autor y consulta, y un
cuerpo flexible en `jsonb`. Una base documental separada aportaría
flexibilidad similar e introduciría otro motor, otro respaldo y una
frontera transaccional entre la observación y su auditoría. Un
servidor FHIR propio daría una API estándar y un historial de
versiones, con un proceso y permisos adicionales para las operaciones
de modificación. Se prefiere que las correcciones agreguen nuevas
entradas y que la observación, la deduplicación y la auditoría
compartan transacción. El costo es mantener el mapeo de documentos
y controlar los permisos sobre la tabla. Se prueba que una corrección
mantenga accesible el original y que repetir un envío con el mismo
identificador no agregue una segunda entrada.

La federación pura reduciría custodia local pero ataría la lectura y
el guardado a la disponibilidad del sistema externo. La historia
propia, limitada a las teleconsultas, se puede sostener con los sitios
de la plataforma y deja un historial menor para el primer contacto.
El diseño complementa esa historia con antecedentes consultados en el
bus con autorización del paciente y aportes con procedencia visible.
La habilitación del nodo y su cobertura quedan por verificar. Durante
una falla, el médico asignado puede consultar el historial
de las teleconsultas propias del paciente desde una réplica atrasada. La
consulta debe estar confirmada y abierta. La plataforma verifica el
permiso vigente y espera el acuse del quórum de JetStream del sitio
sobreviviente antes de entregar los datos. La pantalla avisa que pueden
faltar cambios e indica hasta cuándo está actualizada la copia.
[Propuesta de historia clínica](../decisiones/propuesta/historia-clinica-alcance-y-persistencia.md) · [Lectura degradada](../decisiones/propuesta/identidad-y-control-de-acceso.md#lectura-degradada-del-historial) · EXT-001, secciones «Bases de Datos» y «Bases No Relacionales» · PR-005, devolución de Clases Virtuales.

### Publicación en la Red Nacional de Salud Digital

Al confirmar en ambos sitios el documento de cierre firmado, el núcleo
clínico confirma también su tarea de publicación en el outbox. El
conector recibe por JetStream una referencia a la versión y publica
fuera del flujo de la consulta. Si el bus está caído, se conserva el
trabajo pendiente y se reintenta con el mismo identificador. Si se
pierde la respuesta, se comprueba el resultado en el destino o se usa una
operación idempotente habilitada. Si el resultado sigue incierto, el
trabajo queda en verificación y se alerta a operaciones. Se ensaya una
caída del bus y la pérdida de la respuesta tras una publicación exitosa.
[Publicación al bus](../decisiones/propuesta/historia-clinica-alcance-y-persistencia.md#publicación-al-bus-y-reintentos).

### Recuperación ante corrupción o borrado

La réplica síncrona puede conservar también una operación incorrecta.
Tras detectar corrupción, operaciones aísla la base afectada, elige
un punto de restauración anterior al incidente y reconstruye la base
clínica en un entorno separado a partir del respaldo y el WAL archivado.
Antes de habilitar las escrituras, verifica integridad, auditoría,
permisos y capacidad de replicación. El objetivo inicial es restablecer
el servicio de la base clínica dentro de las 4 horas desde que se
declara la restauración. El ensayo registra el último punto recuperable
y el tiempo hasta habilitar el servicio. La restauración de archivos
de estudios tiene su propio objetivo y requiere medir el volumen.
[Propuesta de continuidad](../decisiones/propuesta/despliegue-geografico-y-continuidad.md#verificación) · PR-001, pp. 1–2.

## Caída del prestador de firma digital

El diseño elige la firma remota con un prestador licenciado para
evitar que cada médico deba conectar un token y disponer de
controladores y un agente local en todos los puestos. Un token
propio del médico puede firmar sin red en puestos compatibles y
requiere distribución y soporte. Custodiar todas las claves de
los médicos en el HSM de plataforma acortaría el camino local y
obligaría a demostrar el control exclusivo del firmante. La
firma remota simplifica ese acceso a cambio de agregar una
dependencia de certificación. Quedan por verificar el alta del
prescriptor, la aprobación de cada firma y la integración con
ambos certificadores. El respaldo elegido es un segundo certificador
remoto para médicos ya habilitados allí. Un sello de plataforma más
autenticación sería
más simple, pero la consigna exige firma digital del profesional.

Para las claves **de plataforma**, se elige HSM propio
para el material crítico y OpenBao para los secretos operativos
de vida corta. El HSM por sí solo protege las claves, pero no
resuelve el ciclo de vida de credenciales dinámicas. Un gestor
solo por software operaría esos secretos y dejaría la protección
de la raíz en el mismo entorno lógico. La combinación separa
las responsabilidades y agrega dos dependencias de operación.
Se ensaya recuperación y rotación de credenciales con un sitio
indisponible. El portal verifica con evidencia local. Se prepara la
evidencia de revocación al emitir y se conserva a largo plazo en el archivo
para que una caída del respondedor externo no bloquee cada
escaneo. El portal muestra por separado la verificación de la firma
y el estado de la receta. Si verifica la firma y una réplica atrasada
impide confirmar el estado actual, muestra «Firma digital verificada ·
Vigencia sin confirmar».
[Validación en farmacias](../decisiones/propuesta/registro-y-validacion-de-recetas.md#flujo-crítico-validación-en-farmacia).

El pedido de firma se acepta y se envía al certificador cuando queda
guardado en ambos sitios. Si falta la copia remota, el médico ve que el
pedido todavía no fue aceptado y puede seguir con la videollamada. Si el
prestador falla después de que se acepta el pedido, el
flujo puede cerrar la consulta y avisar que la receta quedó pendiente.
El prescriptor autorizado puede reanudar la firma dentro de las 24 h
desde el cierre con un permiso acotado al documento registrado para esa
receta. Ese permiso no habilita
lecturas del historial ni la creación de otra receta. La receta se
presenta como **emitida** una vez
que incorpora la firma digital y se confirma su persistencia. El
cierre de la consulta y la emisión son operaciones distintas.
Bloquear el cierre hasta obtener la firma simplificaría su seguimiento
a costa de acoplar la atención a la disponibilidad externa.

Al cumplirse las 24 h se bloquean los nuevos intentos. Si se confirma
que quedó sin firma, la receta pasa a **Vencida sin emitir** y se conserva
para auditoría. Si hay un pedido previo sin resultado confirmado, se
muestra **Firma en verificación**. Una vez confirmado el resultado,
el paciente y el prescriptor reciben un aviso dentro de la plataforma.
[Regla de vencimiento](../decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md#receta-pendiente-al-vencer-el-plazo).

Los reintentos inmediatos e ilimitados simplificarían el camino
en un caso aislado y aumentarían la carga durante una caída.
La propuesta combina un tiempo de espera acotado y cortacircuitos
para pasar el pedido a pendiente y consultar el estado del trámite. Si
el principal ya firmó, se recupera esa firma. El segundo certificador se
usa si el primer pedido no se envió o si se confirma que terminó sin
firma. Así se puede firmar después sin ocupar recursos de la atención durante toda
la falla. El costo es monitorizar la antigüedad de los pendientes
y resolver una respuesta perdida antes de volver a firmar.
[Propuesta de custodia y firma](../decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md) · EXT-001, «Patrones a Nivel de Comunicación».

Se debe ensayar tanto una falla antes de solicitar la firma como una
respuesta perdida después de solicitarla. El reintento recupera el
estado del pedido de firma o continúa el mismo trámite sin emitir
otra receta. El portal solo verifica una receta emitida. Quedan por
confirmar los certificadores y cómo se consulta el resultado de un pedido
previo en sus API. El ensayo también corta la replicación antes y después
de enviar el pedido para verificar cuándo se habilitan el envío y la entrega.
[Propuesta de custodia y firma](../decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md) · PR-001, p. 2.

## Estudios durante la consulta

La alternativa elegida O4 reutiliza estudios que el paciente ya aportó,
consulta el bus durante la espera con autorización del paciente y permite
aportar lo faltante. Una caída del bus deja disponible la carga por el
paciente. Para dimensionar el camino propio se usa la carga
reanudable de DICOM, PDF e imágenes, con procedencia visible y revisión del
médico. Se ensaya que esa transferencia ceda ancho de banda al video.

Consultar cada PACS en vivo evitaría copias, pero deja la revisión
durante la llamada a merced de su disponibilidad y de su enlace.
Mantener un repositorio nacional con todos los estudios evitaría
ese salto y multiplicaría el almacenamiento y la custodia de
archivos que quizá nunca se usen. La propuesta híbrida busca
reutilizar lo disponible y completar con aportes del paciente
durante la espera. Esto acota el trabajo simultáneo con el video
y exige distinguir la procedencia. La integración por bus solo
aporta valor si el bloque verifica acceso y cobertura.

Para estudios DICOM se propone OHIF en el navegador con entrega
progresiva sobre DICOMweb. El renderizado remoto descargaría trabajo
del dispositivo, pero cada desplazamiento o ajuste dependería de
la latencia del enlace. Compartir los cuadros como otra pista de
video consumiría el presupuesto de medios y podría perder detalle.
El visor local permite interactuar con el material recibido y
requiere controlar qué se descarga y dónde quedan los píxeles.
Orthanc se propone para ingesta y MinIO para los objetos. Un PACS
de mayor alcance como dcm4chee aportaría integraciones adicionales
con mayor carga de operación. El tránsito en disco tolera archivos
grandes con menor presión sobre la memoria que un caché en RAM.
La prueba abre un estudio representativo durante una llamada,
mide la disponibilidad inicial del visor y comprueba que la
transferencia ceda ancho de banda al audio y al video.

Un objeto temporal puede estar disponible para revisión sin haberse
incorporado a la historia clínica. La propuesta de estudios exige copia
en ambos sitios para confirmar su incorporación. La vista física debe
distinguir el almacenamiento de tránsito y el definitivo. El efecto
de perder un archivo de tránsito, la retención de lo incorporado y la
integración federada requieren confirmación del bloque de datos.
[Propuesta de estudios](../decisiones/propuesta/acceso-y-visualizacion-de-estudios.md#elección) · [Propuesta de historia clínica](../decisiones/propuesta/historia-clinica-alcance-y-persistencia.md#elección) · PR-001, p. 2.

## Despliegue con consultas activas

Una actualización planificada debe conservar las llamadas en curso y
la reserva para recuperar el pico si cae un sitio. Antes de drenar el
primer nodo de medios y antes de retirarlo, operaciones comprueba que
cada núcleo conserve capacidad útil para 200 consultas a 720p30 con el
lote fuera de servicio. Si falta margen o se pierde durante el drenaje,
se suspende el retiro y se rehabilita el nodo si está sano.

[Diagrama de secuencia del despliegue](../recursos/despliegue-con-consultas-activas.md).

El orquestador excluye al nodo en drenaje de las nuevas asignaciones y
conserva las salas y los relays TURN activos hasta que terminen. Una
vez vacío, se actualiza como canario y se comprueba una llamada
sintética. Si la sonda falla, se repone la imagen anterior y se
comprueba antes de reincorporarla. Si las métricas de los clientes
empeoran después de habilitar el canario, se vuelve a drenar antes de
revertir. Se detiene el resto del despliegue en ambos casos. El
drenaje evita la reconexión masiva de un reinicio simultáneo y el corte
de una migración anticipada, a costa de extender el mantenimiento.
Si quedan salas o relays activos a los **30 minutos** desde el inicio
del drenaje, se avisa a operaciones. Si siguen activos a los **60
minutos**, se suspende el lote planificado, se rehabilita el nodo si
es apto para operar y se reprograma para una franja de menor demanda.
Se verifican los plazos con consultas largas y uso de TURN.
[Decisión de drenaje](../decisiones/aceptado/plazos-de-drenaje-de-medios.md).

La API clínica se despliega por separado mediante un cambio azul-verde.
Se aplica primero una ampliación de esquema compatible con ambas
versiones. HAProxy deriva una fracción del tráfico a la nueva versión
y aumenta su peso si los flujos clínicos pasan las comprobaciones. La
versión anterior sigue lista para recibir tráfico. Si hay una regresión,
se restaura su peso y los reintentos conservan el identificador de
operación para evitar efectos duplicados. La eliminación de campos o
contratos antiguos se difiere hasta cerrar la ventana de reversión.
El esquema exige capacidad para ejecutar las dos versiones durante
la transición. La señalización se actualiza por lotes. Los clientes
pueden reconectar la WSS y recuperar la misma asignación de etcd
mientras los transportes sanos siguen activos.

En preproducción se ensaya mantenimiento con 200 consultas activas y
operaciones clínicas concurrentes. Se verifica que ninguna llamada se
cierre ni sufra un corte atribuible al cambio, que la reserva se
conserve y que una regresión inyectada detenga el avance. Se mantiene
una sala y su relay activos durante más de 60 minutos para verificar
la alerta y la suspensión del lote sin corte. En la reversión
se comprueba que cada escritura reintentada produzca un solo efecto.
Para una intervención urgente, operaciones puede autorizar y registrar
la migración anticipada a la reserva. Esa rama se prueba por separado y
se mide el corte de medios y la proporción de salas recuperadas.
[Propuesta de despliegue](../decisiones/propuesta/orquestacion-y-despliegue.md) · [Propuesta de monitoreo](../decisiones/propuesta/monitoreo-y-verificacion-operativa.md) · PR-001, pp. 1–2.
