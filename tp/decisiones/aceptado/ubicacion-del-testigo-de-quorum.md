# Ubicación del testigo de quórum

## Contexto

El etcd clínico coordina la promoción del primario y el etcd de medios
coordina la asignación de salas. Cada clúster requiere dos de sus
tres votos para actualizar su estado. Al perder un núcleo, el
sobreviviente necesita alcanzar el tercer voto.
[Documentación de etcd](https://etcd.io/docs/v3.6/faq/#does-etcd-work-in-cross-region-or-cross-data-center-deployments).

## Alternativas y elección

Un voto en cada núcleo, con dos votos en total, exigiría que ambos
estuvieran disponibles. Un segundo voto en uno de los núcleos solo
cubriría la caída del otro. Se elige **Gran Mendoza (Cuyo)** para buscar
el tercer colocation nacional. Se aloja allí un votante por clúster,
en VMs con redes y credenciales separadas. Los votantes almacenan
estado de coordinación. Las réplicas clínicas y las claves de
plataforma se alojan en los núcleos.

## Consecuencias y verificación

El establecimiento se selecciona después de verificar que las rutas
físicas, los operadores, el tránsito, la energía y el acceso operativo
sean independientes de AMBA y Córdoba. Se corta cada sitio por
separado y se verifica que queden dos votos alcanzables en cada clúster.
Se mide la latencia de coordinación y se comprueba el objetivo de
recuperación de medios durante la caída de un núcleo. Si el sobreviviente
pierde también al testigo, la promoción automática se bloquea. Si el
establecimiento incumple los criterios, se busca otro sitio nacional
que pase los mismos ensayos.
[Carga y recuperación](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación).
