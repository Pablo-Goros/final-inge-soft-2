# Requisitos de producto de la Plataforma de Telemedicina

Este documento reúne las reglas de negocio y los supuestos que condicionan
la arquitectura del trabajo final. La plataforma brinda consultas médicas
virtuales de alcance nacional. La entrega consiste en definir y justificar
su arquitectura. [Consigna vigente, PR-001, pp. 1–2](consigna.md).

## Alcance acordado

- **Atención bajo demanda.** Cada consulta tiene un paciente y un médico,
  con una conexión por participante. Un acompañante presencial puede
  compartir el dispositivo del paciente. Los pedidos se atienden por orden
  de llegada. Cuando varios médicos intentan tomar el mismo pedido, el
  sistema confirma una sola asignación.
- **Reconexión.** Para el borrador se eligen dos plazos configurables. Si
  el paciente pierde la conexión en la cola, conserva la antigüedad del
  pedido durante **2 minutos** y el sistema sigue atendiendo a quienes
  están conectados. Si el corte interrumpe una consulta confirmada, se
  conservan la consulta y la asignación durante **5 minutos desde la
  interrupción** para que puedan retomarse. Al vencer el plazo, se libera
  el lugar o la asignación y se registra el cierre por falta de conexión.
  Las operaciones clínicas confirmadas se conservan y los reintentos
  deben evitar duplicarlas. Los plazos requieren validación asistencial.
