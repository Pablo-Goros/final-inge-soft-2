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
efecto único de cada operación clínica reintentada. Se ensayan como
hipótesis 2 minutos de retención del pedido en espera y 5 minutos de
retención de la consulta activa desde que se interrumpe. La retención
permite retomar el mismo turno o consulta. Los 30 segundos del objetivo
de sitio miden el corte de medios en condiciones cubiertas. La duración
de ambos plazos requiere validación asistencial.

Se atienden los pedidos conectados durante la ausencia de un paciente.
Si vuelve dentro de los dos minutos, recupera su antigüedad entre los
pedidos que siguen pendientes. Una asignación ya confirmada sigue su curso.

El núcleo toma el primer pedido elegible mediante una reserva temporal
y atómica para un médico. El orquestador prepara el principal y reserva
capacidad de recuperación. La consulta se confirma después del
primer intercambio cifrado en ambos sentidos, dentro de los
30 segundos de la reserva y con el intento aún vigente. Si falla o
vence, se libera capacidad y el pedido conserva su posición. Si se
pierde la respuesta tras preparar la sala, el reintento consulta el
estado del intento y evita crear otra.
[Propuesta de admisión](../decisiones/propuesta/admision-y-recuperacion-de-consultas.md) · [Diagrama de secuencia](../recursos/admitir-consulta.md).

## Validación de firma en farmacias

El personal autorizado ingresa al portal para **validar la firma
digital**. La **auditoría de validación** identifica al actor, la receta,
el resultado y el momento de la operación. La **dispensa** comprende la
entrega del medicamento y su registro corresponde a la farmacia. Dos
validaciones de una receta son dos consultas al portal y por sí solas
no acreditan entregas. Como base para el diseño de infraestructura,
la propuesta de datos recupera el PDF firmado que ya conserva la
plataforma. El portal lo localiza con CUIR y hash leídos del QR, con CUIR
y DNI como respaldo manual propuesto. El personal de farmacia pasa por
autenticación y autorización antes de consultar la receta. Quedan por
verificar qué evidencia permite responder durante una caída y qué
tiempo de respuesta se puede comprometer. La subida de PDFs externos
cambia el perímetro de procesamiento y requeriría reevaluar el aislamiento.
[Propuesta de registro y validación](../decisiones/propuesta/registro-y-validacion-de-recetas.md) · PR-001, p. 2.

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
La alternativa de establecer antes los transportes de reserva acorta
parte de la negociación y duplica estado activo. El ensayo de pérdida
de sitio mide la recuperación de medios y prueba también una rotación
de claves en curso. Un clúster etcd de medios separado del clínico
conserva principal, reserva y generación. El orquestador cambia la
generación con dos de los tres votos, y la señalización valida esa
asignación antes de mover la sala. Para los cuadros se evalúa SFrame
con claves acordadas mediante MLS del lado cliente. Los clientes
autenticados reutilizan claves si prueban un estado común y vigente.
Si se perdió el estado de una rotación, abren un grupo nuevo con
claves nuevas y conservan la misma consulta. La consulta sigue en
pausa si no se puede verificar a ambos clientes. El tiempo que suma
la negociación se incluye en la prueba de recuperación.
[Propuesta de asignación](../decisiones/propuesta/asignacion-de-servidores-de-medios.md#modo-degradado-sin-autoridad-de-asignación) · PR-005, devolución de Clases Virtuales.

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

Si el prestador falla después de que el médico redacta la receta, el
flujo puede cerrar la consulta y avisar que la receta quedó pendiente.
El prescriptor autorizado puede reanudar la firma con un permiso
acotado a esa receta. La receta se presenta como **emitida** una vez
que incorpora la firma digital y se confirma su persistencia. El
cierre de la consulta y la emisión son operaciones distintas.
Bloquear el cierre hasta obtener la firma simplificaría su seguimiento
a costa de acoplar la atención a la disponibilidad externa.

Se debe ensayar tanto una falla antes de solicitar la firma como una
respuesta perdida después de solicitarla. El reintento recupera el
estado del pedido de firma o continúa el mismo trámite sin emitir
otra receta. El portal solo verifica una receta emitida. Quedan por
confirmar el prestador, la correlación e idempotencia de su API, el
plazo de firma posterior y cómo persistir el pendiente si tampoco
está disponible la copia clínica remota.
[Propuesta de custodia y firma](../decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md) · PR-001, p. 2.

## Estudios durante la consulta

La propuesta de datos O4 reutiliza estudios que el paciente ya aportó,
intenta obtener antecedentes del bus durante la espera y permite aportar
lo faltante. Una caída del bus deja disponible la carga por el paciente.
Como el alcance vigente de historia clínica usa datos de las teleconsultas
propias, el bus es una integración condicionada a validar alcance,
cobertura y acceso. Para dimensionar el camino propio se usa la carga
reanudable de DICOM, PDF e imágenes, con procedencia visible y revisión del
médico. Se ensaya que esa transferencia ceda ancho de banda al video.

Un objeto temporal puede estar disponible para revisión sin haberse
incorporado a la historia clínica. La propuesta de estudios exige copia
en ambos sitios para confirmar su incorporación. La vista física debe
distinguir el almacenamiento de tránsito y el definitivo. El efecto
de perder un archivo de tránsito, la retención de lo incorporado y la
integración federada requieren confirmación del bloque de datos.
[Propuesta de estudios](../decisiones/propuesta/acceso-y-visualizacion-de-estudios.md#elección) · [Propuesta de historia clínica](../decisiones/propuesta/historia-clinica-alcance-y-persistencia.md#elección) · PR-001, p. 2.

## Despliegue con consultas activas

Ante una actualización planificada, operaciones comprueba que retirar
las instancias del lote todavía permite recuperar el pico si cae uno
de los núcleos. Si el margen es insuficiente, se aplaza el lote. El
control de salas marca el nodo de medios en drenaje y deja de asignarle
salas nuevas. Se conservan los transportes activos hasta que terminen
las llamadas. Primero se actualiza un nodo y se observan los resultados
de una sonda de consulta y las métricas de los clientes antes de avanzar.

El núcleo clínico se publica por etapas, con versiones compatibles
durante la transición. Si la nueva versión falla, el ingreso redirige
a la versión anterior y los reintentos conservan su identificador de
operación. Una prueba de despliegue con 200 activas comprueba que el
mantenimiento planificado no cierre ni interrumpa llamadas y que una
regresión detenga el avance. Ante un incidente urgente, operaciones
puede autorizar la migración anticipada de salas a su reserva y mide
el corte y la tasa de recuperación. Se ensaya esa rama por separado.
Queda por acordar el tiempo de espera y escalamiento de un drenaje
largo sin urgencia.
[Propuesta de despliegue](../decisiones/propuesta/orquestacion-y-despliegue.md) · [Propuesta de monitoreo](../decisiones/propuesta/monitoreo-y-verificacion-operativa.md) · PR-001, pp. 1–2.
