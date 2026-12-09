# Espera por saturación de medios

## Contexto

Cuando falta capacidad para establecer llamadas nuevas, las consultas
activas y sus reconexiones tienen prioridad. Los pedidos elegibles
conservan el orden de llegada.
[Requisitos de producto](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación).

## Alternativas y elección

Rechazar de inmediato evita acumular pedidos, aunque deja afuera a
personas que podrían entrar si se libera una plaza durante el alta
del desborde. Una cola sin límite conserva el turno a costa de
prolongar la espera durante una saturación sostenida.

Si un pedido sigue sin confirmarse por falta de capacidad de medios a los
**15 minutos desde su ingreso a la cola**, se lo cierra sin atención,
se registra la causa, se avisa al paciente y se libera cualquier
reserva temporal. Los reintentos y las reconexiones conservan la hora
original. El cierre y la confirmación compiten sobre el mismo pedido.
Si la consulta ya fue confirmada, rigen los plazos de reconexión de la
consulta en curso. Si también vence el plazo por desconexión del
pedido, se registra la causa del primer cierre confirmado.
Los 15 minutos son el límite operativo adoptado en
el diseño y requieren validación asistencial y de demanda.

## Consecuencias y verificación

El plazo acota la espera durante la contingencia. Un paciente cuyo
pedido se cerró puede volver a solicitar atención. Con medios saturados
se verifica el aviso y la liberación de capacidad al vencer el plazo.
Ante confirmación concurrente, el resultado final debe ser único,
sea consulta confirmada o pedido cerrado sin atención.