- **Historia clínica.** La plataforma conserva su propio historial de
  teleconsultas. El médico puede consultarlo y registrar observaciones
  durante la atención. Con autorización del paciente para esa consulta,
  la plataforma complementa el historial con antecedentes obtenidos
  mediante el Bus de Interoperabilidad de la Red Nacional de Salud
  Digital. La publicación de documentos propios autorizados es asíncrona
  y queda pendiente si el bus falla. Si una observación sin incorporar
  requiere seguimiento después de vencer el permiso de 24 h, el
  profesional lo registra como una entrada nueva en una atención posterior
  confirmada.
  [Consigna vigente, PR-001, p. 2](consigna.md) ·
  [Historia clínica](decisiones/propuesta/historia-clinica-alcance-y-persistencia.md#elección).

## Carga de referencia y recuperación

- **Carga acordada.** Usar 700.000 consultas completadas al año como
  supuesto de adopción inicial, 10 minutos de duración media y un pico
  epidémico de 200 consultas activas simultáneas. Contabilizar la espera
  por separado. El perfil horario de llegadas y la dotación médica por
  franja quedan pendientes. [Referencias de carga](referencias-de-carga.md#1-demanda-habitual-y-pico).
- **Recuperación acordada.** Dimensionar la reserva para recuperar hasta
  200 consultas activas si cae uno de los dos sitios nacionales, AMBA o
  Córdoba. Ambos cursan video en operación normal, con operadores
  independientes. El diseño dimensiona cada núcleo para soportar las 200 consultas
  activas por sí solo. Los nodos regionales se incorporan según las
  rutas o la demanda. Para una caída de sitio con clientes y enlaces
  utilizables se proponen p95 ≤ 10 s y máximo de 30 s sin medios.
- **Espera por saturación de medios.** Si un pedido sigue sin
  confirmarse por falta de capacidad a los **15 minutos desde su ingreso**
  a la cola, el sistema lo cierra sin atención e informa el motivo.
  El plazo requiere validación asistencial. Los plazos de reconexión
  se aplican al pedido desconectado o a la consulta confirmada según
  corresponda. [Decisión de espera](decisiones/aceptado/espera-por-saturacion-de-medios.md).

## Requisitos y decisiones abiertas

### 1. Visualización de estudios

El médico debe poder visualizar estudios de alta resolución durante la
consulta. La plataforma reutiliza estudios ya incorporados y busca los
antecedentes disponibles en el bus con autorización del paciente. La
carga de estudios por el paciente sigue disponible para completar lo
que falte o continuar si el bus está caído. Los antecedentes consultados
en la red se conservan en una caché temporal para la atención.
[Consigna vigente, PR-001, p. 2](consigna.md) ·
[Acceso a estudios](decisiones/propuesta/acceso-y-visualizacion-de-estudios.md#elección).

### 2. Firma digital de recetas

Las recetas deben llevar firma digital. **El borrador elige un
certificador externo para la firma remota y un segundo certificador
como respaldo para los médicos ya habilitados allí.** Quedan por
confirmar los prestadores, su integración y su disponibilidad. El pedido
se acepta y se envía al certificador una vez guardado en ambos sitios. Si
falla la firma de un pedido aceptado, el médico puede cerrar la consulta
con la receta pendiente.
Se avisa a las partes y el prescriptor autorizado puede intentar firmar
dentro de las 24 h posteriores al cierre. Al vencer el plazo, se bloquean
los intentos nuevos. Una receta que quedó sin firma aparece como
**Vencida sin emitir**. Si se espera el resultado de un pedido ya enviado,
aparece como **Firma en verificación**. El paciente y el prescriptor
reciben un aviso dentro de la plataforma cuando se confirma el resultado.
La receta se considera emitida cuando cuenta con la firma y se confirma
su persistencia.
Para estimar la carga, se supone que el 60 %
de las consultas genera receta y que se firma un documento por consulta
que prescribe. [Consigna vigente, PR-001, p. 2](consigna.md) ·
[Elección de custodia y firma](decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md#elección) ·
[Referencias de carga](referencias-de-carga.md#6-recetas).

### 3. Validación en farmacias

El personal autorizado de las farmacias adheridas escanea el QR de la
receta en un portal propio para verificar al instante su firma digital.
Si el QR no se puede leer, puede ingresar la CUIR y el DNI del paciente
en el mismo portal. La entrega
del medicamento y su registro quedan a cargo de la farmacia. Queda por
acordar el tiempo máximo de respuesta de la validación.
[Consigna vigente, PR-001, p. 2](consigna.md).

La [propuesta de registro y validación](decisiones/propuesta/registro-y-validacion-de-recetas.md)
aplica ese alcance y contempla auditar la validación. El comportamiento del
portal durante la recuperación de un sitio se evalúa en la
[propuesta de continuidad](decisiones/propuesta/despliegue-geografico-y-continuidad.md).

### 4. Calidad y continuidad del video

La plataforma soporta videollamadas en alta definición. Se adapta cada
sentido por separado. Si se degrada la subida de un participante, se
reduce o pausa la imagen que envía y se sostiene la del otro mientras su
enlace lo permita. La consulta puede continuar temporalmente solo con
audio si el enlace degradado todavía lo permite.

**Perfil para el borrador.** Dimensionar 200 consultas a 720p y 30 fps
por sentido. Full HD se habilita cuando la red, el cliente y los nodos
tienen margen. El contenido de la llamada se cifra de extremo a extremo.
Ante pérdida total de conectividad IP, la consulta se pausa y queda
disponible para reconexión dentro de su plazo. Quedan por ajustar los
presupuestos de red y los umbrales de «cero fluctuación».
[Consigna vigente, PR-001, p. 2](consigna.md) ·
[Atributos de calidad, subsección Rendimiento](latex/secciones/atributos-de-calidad.tex).

### 5. Ubicación del desborde de video

**Decisión acordada.** Alojar en Argentina la capacidad habitual de
video, la reserva para recuperar las consultas en curso y cualquier
capacidad adicional de desborde. La consigna exige alcance nacional,
continuidad y protección del tráfico. Si se utiliza nube pública para
el desborde, se limita a IaaS. La elección del mecanismo de escalado
corresponde al diseño de arquitectura.
[Consigna vigente, PR-001, pp. 1–2](consigna.md).
