# Atributos de calidad

Los atributos se presentan de mayor a menor importancia. Para cada uno se
propone un escenario con medidas observables.
Se prioriza proteger los datos y sostener la atención porque una
exposición o interrupción tiene impacto directo en la consulta.
El rendimiento guía la estabilidad mientras la atención está en
curso. Cuando esos objetivos entran en tensión, se preserva la
confidencialidad aunque una red sin datos obligue a pausar, y
se conserva la confirmación durable de las observaciones aunque
una falla de replicación deje nuevas escrituras pendientes.
[Decisiones de arquitectura](arquitectura.md).

## 1. Seguridad

La sensibilidad de los datos de los pacientes exige proteger el tráfico
contra intercepciones. Las farmacias adheridas comprueban la firma digital
de las recetas y detectan alteraciones del contenido firmado.

En una consulta de prueba, se comprueba que el tráfico observado en los tramos
evaluados no exponga datos clínicos legibles, que una cuenta sin los permisos
correspondientes reciba una denegación al solicitar la historia clínica y que
la validación detecte una receta alterada.

La prueba de medios incluye lo que puede observar el operador de los
nodos. En condiciones nominales, mediante TURN y al pasar a solo audio,
se comprueba que solo los clientes autorizados recuperen el contenido.

## 2. Disponibilidad

La continuidad del servicio es crítica en el contexto de la atención médica.
Una caída de la plataforma puede impedir que un paciente reciba atención
cuando la necesita.

Como hipótesis, el **99,95 % mensual** de las reservas de admisión
aceptadas con clientes y red cubiertos debe llegar a intercambiar
medios cifrados dentro de 30 segundos desde la reserva.
El denominador cuenta cada reserva una vez y el resultado incluye
fallas de aprovisionamiento, señalización e ICE. Se informan aparte
los pedidos que no pudieron reservarse por fallas del control, el
tiempo hasta la toma por un médico y las interrupciones de llamadas.
Los 30 segundos son una hipótesis de diseño con ambos clientes
disponibles. Medir minutos de servicio HTTP activo ocultaría una
falla que impida ingresar a la sala. El porcentaje elegido equivale
a cinco reservas fallidas por cada 10.000 elegibles y se propone como
hipótesis técnica. Debe contrastarse con el perfil de red nominal,
la carga y los resultados de preproducción.

## 3. Rendimiento

La atención requiere que la conversación siga fluida y en alta definición
mientras el profesional accede a estudios y datos clínicos. La validación
de recetas debe dar un resultado oportuno en el mostrador.

Con una videollamada activa, se miden la resolución efectiva, la latencia, la
variación del retardo (*jitter*) y la duración de los congelamientos mientras el
profesional abre un estudio o registra una observación. También se mide cuánto
tarda en visualizarse el estudio y cuánto transcurre desde que la farmacia
inicia la validación de la firma hasta que obtiene el resultado.

