# Plazos de drenaje de medios

## Contexto

El mantenimiento planificado debe conservar las llamadas en curso y
la capacidad de cada núcleo para recuperar hasta 200 consultas si cae
el otro. El drenaje evita asignar salas nuevas al nodo que se va a
actualizar y deja terminar las salas y relays activos.
[Carga y recuperación](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación) · PR-001, pp. 1–2.

## Alternativas y elección

Esperar sin plazo puede demorar parches y dejar capacidad fuera de la
rotación durante más tiempo. Migrar automáticamente al vencer un
plazo reduciría la ventana de mantenimiento a costa de interrumpir
llamadas sanas. Se adopta el siguiente procedimiento por nodo.

- A los **30 minutos** desde el inicio del drenaje, se avisa a
  operaciones si quedan salas o relays activos.
- A los **60 minutos**, si siguen activos, se suspende el lote
  planificado, se reincorpora el nodo si está apto para operar y se
  reprograma el cambio para una franja de menor demanda.
- Una intervención urgente puede anticipar la migración a reservas
  disponibles con autorización registrada de operaciones. Antes de
  retirar un nodo se revalida la reserva de cada núcleo.

## Consecuencias y verificación

Se ensaya una sala con relay que permanezca activa más de 60 minutos.
Se comprueba la alerta, la suspensión del lote y cero cortes atribuibles
al cambio planificado. El escenario urgente se ensaya por separado y
se mide el corte y la proporción de salas recuperadas. La media de diez
minutos de consulta se usa para estimar carga. La distribución observada
del tiempo hasta el último transporte permite evaluar los plazos.
[Despliegue con consultas activas en Puntos críticos](../../latex/secciones/puntos-criticos.tex).
