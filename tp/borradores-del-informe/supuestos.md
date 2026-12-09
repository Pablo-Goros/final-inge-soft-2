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
datos permiten validar el plazo adoptado de 15 minutos para un pedido
que sigue en cola por saturación de medios, el límite de pedidos
pendientes y la capacidad del canal de espera.
[Decisión de espera por saturación](../decisiones/aceptado/espera-por-saturacion-de-medios.md).

## Parámetros pendientes de verificar

| Dato o elección | Parte del diseño que condiciona |
|---|---|
| Bitrate para 720p30, fracción de relay TURN y rutas desde las redes cubiertas | Capacidad de medios, reserva por sitio y ubicación de bordes |
| Condiciones de red del ensayo de recuperación y validación asistencial de los plazos de retención | Detección, readmisión y reintentos de reconexión |
| Independencia de energía, tránsito y operación entre AMBA, Córdoba y el sitio candidato de Gran Mendoza | La caída de un núcleo debe dejar dos votos por clúster. Si se detecta un punto de falla común, hay que cambiar la ubicación o la conectividad del testigo. |
| Cuotas, perfil de VM y alta del desborde IaaS nacional en hasta cinco minutos, como hipótesis | El margen preventivo debe cubrir el tiempo de alta. Si tarda más, hay que adelantar la activación, ampliar la capacidad propia o ajustar la política de admisión. |
| Capacidad útil por servidor y RPO recuperable de respaldos | Número de hosts y capacidad de red y almacenamiento para cumplir los objetivos |
| Distribución de duración de las consultas y de los relays durante el drenaje | La media de diez minutos sirve para estimar carga. Se mide cuánto tarda en terminar el último transporte para validar los plazos de alerta a los 30 minutos y suspensión a los 60. |

[Vista física](vista-fisica.md) · [Despliegue con consultas activas](puntos-criticos.md#despliegue-con-consultas-activas).

## Pendientes de datos, seguridad y desarrollo

| Cuestión | Qué condiciona y qué falta |
|---|---|
| Integración con la Red Nacional de Salud Digital | Completar la inscripción como dominio (Dto. 393/2023), confirmar la cobertura y los perfiles FHIR aplicables y si un dominio puede leer IPS de otros sin aportar los suyos. Probar la federación y la entrega del IPS en el entorno de pruebas del Ministerio. Dimensionar los estudios que ingresan por la carga propia. |
| Firma remota y verificación en farmacias | Confirmar integración, plazos y evidencia del prestador. Validar la carga y el p95 propuesto del portal. |
| Clientes y compatibilidad criptográfica | Ensayar SFrame y MLS por dispositivo, navegador, códec y transición. La matriz de clientes condiciona el alcance del objetivo de medios. |
| JDK y frameworks | Comparar Java 21 y 25 con la imagen OCI, Spring Boot/Modulith y las librerías de firma fijadas. La elección sigue pendiente. |
