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
  sistema confirma una sola asignación. [Plan de trabajo](plan-de-trabajo.md#decisiones-de-alcance-de-pablo).
- **Reconexión.** Si se pierde la conexión mientras el paciente espera,
  conserva su lugar durante un plazo configurable. Si el corte ocurre
  durante la llamada, se puede retomar la misma consulta dentro de su
  plazo de reconexión. Al vencer el plazo, se libera el lugar o la
  asignación y se registra el cierre por falta de conexión. Las
  operaciones clínicas confirmadas se conservan y los reintentos deben
  evitar duplicarlas. Queda por fijar la duración de ambos plazos.
  [Plan de trabajo](plan-de-trabajo.md#decisiones-de-alcance-de-pablo).
- **Historia clínica.** La plataforma trabaja con los datos generados en
  sus propias teleconsultas. El médico puede consultar ese historial y
  registrar observaciones durante la llamada.
  [Consigna vigente, PR-001, p. 2](consigna.md) ·
  [Plan de trabajo](plan-de-trabajo.md#decisiones-de-alcance-de-pablo).

## Carga de referencia y recuperación

- **Carga acordada.** Usar 700.000 consultas completadas al año como
  supuesto de adopción inicial, 10 minutos de duración media y un pico
  epidémico de 200 consultas activas simultáneas. Contabilizar la espera
  por separado. El perfil horario de llegadas y la dotación médica por
  franja quedan pendientes. [Plan de trabajo](plan-de-trabajo.md#decisiones-de-carga-de-referencia-de-pablo).
- **Recuperación acordada.** Dimensionar la reserva para recuperar hasta
  200 consultas activas si cae uno de los dos sitios nacionales, AMBA o
  Córdoba. Ambos cursan video en operación normal, con operadores
  independientes. Los nodos regionales se incorporan según la calidad de
  las rutas o la demanda. Quedan por definir el tiempo objetivo de
  reconexión y las condiciones de red cubiertas.
  [Plan de trabajo](plan-de-trabajo.md#decisiones-de-carga-de-referencia-de-pablo).

## Requisitos y decisiones abiertas

### 1. Visualización de estudios

El médico debe poder visualizar estudios de alta resolución durante la
consulta. **El origen está pendiente.** Las opciones son que el paciente
adjunte archivos o que la plataforma los obtenga de sus fuentes. Si se
elige la obtención, queda por decidir si se conserva una copia para la
consulta o se accede en vivo, con la disponibilidad del prestador como
dependencia. [Consigna vigente, PR-001, p. 2](consigna.md) ·
[Plan de trabajo](plan-de-trabajo.md#decisiones-de-carga-de-referencia-de-pablo).

### 2. Firma digital de recetas

Las recetas deben llevar firma digital. **Un prestador externo es la
opción preferida, pendiente de confirmar.** Hay que verificar que admita
la integración y definir qué sucede si se cae durante la consulta. Una
alternativa por evaluar es cerrar la consulta con la receta pendiente de
firma y permitir completarla después. La receta se considera emitida
cuando cuenta con la firma. Para estimar la carga, se supone que el 60 %
de las consultas genera receta y que se firma un documento por consulta
que prescribe. [Consigna vigente, PR-001, p. 2](consigna.md) ·
[Plan de trabajo](plan-de-trabajo.md#decisiones-de-carga-de-referencia-de-pablo).

### 3. Validación en farmacias

El personal autorizado de las farmacias adheridas usa un portal propio
para verificar al instante la firma digital de una receta. La entrega
del medicamento y su registro quedan a cargo de la farmacia. Queda por
acordar el tiempo máximo de respuesta de la validación.
[Consigna vigente, PR-001, p. 2](consigna.md).

La [propuesta de registro y validación](decisiones/propuesta/registro-y-validacion-de-recetas.md)
incluye una confirmación de dispensa. Al ajustar la arquitectura a este
alcance, corresponde revisar esa propuesta y los escenarios de
[continuidad](decisiones/propuesta/despliegue-geografico-y-continuidad.md)
que dependen de registrar la entrega.

### 4. Calidad y continuidad del video

La plataforma soporta videollamadas en alta definición. Se adapta cada
sentido por separado. Si se degrada la subida de un participante, se
reduce o pausa la imagen que envía y se sostiene la del otro mientras su
enlace lo permita. La consulta puede continuar temporalmente solo con
audio si el enlace degradado todavía lo permite.

**Queda pendiente de revisión dimensionar 200 salas simultáneas en Full HD
bidireccional.** El pico de 200 salas sigue siendo el supuesto de
concurrencia. También queda por acordar cómo medir «cero fluctuación» en
las condiciones cubiertas. [Consigna vigente, PR-001, p. 2](consigna.md) ·
[Atributos de calidad](informe/atributos-de-calidad.md#3-rendimiento).

### 5. Ubicación del desborde de video

**Decisión acordada.** Alojar en Argentina la capacidad habitual de
video, la reserva para recuperar las consultas en curso y cualquier
capacidad adicional de desborde. La consigna exige alcance nacional,
continuidad y protección del tráfico. Si se utiliza nube pública para
el desborde, se limita a IaaS. La elección del mecanismo de escalado
corresponde al diseño de arquitectura.
[Consigna vigente, PR-001, pp. 1–2](consigna.md).