Para «al instante» se propone evaluar p95 menor a 2 segundos desde el
escaneo hasta mostrar el resultado, con personal ya autenticado y
evidencia disponible. La carga del portal requiere estimar llegadas y
reintentos por separado de la emisión. El presupuesto interno y la
respuesta con evidencia insuficiente quedan para el bloque de datos.
[Validación en farmacias](puntos-criticos.md#validación-de-firma-en-farmacias).

El perfil nominal es 720p a 30 fps por sentido. Se ensaya con 200
consultas mientras se abren estudios y se registran observaciones.
En redes nominales representativas se ensaya una latencia boca a oído
p95 ≤ 150 ms por sentido, jitter de recepción < 30 ms y ningún
congelamiento de más de 500 ms por consulta. Son hipótesis de validación.
Se deben registrar capacidad, latencia, pérdida y variabilidad de la
red de prueba para repetir el ensayo. En degradación asimétrica se
mide cuándo cede la imagen y cuánto tiempo se sostiene el audio.

## 4. Tolerancia a fallas

La exigencia de continuidad incluye las fallas en zonas remotas. Una consulta
en curso debe poder continuar ante las fallas cubiertas por el diseño, como la
caída de un componente o la degradación de la conexión de un participante.

Durante una videollamada se simulan por separado la caída de un nodo de
señalización y la degradación del enlace de un participante en una zona remota.
En cada caso se observa si la consulta continúa y se mide cuánto se interrumpe
la transmisión y cuánto tarda en recuperarse la función afectada.

Al caer cualquiera de los dos sitios, se verifica que la reserva
sostenga las llamadas sanas y permita recuperar las interrumpidas.
Para las llamadas afectadas con clientes y rutas operativos se mide
un corte p95 ≤ 10 s y máximo de 30 s. Un intento sin recuperación
dentro del máximo incumple el escenario. Se registra el cierre por
desconexión por separado. Ante
pérdida total de IP, la consulta queda en pausa durante su plazo de
reconexión.

## 5. Confiabilidad

Del requisito de registrar observaciones en la historia clínica se deriva que
cada observación confirmada debe quedar asociada al paciente correcto y seguir
disponible en consultas posteriores. Perder o duplicar una observación afecta la
información con la que el profesional continúa la atención.

En una prueba prolongada con consultas sucesivas bajo carga habitual, se mide la
proporción de observaciones confirmadas que se recuperan completas y que figuran
una sola vez en la historia clínica correspondiente.

Tras la pérdida de un sitio, la copia sobreviviente debe conservar
cada escritura clínica confirmada. Las nuevas quedan pendientes hasta
recuperar la segunda copia. La prueba simula el corte antes y después
de confirmar y repite la operación con el mismo identificador.

## 6. Auditabilidad

De la sensibilidad de los datos clínicos y del uso de recetas firmadas se
infiere la necesidad de reconstruir, ante una revisión o un incidente, quién
accedió a una historia clínica, registró una observación, emitió una receta
o solicitó validar su firma.

Al revisar una consulta de prueba, se mide qué proporción de esas operaciones
puede reconstruirse identificando al actor, la acción, el recurso afectado y el
momento en que ocurrió. La validación de firma registra además su resultado.

## 7. Escalabilidad

El alcance nacional de la plataforma y el uso de videollamadas en alta
definición justifican prever aumentos en la cantidad de consultas simultáneas.
La capacidad debe poder crecer con la demanda y sostener los objetivos de
rendimiento.

En una prueba de carga, se compara cuántas consultas simultáneas cumplen los
objetivos de rendimiento antes y después de aumentar la capacidad disponible.
El perfil de demanda queda por estimar.

## 8. Interoperabilidad

Las farmacias adheridas verifican la firma digital en el portal propio.
La interoperabilidad afecta el formato y la evidencia necesaria para
verificar la firma. En el portal se comprueba que un usuario autorizado
obtenga el resultado previsto para firmas válidas, inválidas y casos
de evidencia insuficiente.

El conector FHIR publica de forma asíncrona el documento de cierre firmado
y autorizado en la Red Nacional de Salud Digital. Si el bus no responde,
la historia clínica propia sigue disponible y la publicación queda
pendiente con el mismo identificador por documento y versión. La
confirmación externa registra una sola publicación por versión.

## 9. Usabilidad

El profesional debe poder revisar estudios y registrar observaciones con
pocos errores mientras mantiene la conversación con el paciente.

En consultas simuladas con usuarios representativos, se mide el tiempo y la
tasa de errores al ingresar a la videollamada, abrir un estudio y guardar una
observación.

## 10. Mantenibilidad

La exigencia de operación continua también condiciona las tareas de
mantenimiento. Se infiere que el equipo técnico debe poder corregir y actualizar
la plataforma con un esfuerzo acotado y con el menor impacto posible sobre las
consultas en curso.

Ante una corrección de prueba en la emisión de recetas, se mide el tiempo
necesario para aplicar y verificar el cambio y se cuenta cuántas consultas se
ven afectadas durante el despliegue.

## Alcance de los objetivos

Los tiempos de ingreso y recuperación se aplican cuando el paciente y
el médico usan dispositivos compatibles y tienen una conexión utilizable
hacia la plataforma. La espera hasta que un médico toma el pedido y los
cortes de conexión de los participantes se registran por separado. En
farmacia, el tiempo de validación se cuenta desde el escaneo, con el
personal ya autenticado y la evidencia de firma disponible.
