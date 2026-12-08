# Conclusión

La arquitectura candidata separa el núcleo clínico del plano de
medios para sostener la llamada ante fallas y desplegar ambos con
ciclos independientes. El diseño prevé un núcleo operativo en AMBA
y otro en Córdoba, cada uno capaz de sostener las 200 consultas
activas de referencia. La reconexión recupera la sala en un destino
de reserva y mantiene la identidad de la consulta. Las escrituras
clínicas se confirman si existe una copia durable en ambos sitios.

El costo de la continuidad es mantener capacidad reservada y
aceptar escrituras clínicas pendientes cuando se pierde la copia
remota. La alternativa IaaS nacional amplía la capacidad por encima
del pico cubierto si supera las verificaciones de infraestructura
y red. La [vista física](vista-fisica.md) distingue el cálculo de carga,
los escenarios de prueba y los valores por verificar.

Quedan por cerrar las condiciones de red cubiertas, la capacidad
útil por servidor, la validación del tercer sitio y las dependencias
externas que requieren validación de los bloques de
datos y seguridad. [Supuestos y pendientes](supuestos.md).
