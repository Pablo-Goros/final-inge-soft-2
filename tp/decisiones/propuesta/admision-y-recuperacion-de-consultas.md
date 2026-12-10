# Admisión y recuperación de consultas

## Contexto

Los pedidos elegibles se atienden por orden de llegada y un solo médico
puede tomar un pedido. La consulta retenida puede recuperarse con su
identidad durante el plazo acordado. Los dos núcleos cursan medios y
cada uno reserva capacidad para sostener hasta 200 consultas tras
perder el otro núcleo. PR-001, p. 2, pide continuidad durante fallas.
[Requisitos de producto](../../requisitos-de-producto.md#alcance-acordado).

## Alternativas y elección

- **Confirmar al médico y crear la sala después.** La asignación clínica
  es directa, aunque una falla al aprovisionar medios deja al profesional
  asignado a una consulta que no puede iniciar.
- **Reservar, preparar y confirmar.** La entrevista eligió esta alternativa
  para el borrador. Permite liberar el pedido si falla la sala, a cambio
  de coordinar la expiración y los reintentos entre el núcleo clínico y
  el control de medios.

## Comportamiento

1. El núcleo toma de forma atómica un pedido elegible y registra la
   reserva temporal para un solo médico. La marca de llegada del pedido
   se conserva. Una segunda toma concurrente recibe el estado existente.
2. El orquestador prepara una sala identificada por el intento de
   admisión, valida el destino principal y reserva capacidad en el
   alternativo. Las reservas temporales consumen el margen de admisión.
3. Se habilita el establecimiento de medios para los dos participantes del
   intento. El núcleo confirma la consulta una vez corroborado el primer
   intercambio cifrado en ambos sentidos, si sigue vigente la reserva.
   El plazo técnico inicial es de 30 segundos desde la reserva con ambos
   clientes disponibles. Identidad de consulta, de intento y de sala
   permiten correlacionar reintentos.
4. Si falla la preparación o vence la reserva, se libera la capacidad
   temporal y, si el pedido sigue vigente, se conserva su posición.
   Una respuesta tardía queda vinculada al intento vencido. Si se
   pierde una respuesta, se consulta el estado del intento antes de
   iniciar otro. La confirmación y la expiración compiten sobre la
   misma reserva.
5. Si falta autoridad para confirmar el turno o el destino de medios,
   se suspenden las admisiones. Las llamadas que conservan sus medios
   siguen en curso. Una reconexión usa la misma consulta y un destino
   de recuperación verificable.

Un pedido desconectado conserva la marca de llegada durante **2 minutos**.
Durante ese plazo el sistema sigue atendiendo los pedidos conectados.
Si el paciente vuelve, recupera su antigüedad entre los pedidos pendientes.
La reincorporación respeta las asignaciones ya confirmadas. Una consulta
confirmada conserva su identidad y su asignación durante **5 minutos desde
la interrupción**. Al vencer el plazo, el núcleo cierra el pedido o la
consulta según su estado y libera la capacidad asociada.
[Requisitos de reconexión](../../requisitos-de-producto.md#alcance-acordado) ·
[Reserva de medios ante una caída de sitio](asignacion-de-servidores-de-medios.md).

### Espera por capacidad de medios

Durante una saturación se aplica el
[plazo de espera aceptado](../aceptado/espera-por-saturacion-de-medios.md).
Si también vence la retención por desconexión, se registra la causa del
primer cierre confirmado.

### Durabilidad de la admisión

Las transacciones de admisión (alta, toma, reserva, confirmación, pausa y
cierre, con su auditoría) usan `synchronous_commit = local`: se confirman
con el WAL del primario y se replican de forma asíncrona. Con un sitio
caído se sigue admitiendo después de la promoción. Se conserva cada
asignación confirmada que exista en el nuevo primario. Si queda una reserva
vigente, solo se confirma con evidencia de medios del mismo intento.
Si falta el evento en el espejo, puede recibirse nueva evidencia antes de
vencer la reserva. Al vencer, el pedido conserva su antigüedad y el médico
queda libre. Si falta la reserva y no hay confirmación concordante, la
sala del intento perdido se cierra y se revocan sus permisos. Se conserva
el pedido que figure en el primario o se pide al paciente iniciar otro
si se perdió. Una asignación posterior conserva su estado. Las escrituras
clínicas confirmadas mantienen la copia remota obligatoria.

### Disponibilidad desde el pedido

El 99,95 % mensual se mide desde la transición a Reservada, con una ventana
de 30 s. Se propone medir además el 99 % de pedidos elegibles con medios
en 15 min desde el primer intento, para hasta 1.000 pedidos/h y dotación
acorde. Se cuenta el pedido una vez con un identificador opaco registrado
en el ingreso. El rechazo, la falta de reserva y el vencimiento sin
medios se computan como incumplimientos. Las sondas externas miden las
interrupciones en que ningún pedido puede llegar al ingreso.

## Verificación

Se prueban dos médicos tomando el mismo pedido, caída del orquestador
entre la reserva y la confirmación, respuesta perdida luego del alta
de medios y respuesta tardía tras vencer la reserva. Debe quedar como
máximo una consulta confirmada, sin capacidad huérfana y con la
antigüedad original para los pedidos devueltos a la espera.
Se pierde a la vez la reserva y el evento de JetStream, con y sin pedido
conservado. Debe cerrarse la sala huérfana y quedar libre el médico anterior
sin afectar una asignación posterior. También se bloquea el ingreso o la
cola y se comprueba el indicador de los pedidos sin reserva.
Se prueba también la reconexión dentro y al vencimiento de cada plazo.
Mientras el paciente está desconectado, los pedidos conectados siguen
avanzando. Una consulta confirmada puede retomarse con la misma asignación
dentro de los 5 minutos. Después del vencimiento se verifica el cierre y
la liberación del lugar o de la asignación.
Con medios saturados, se comprueba el aviso y el cierre a los 15 minutos,
incluida la carrera con una confirmación. Debe quedar un único resultado
y la reserva se libera si el pedido se cierra.
