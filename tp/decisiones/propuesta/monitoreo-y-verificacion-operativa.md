# Monitoreo y verificación operativa

## Contexto

PR-001, pp. 1–2, exige justificar la continuidad y la estabilidad y
describir la operación durante fallas. EXT-001, «Calidad», propone medir
operaciones que completan su función. En la devolución de Campañas SMS,
PR-007 señala que faltó cuantificar la disponibilidad. Las
[metas del informe](../../latex/secciones/atributos-de-calidad.tex) separan los
niveles de servicio de cada función.

## Alternativas

- **Estado de servidores y procesos.** Es económico y detecta caídas y
  saturación. Puede indicar normalidad si el ingreso funciona mientras
  los clientes no reciben medios o el primario dejó de confirmar.
- **Estado de servidores, métricas de cliente y sondas por flujo.** Mide
  qué ve el usuario y permite comparar regiones y transportes. Exige
  operar sondas, distinguir degradación del cliente y cuidar los datos
  que recopila la plataforma.

## Elección

El borrador usa la segunda opción. Las sondas se ejecutan fuera de AMBA
y Córdoba, con rutas y cuentas de prueba, y conservan una vía de aviso
si uno de los dos sitios queda aislado. Cada sitio conserva observación
local de su capacidad y componentes. El cliente aporta estadísticas de
la llamada, el modo de transporte, los congelamientos y su recuperación.
La agregación y los identificadores de diagnóstico se diseñan para
trabajar sin datos clínicos ni contenido de la llamada.

| Flujo | Señal operativa | Evidencia en un ensayo |
|---|---|---|
| Admisión | Pedidos pendientes, antigüedad y asignaciones suspendidas | Dos médicos compiten por un pedido y se confirma una sola asignación |
| Video | Recepción por sentido, jitter, congelamientos, uso de TURN y tiempo de reconexión | Las sondas detectan la caída de un sitio y miden su recuperación aunque el ingreso HTTPS siga sano |
| Escrituras clínicas | Disponibilidad del acuse remoto y mínimos de capacidad de réplica | La pérdida del enlace activa un aviso y las nuevas escrituras permanecen pendientes |
| Recetas | Pendientes de firma y resultados y latencia del portal | La falla del firmador se distingue de una falla en la verificación del portal |
| Despliegue | Reserva por núcleo y cambios en la tasa de operaciones completadas | Una regresión o reserva insuficiente detiene la propagación del cambio |

## Consecuencias y verificación

Los tableros se usan para localizar fallas y para decidir si un canario
puede avanzar. Para evitar alertar solo a partir de un promedio nacional,
las pruebas agrupan por sitio, ruta, tecnología de acceso y transporte de
medios. Un simulacro aísla cada sitio y comprueba que el aviso llega, que
la sonda sigue ejecutándose y que el operador puede distinguir el fallo
de medios de la imposibilidad de confirmar escrituras. Se evaluarán Prometheus y Alertmanager autooperados. Los recolectores
de sitio mantienen métricas localmente; un colector del cliente elimina
identificadores clínicos y deriva métricas agregadas a Prometheus.
Las métricas agregadas de videollamadas se conservan durante 90 días en
el despliegue inicial, según
[protección del tráfico](proteccion-del-trafico.md#tratamiento-de-metadatos).
Las sondas WebRTC usan cuentas, llamadas y medios sintéticos. El
objetivo inicial de ingreso es 99,95 % mensual desde la reserva
confirmada, bajo red cubierta. Quedan por fijar las ventanas de
alerta, el volumen de muestras y el procedimiento si falla el
canal de aviso.
