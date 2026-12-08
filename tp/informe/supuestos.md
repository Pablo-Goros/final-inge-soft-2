# Supuestos

## Carga de espera

La [referencia de carga](../referencias-de-carga.md#1-demanda-habitual-y-pico)
usa 5.000 consultas diarias durante un pico epidémico y supone que el
20 % comienza en la hora de mayor demanda. Como escenario ilustrativo
de espera se ensaya un flujo estable de 1.000 pedidos por hora que
ingresan a la cola. Con esperas medias supuestas de 5, 10 y 15 minutos,
la ley de Little (`L = λW`, conocimiento general) da unas 83, 167 y 250
personas en espera simultánea, respectivamente. Si siguen entrando
pedidos a esa tasa durante cinco minutos sin iniciar nuevas consultas,
se acumulan unos 83 pedidos adicionales antes de considerar abandonos.

Quedan por estimar las llegadas por franja, los médicos disponibles,
la distribución de duración, los abandonos y los reintentos. Esos
datos condicionan el máximo de espera, el límite de pedidos pendientes
y la capacidad del canal de espera.

## Parámetros pendientes de verificar

| Dato o elección | Parte del diseño que condiciona |
|---|---|
| Bitrate para 720p30, fracción de relay TURN y rutas desde las redes cubiertas | Capacidad de medios, reserva por sitio y ubicación de bordes |
| Condiciones de red del ensayo de recuperación y validación asistencial de los plazos de retención | Detección, readmisión y reintentos de reconexión |
| Independencia de energía, tránsito y control de los sitios candidatos | Recuperación intersitio y ubicación del testigo |
| Tipo de VM, cuotas y tiempo de alta de una IaaS nacional | Viabilidad del desborde opcional |
| Capacidad útil por servidor y RPO recuperable de respaldos | Número de hosts y capacidad de red y almacenamiento para cumplir los objetivos |

## Pendientes de datos, seguridad y desarrollo

| Cuestión | Qué condiciona y qué falta |
|---|---|
| Origen de estudios e historia clínica federada | Selección de conectores, capacidad de archivo y recuperación. El bloque de datos debe reconciliar O4 con el alcance propio y confirmar acceso a fuentes, retención y tamaños. |
| Auditoría y lecturas durante fallas | La propuesta permite auditoría diferida en JetStream. Falta acordar qué operaciones pueden responder con réplica atrasada, cómo distinguir firma válida de vigencia y qué garantía requiere la auditoría en el sitio sobreviviente. |
| Firma remota y verificación en farmacias | Confirmar integración, plazos y evidencia del prestador. Validar la carga y el p95 propuesto del portal, y resolver la presentación por QR que propone el bloque de datos. |
| Clientes y compatibilidad criptográfica | Ensayar SFrame y MLS por dispositivo, navegador, códec y transición. La matriz de clientes condiciona el alcance del objetivo de medios. |
| JDK y frameworks | Comparar Java 21 y 25 con la imagen OCI, Spring Boot/Modulith y las librerías de firma fijadas. La elección sigue pendiente. |
