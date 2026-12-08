# Vista física

[Figura de sitios y reserva](../recursos/sitios-y-reserva.md).

## Sitios y cobertura de la reserva

AMBA y Córdoba tienen operadores independientes y ambos cursan video en
operación normal. El pico de 200 consultas activas equivale a 400
participantes. Al caer cualquiera de los dos sitios, la capacidad
del otro núcleo debe sostener hasta 200 consultas en total, contando
las que siguen activas y las que se recuperan. Se dimensiona cada núcleo
para esa carga completa. Con 100 salas en cada uno antes del corte,
el sobreviviente incorpora 100 adicionales. Contar capacidad de los
bordes reduciría la reserva propia de cada núcleo y la haría depender
de disponibilidades y rutas adicionales. Se dimensionan por
separado servidores de medios, ancho de banda por ruta y conexiones y
reintentos de señalización. La capacidad habitual, la reserva y el
desborde de video se alojan en Argentina. La ubicación del testigo de
quórum se evalúa por su independencia ante fallas.
[Requisitos de producto](../requisitos-de-producto.md#carga-de-referencia-y-recuperación) · [Propuesta de continuidad](../decisiones/propuesta/despliegue-geografico-y-continuidad.md).

Se propone alojar hardware propio en **colocation** para operar el núcleo
clínico y la capacidad de medios comprometida. Los operadores del
alojamiento aportan energía, climatización, conectividad e intervención
física. El equipo conserva el control del hardware, las claves y el
software. La red de bordes se amplía según demanda y mediciones desde
redes objetivo. El desborde puede sumar SFU y TURN autooperados sobre
IaaS argentina tras verificar recursos, cuotas y tiempo de alta. Un
diseño solo con colocation simplifica la operación y evita esa
dependencia, con más capacidad ociosa o más espera al superar el pico.
[Propuesta de infraestructura](../decisiones/propuesta/plataforma-de-infraestructura.md) · PR-001, pp. 1–2 · PR-003, §4.2.1.

La prueba de capacidad aísla AMBA y Córdoba por separado bajo el pico
acordado, con los bordes y el desborde indisponibles. Para cada llamada
afectada con clientes y rutas utilizables, se mide el intervalo entre
la pérdida de medios y su reanudación en ambos sentidos. Los criterios
propuestos son p95 ≤ 10 s y ningún corte mayor a 30 s, incluyendo en
el resultado las llamadas que hayan vencido o no reconecten. Quedan
pendientes los presupuestos de red y el número de servidores por sitio. La carga de espera se
estima en [Supuestos](supuestos.md#carga-de-espera).

## Presupuesto inicial de video

El perfil de diseño es **720p a 30 fps por sentido** en operación
nominal y después de recuperar la carga. Full HD usa capacidad
adicional y se reduce si hace falta liberar margen. Con un ejemplo
de **2 Mbps de video por sentido**, las 200 consultas suman
**800 Mbps de ingreso y 800 Mbps de egreso** agregados en los SFU,
antes de audio, capas adicionales, retransmisiones y sobrecarga.
Cada relay TURN agrega un trayecto y carga de procesamiento y red.
El bitrate del perfil, la fracción TURN y la capacidad por servidor
se miden antes de cerrar el dimensionamiento.
[Propuesta de topología](../decisiones/propuesta/topologia-de-transmision-de-video.md) · PR-001, pp. 1–2.

## Plataforma de ejecución y operación

[Figura de despliegue de núcleos](../recursos/despliegue-de-nucleos.md).

Los servidores dedicados de medios ejecutan mediasoup para reenviar
pistas WebRTC y coturn para las rutas que requieren relay. Los
servicios del núcleo se aíslan por función y red en VMs KVM. La
propuesta usa contenedores OCI administrados con Podman y systemd.
Se compara con Kubernetes autooperado, que automatiza parte de la
reposición a cambio de otro plano de control. En hosts con capacidad
y rutas asignadas de antemano, la opción con systemd exige verificar
el inventario, la reposición y el drenaje en el pipeline. En un
desborde IaaS habilitado, SFU y TURN se ejecutarían en VMs con
cómputo y red validados para el perfil.

HAProxy encamina HTTPS y WSS al proceso del sitio. Los clientes
conocen los dos ingresos nacionales y pueden probar el alternativo
al perder su conexión. La señalización devuelve el destino concreto
de medios. La llamada intercambia WebRTC con ese SFU, por UDP cuando
ICE establece la ruta directa o mediante coturn cuando necesita
relay. El cifrado de extremo a extremo se mantiene en los dos casos.
Así el balanceo de conexiones de ingreso y la asignación de salas
quedan a cargo de componentes distintos.

El clúster clínico se diseña sobre PostgreSQL y Patroni autooperados.
Un primario confirma cada escritura clínica con acuse durable del
otro núcleo. El candidato a promoción necesita quórum de control y
evidencia de aislamiento del primario anterior. El testigo es un
votante adicional de etcd que replica estado de coordinación. Cuyo
es el tercer sitio candidato. Su selección exige comprobar que la
energía, el tránsito y la operación sean independientes de AMBA y
Córdoba. La pérdida de un núcleo debe dejar dos de los tres votos
alcanzables. Si el sobreviviente pierde también el testigo, queda
bloqueada la promoción automática. Cada sitio candidato también
alberga un votante del etcd de medios. Ese clúster conserva el destino,
la reserva y la generación de cada sala con identificadores opacos.
La caída del control clínico queda aislada del consenso de medios.
[Propuesta de topología](../decisiones/propuesta/topologia-de-transmision-de-video.md) · [Propuesta de despliegue](../decisiones/propuesta/orquestacion-y-despliegue.md) · [Propuesta de continuidad](../decisiones/propuesta/despliegue-geografico-y-continuidad.md).

Los sitios conservan respaldos propios de la base y un archivo
continuo de WAL. Se mantiene una copia cifrada aislada de las
credenciales de operación. Capacidad y velocidad de restauración se
calculan con el volumen efectivo de la base para verificar el objetivo
de 4 horas. Los objetos de estudios se estiman por separado.

La telemetría incluye sondas externas a los dos núcleos y observación
local. Se evalúan Prometheus y Alertmanager autooperados para recolectar y
notificar. Las sondas establecen llamadas WebRTC de prueba y los
avisos distinguen la pérdida de medios, la saturación de
admisiones, la falta de acuse remoto y las fallas de integración.
[Propuesta de monitoreo](../decisiones/propuesta/monitoreo-y-verificacion-operativa.md).

### Inventario de despliegue por zona

| Zona y plataforma | Componentes y conexiones | Condición de capacidad |
|---|---|---|
| Ingreso clínico en cada núcleo, VMs KVM | HAProxy para HTTPS y WSS. Encaminamiento a la API clínica, la señalización o al ingreso alternativo durante una falla. | Par de instancias como propuesta. Se mide la reconexión de hasta 400 participantes más la actividad de espera. |
| Núcleo de aplicaciones en cada sitio, VMs KVM con OCI | API clínica, señalización, orquestador, publicador del outbox y, según la propuesta de identidad, Keycloak. NATS para mensajes y JetStream para eventos durables. | Reservar CPU, conexiones y margen de colas para el funcionamiento con un solo núcleo. Separar roles y credenciales. |
| Zona de farmacia, VMs con ingreso HTTPS propio | Portal y rol de validación. La consulta de evidencia y la auditoría usan permisos restringidos. | Estimar las validaciones con un perfil propio y ensayar saturación sin compartir el presupuesto de la API clínica. |
| Datos de cada núcleo, hosts o VMs KVM en zona restringida | PostgreSQL y Patroni, con tráfico SQL y replicación por TLS. Almacenamiento de objetos para estudios según la propuesta del bloque de datos. Archivo WAL y copia aislada. | Se proponen dos nodos de base por núcleo. El candidato a promoción debe conservar el último acuse remoto confirmado. Capacidad de disco y red según volumen y restauración. |
| Coordinación en AMBA, Córdoba y Cuyo, VMs | Un votante por sitio del etcd clínico y otro del etcd de medios, con redes y credenciales separadas y mTLS. | Cada clúster opera con dos de sus tres votos. Se ensayan pérdida de sitio y pérdida del enlace entre núcleos. |
| Medios en cada núcleo, hosts dedicados | mediasoup y coturn. Control de salas por mensajería autenticada. WebRTC al SFU anunciado o relay TURN por UDP, TCP o TLS según la red del cliente. | 200 consultas a 720p30 por núcleo, más margen operativo para retirar un host durante mantenimiento. |
| Sondas externas y observación local | Sondas WebRTC, métricas de cliente y sitio, colectores de Prometheus y Alertmanager como base candidata. | Las alertas y sondas deben poder informar durante el aislamiento de un núcleo. |

### Dimensionamiento de medios por núcleo

Se usa el mismo caso para AMBA y Córdoba. Para `N` consultas y un
bitrate de video `b` por participante, el tráfico agregado del SFU es
`2 × N × b` tanto de ingreso como de egreso. Se ensayan tres valores
ilustrativos de `b`, sin audio, capas adicionales, retransmisiones
ni sobrecarga de transporte.

| Consultas por núcleo | Bitrate por sentido | Video en cada dirección del conjunto de SFU |
|---:|---:|---:|
| 200 | 1,5 Mbps | 600 Mbps |
| 200 | 2 Mbps | 800 Mbps |
| 200 | 3 Mbps | 1,2 Gbps |

Para dimensionar el acceso de Internet se suma la carga real de audio
y protocolos, y se comprueba la capacidad bidireccional de cada ruta
que deba quedar disponible tras una falla. Para dimensionar la red
interna se agrega el tráfico del trayecto TURN a SFU cuando corren en
hosts diferentes. Se ensayan clientes con ruta directa y la proporción
máxima cubierta de conexiones por TURN/TLS. El tráfico de estudios
usa los mismos accesos de los participantes, por lo que el ensayo
incluye cargas concurrentes de estudios.

La capacidad útil por host se obtiene midiendo sesiones a 720p30
mientras se mantienen los umbrales de CPU por *worker*, paquetes por
segundo, ancho de banda y calidad de recepción. Como condición para
retirar un host por mantenimiento, la suma de capacidad útil de los
otros hosts del núcleo debe seguir alcanzando 200. Por ejemplo, si
un ensayo habilitara 100 salas útiles por host, tres hosts en cada
núcleo permitirían retirar uno y conservar capacidad para 200. El
ensayo con TURN, la instalación de red, el reparto de *workers* y
el inventario final quedan por determinar.

[Capacidad de asignación](../decisiones/propuesta/asignacion-de-servidores-de-medios.md) · [mediasoup, documentación de escalado](https://mediasoup.org/documentation/v3/scalability/).
