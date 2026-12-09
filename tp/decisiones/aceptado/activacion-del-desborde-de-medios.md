# Activación del desborde de medios

## Contexto

La plataforma debe recuperar hasta 200 consultas activas con capacidad
propia si cae AMBA o Córdoba. El desborde nacional puede absorber
demanda adicional. Si se usa nube pública, se limita a IaaS.
[Carga y recuperación](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación) ·
[Consigna](../../consigna.md#restricción-de-nube-pública) · PR-001, pp. 1–2.

## Alternativas y elección

Mantener instancias adicionales activas desde el inicio reduce la
latencia de incorporación y suma costo fijo. Pedirlas cuando se agota
el margen traslada todo el tiempo de alta a la cola. Se solicita el
desborde cuando las salas activas en capacidad propia más las reservas
temporales alcanzan el **70 % del límite de admisión con capacidad propia**,
o antes si el crecimiento neto previsto agotaría ese margen durante el
alta. El límite se calcula con los nodos sanos y las rutas elegibles,
respetando la reserva de reconexión.

Con un límite de 200 salas, el 70 % deja 60 plazas libres. Si entran
1.000 pedidos por hora y no se libera capacidad, cinco minutos de alta
representan unos 83 pedidos. Ese escenario justifica activar antes
del umbral fijo. Los cinco minutos son un supuesto a verificar con el
proveedor. [Referencias de carga](../../referencias-de-carga.md#1-demanda-habitual-y-pico).

## Consecuencias y verificación

Se comprueba la capacidad y la conectividad del nodo antes de asignarle
salas. Mientras arranca, la recuperación de las consultas activas tiene
prioridad. Si se agota el margen, se aplica la
[política de espera](espera-por-saturacion-de-medios.md). En el ensayo
se dispara el alta por cada uno de los dos criterios y se mide desde la
solicitud hasta que el nodo puede recibir salas. Con el proveedor
indisponible se verifica que las admisiones nuevas no interrumpan llamadas
ni consuman la reserva de recuperación.
