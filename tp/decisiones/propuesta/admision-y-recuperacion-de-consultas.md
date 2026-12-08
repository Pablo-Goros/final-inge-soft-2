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

Un pedido desconectado conserva la marca de llegada durante dos
minutos. Durante ese plazo el sistema sigue atendiendo los pedidos
conectados. Si el paciente vuelve, recupera su antigüedad entre los
pedidos pendientes. La reincorporación no altera asignaciones ya
confirmadas. Los plazos
de reconexión de espera y llamada son hipótesis distintas. La representación
de la reserva de medios durante la caída de un sitio se desarrolla en la
[propuesta de asignación](asignacion-de-servidores-de-medios.md).

## Verificación

Se prueban dos médicos tomando el mismo pedido, caída del orquestador
entre la reserva y la confirmación, respuesta perdida luego del alta
de medios y respuesta tardía tras vencer la reserva. Debe quedar como
máximo una consulta confirmada, sin capacidad huérfana y con la
antigüedad original para los pedidos devueltos a la espera.
