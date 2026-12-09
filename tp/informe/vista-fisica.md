# Vista física

[Figura de sitios y reserva](../recursos/sitios-y-reserva.md).

## Sitios y cobertura de la reserva

AMBA y Córdoba tienen operadores independientes y ambos cursan video en
operación normal. El pico de 200 consultas activas equivale a 400
participantes. Al caer cualquiera de los dos sitios, la capacidad
del otro núcleo debe sostener hasta 200 consultas en total, contando
las que siguen activas y las que se recuperan. Se dimensiona cada núcleo
para esa carga completa. Con 100 salas en cada uno antes del corte,
el sobreviviente incorpora 100 adicionales. En un esquema activo-pasivo
la caída del sitio primario obliga a recuperar sus salas al mismo tiempo
y el sitio pasivo se ejercita menos. Operar ambos núcleos mantiene en uso
las dos rutas y deja en curso las salas del sobreviviente. Contar los
bordes para cubrir la reserva reduciría el hardware en los núcleos a
costa de depender de su capacidad y conectividad durante una falla.
Se reserva el pico completo por núcleo, con mayor costo fijo, para
cubrir la pérdida de cualquiera de los dos sitios aun si los bordes
o el desborde están indisponibles. Se dimensionan por separado los
servidores de medios, el ancho de banda por ruta y la ráfaga de
conexiones y reintentos de señalización. La capacidad habitual, la reserva y el
desborde de video se alojan en Argentina. La ubicación del testigo de
quórum se evalúa por su independencia ante fallas.
[Requisitos de producto](../requisitos-de-producto.md#carga-de-referencia-y-recuperación) · [Propuesta de continuidad](../decisiones/propuesta/despliegue-geografico-y-continuidad.md).

| Decisión de emplazamiento | Alternativa y motivo | Condición para sostenerla |
|---|---|---|
| AMBA y Córdoba con operadores distintos | Dos instalaciones en una misma área simplificarían el acceso operativo y podrían compartir rutas, energía o un incidente regional. Dos ciudades dan margen para separar esos riesgos. AMBA y Córdoba son las ubicaciones acordadas para dimensionar el borrador. | La ciudad y el nombre del operador solo identifican candidatos. Hay que verificar por dónde entra la fibra, qué proveedor transporta el tráfico y qué energía y personal de intervención comparten. También se mide el RTT entre sitios antes de cerrar la replicación. |
| Núcleo, medios habituales y reserva bajo control propio | Contratar capacidad de recuperación al momento del incidente reduciría el costo fijo, pero el alta y la cuota serían dependencias justo cuando se necesita recuperar salas. Dejar la reserva instalada permite ensayar el mismo hardware y la misma red que se usarán al fallar el otro sitio. | El reparto de 100 salas por sitio es un ejemplo, no un límite normal. El ensayo debe cubrir un reparto desigual y la pérdida de cada sitio. El hardware, los enlaces y los contratos de intervención se cotizan por separado. |
| Continuidad de la llamada y de la escritura con mecanismos distintos | Mantener datos y medios activo-activo con la misma regla simplificaría el esquema general, pero admitir dos escritores simultáneos introduce conflictos en turnos y observaciones. La sala de medios puede cambiar de destino mientras la escritura clínica exige su acuse remoto. | Se corta el enlace entre sitios con ambos vivos. Se verifica que las llamadas sanas puedan seguir y que no aparezcan dos primarios ni confirmaciones sin copia remota. |

Se propone alojar hardware propio en **colocation** para operar el núcleo
clínico y la capacidad de medios comprometida. Los operadores del
alojamiento aportan energía, climatización, conectividad e intervención
física. El equipo conserva el control del hardware, las claves y el
software. Construir un datacenter propio daría más control sobre
las instalaciones y obligaría al equipo a operar la redundancia de
energía, red y climatización. Alojar todo en IaaS facilitaría
incorporar máquinas, pero exigiría demostrar independencia de sitios
y un esquema equivalente de custodia física de claves. El antecedente
de Liquidación de Haberes sustenta contratar por SLA redundancia
física y tiempos de intervención. En ese caso se aceptó una réplica
asíncrona fuera del sitio. Para la telemedicina se prioriza conservar
las escrituras confirmadas y tener capacidad de video operativa en
ambos núcleos.
[Propuesta de infraestructura](../decisiones/propuesta/plataforma-de-infraestructura.md) · PR-001, pp. 1–2 · PR-003, §§4.2.1, 4.2.6 y 9.1.2.

### Bordes y desborde nacional

Instalar nodos en todas las regiones desde el inicio podría acortar
algunas rutas y obligaría a mantener servidores y credenciales incluso
donde el tránsito a los núcleos ya satisface los objetivos. Se agregan
bordes cuando mediciones desde las redes objetivo, o la demanda
regional, muestran el beneficio. Se mide el trayecto de ambos
participantes porque acercarse a uno puede alejarse del otro.

Ampliar solo mediante capacidad fija de colocation simplificaría
la operación y exigiría compra anticipada o dejaría más pedidos en
espera al superar el pico. Se conserva el desborde IaaS nacional
para demanda adicional. La candidata de Buenos Aires ofrece VMs EC2,
disco de bloque EBS gp2 y red VPC con salida local. El equipo operaría
SFU, TURN y el túnel con software propio. La reserva permanece en los
núcleos porque una caída de la región padre puede impedir el alta de
VMs de desborde. La incorporación exige medir cuotas, tiempo de alta
y funcionamiento de ICE y TURN con el mapeo IPv4 1:1. Un servicio de
medios gestionado queda excluido por la restricción de PR-001, p. 1.
[Propuesta de infraestructura](../decisiones/propuesta/plataforma-de-infraestructura.md#candidata-iaas-para-desborde) · [AWS, recursos de la zona](https://aws.amazon.com/es/about-aws/global-infrastructure/localzones/features/) · [AWS, IPv4 y NAT](https://docs.aws.amazon.com/vpc/latest/userguide/VPC_Internet_Gateway.html).

| Decisión de borde o desborde | Por qué frente a otra opción | Qué falta comprobar |
|---|---|---|
| Borde regional de medios | Dar al borde también capacidades clínicas permitiría funcionar de forma aislada, pero agregaría datos sensibles y posibles escritores en más sitios. Limitarlo a medios acorta el trayecto cuando aporta valor y restringe los datos y credenciales que recibe. | Sondas desde los accesos reales y ensayo de reasignación si cae el borde. Medir el costo operativo por región. |
| Solicitar el desborde antes de agotar la capacidad propia | Solicitarlo recién al agotar la capacidad deja los pedidos esperando durante el alta. Se solicita al 70 % del límite de admisión con capacidad propia, o antes si se prevé agotar el margen durante su alta. | Se ensaya un tiempo de alta de hasta 5 minutos. Las reconexiones tienen prioridad y se mide el cierre sin atención cuando un pedido sigue bloqueado por capacidad a los 15 minutos desde que ingresó. |
| Medir el RTT para elegir un SFU elegible | Usar solo GeoIP es más simple, pero la IP pública del acceso móvil puede corresponder al punto de salida del operador y no al camino más corto. Se miden rutas de ambos participantes y se filtra por residencia, salud y capacidad antes de elegir. | Como hipótesis se evalúan p95 de 40 ms en capacidad propia y 80 ms en desborde. Se miden por separado el RTT por tramo, la demora boca a oído y las rutas de borde. |
| Un SFU por sala en el despliegue inicial | Encadenar SFU permitiría conectar a cada participante a su borde, a cambio de un trayecto intermedio, más estado y más puntos de falla. | Se mide el trayecto entre clientes y la recuperación al perder un nodo. Si una medición posterior justifica la cascada, se evaluará cómo proteger el enlace entre SFU. |
| Zona local de Buenos Aires `us-east-1-bue-1a` | Usar directamente la región padre ampliaría las opciones de cómputo, pero pondría los medios fuera de Argentina. La zona local permite una salida pública en el país y mantiene una dependencia del plano de control de la región padre. | Es una candidata nacional, sin adjudicación ni capacidad certificada. Se ensayan el trayecto de datos y, por separado, la disponibilidad del alta durante una interrupción del plano de control. |
| VM EC2 con EBS gp2 para arrancar | Una plataforma gestionada de contenedores simplificaría la operación y queda fuera de la consigna. Una VM permite ejecutar la misma imagen OCI que en capacidad propia. gp2 es el disco de bloque publicado para la zona y se limita al sistema y sus componentes de medios. | No hay tipo concreto de VM elegido. Se comparan familias disponibles, CPU por *worker*, red, cuotas y tiempo de arranque. El disco del nodo de medios no aloja datos clínicos. |
| Subred pública, ruta de salida local, grupo de seguridad e IPv4 por nodo | Pasar todos los medios por un balanceador compartido ocultaría el destino y agregaría otro punto de tránsito. La IP por VM y el mapeo 1:1 permiten anunciar el destino específico y limitar su entrada por protocolos y puertos. | Se ensaya el anuncio de direccionamiento, candidatos ICE, TURN/TLS y reconexión. En el plan de infraestructura se comprueba la lista de recursos admitidos por PR-001, p. 1. |
| Credenciales de arranque por nodo y de vida acotada | Una credencial fija incluida en todas las imágenes simplificaría el alta y permitiría que un nodo comprometido afecte al resto. La propuesta usa un permiso de arranque de un solo uso para obtener la credencial del propio nodo. | Se ensaya el alta con el gestor de secretos indisponible y la revocación de un nodo. El permiso no debe servir para acceso clínico ni para inscribir otro nodo. |

[Propuesta de infraestructura](../decisiones/propuesta/plataforma-de-infraestructura.md) · [Propuesta de orquestación](../decisiones/propuesta/orquestacion-y-despliegue.md) · [AWS, ubicación y región padre](https://docs.aws.amazon.com/local-zones/latest/ug/available-local-zones.html#south-america) · [AWS, salida local por Internet Gateway](https://docs.aws.amazon.com/local-zones/latest/ug/local-zones-connectivity-igw.html).

Con un límite de admisión de 200 salas, el 70 % equivale a 140, incluidas
las reservas temporales de admisión. Quedan 60 plazas. A 1.000 pedidos
por hora y sin cierres, la demanda puede crecer en unas 83 plazas
durante los 5 minutos de alta propuestos. En ese ensayo se solicita
el desborde antes del 70 %. Durante el arranque se protege la
capacidad de recuperación y se mide la espera de pedidos nuevos.
[Activación del desborde](../decisiones/aceptado/activacion-del-desborde-de-medios.md) ·
[Espera por saturación](../decisiones/aceptado/espera-por-saturacion-de-medios.md).

### Verificación de capacidad y continuidad

La prueba de capacidad aísla AMBA y Córdoba por separado bajo el pico
acordado, con los bordes y el desborde indisponibles. Para cada llamada
afectada con clientes y rutas utilizables, se mide el intervalo entre
la pérdida de medios y su reanudación en ambos sentidos. Los criterios
propuestos son p95 ≤ 10 s y ningún corte mayor a 30 s, incluyendo en
el resultado las llamadas que hayan vencido o no reconecten. El
p95 describe la recuperación de la mayoría de las salas. El
máximo acota cuánto puede esperar la llamada que tarda más. Son
hipótesis de ensayo. Quedan pendientes los presupuestos de red y el número de servidores por sitio.
La carga de espera se estima en [Supuestos](supuestos.md#carga-de-espera).

## Presupuesto inicial de video

El perfil de diseño es **720p a 30 fps por sentido** en operación
nominal y después de recuperar la carga. Es un perfil HD para las
dos partes de la consulta y reduce el presupuesto de subida y de
reserva frente a dimensionar 1080p para todas las llamadas. Un
perfil nominal asimétrico limitaría a un participante aun con
ambos enlaces sanos. La adaptación por sentido permite degradar
la imagen que depende del enlace con problemas. Full HD aprovecha
capacidad adicional cuando hay margen. Los estudios de alta
resolución se transfieren para su visor con prioridad inferior a
los medios. Con **2 Mbps de video por sentido**, las 200 consultas suman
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
Kubernetes autooperado aportaría reposición y actualizaciones por
lotes. Para el SFU, que requiere hosts, interfaces y direcciones
específicas, el planificador agrega un plano de control con poco
margen para mover una sala activa. Usarlo solo para la API clínica
preservaría el acceso directo a medios, con dos modelos de
operación por sitio. Podman y systemd conservan un empaquetado
común para núcleo, bordes y desborde. KVM permite aislar redes
y roles clínicos sin instalar un servidor físico por servicio. Los
medios se ubican en hosts dedicados para reservar CPU y red y conservar
transportes durante el drenaje. La opción elegida exige automatizar
y ensayar la reposición, el inventario y el drenaje. En un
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

Resolver la conmutación solo por DNS simplificaría el cliente,
pero las direcciones cacheadas podrían prolongar el corte. La
lista de ingresos nacionales permite probar el alternativo sin
esperar el TTL y exige distribuirla autenticada y mantenerla
actualizada. Repartir UDP genéricamente en el balanceador, por
su parte, podría enviar flujos de una sala a distintos SFU.
La señalización devuelve el destino registrado para esa sala y
HAProxy distribuye conexiones HTTPS y WSS. Se ensaya la pérdida
de un ingreso con DNS cacheado y se comprueba que ambos clientes
recuperen la sala en el mismo SFU.
[Propuesta de balanceo](../decisiones/propuesta/balanceo-de-senalizacion.md) · PR-005, devolución de Clases Virtuales.

### Empaquetado, red de ingreso y mantenimiento

| Decisión de implementación | Comparación y motivo | Condición o prueba |
|---|---|---|
| Sistema base común e imágenes OCI por unidad | Una imagen de VM por servicio aísla despliegues y obliga a reconstruir cada sistema base ante un parche. Instalar binarios a mano deja espacio para diferencias entre hosts. Un sistema base común, con aplicaciones en OCI, permite actualizar por separado el soporte de ejecución y cada aplicación. | `mkosi`, sistema inmutable y arranque verificado son candidatos del bloque de despliegue. Se prueba instalar, reemplazar y volver a una imagen conocida en hosts propios y VMs. |
| Podman con Quadlet y systemd | Lanzar contenedores desde scripts imperativos dificulta reproducir reinicios y dependencias. Quadlet declara las unidades y usa systemd para su ciclo de vida. El equipo asume la reposición entre hosts y la coordinación del drenaje. | Se reinicia un host de preproducción y se comprueba el arranque controlado. Se valida que la versión que ejecuta corresponde al digest aprobado. |
| Imagen firmada fijada por digest y registro propio | Una etiqueta mutable facilita publicar una versión, pero dos nodos podrían recuperar imágenes diferentes con el mismo nombre. Fijar el digest permite saber qué se probó y volver a esa versión. La firma permite rechazar un artefacto fuera del pipeline. | El costo es mantener el registro, las claves de firma y su disponibilidad. Se prueba el rechazo de imágenes modificadas y el reacceso a la versión anterior. |
| OpenTofu y Ansible como candidatos | Provisionar desde una consola y configurar hosts manualmente facilita un primer ensayo, pero oculta diferencias entre los núcleos. OpenTofu permite revisar el plan de VMs, discos y redes. Ansible aplica configuración y procedimientos reproducibles a las distintas clases de host. | Se compara el inventario real con el declarado, se ejecuta el procedimiento en ambos sentidos y se rechaza cualquier recurso de nube fuera de IaaS. |
| Ingresos HTTP y WSS en HAProxy con redundancia por sitio | Un solo proxy reduciría la operación y se convertiría en punto único de entrada. Un balanceador gestionado aligeraría esa tarea, pero queda fuera de la consigna si se usa nube pública. Dos instancias y direcciones virtuales son la propuesta para tolerar una falla local. | Quedan por validar el soporte de red de las direcciones virtuales y la elección de keepalived. Se corta el proxy activo con conexiones WSS abiertas y se mide la reconexión. |
| `leastconn` para WSS e ingreso inicial por sitio | La rotación simple de solicitudes reparte aperturas, pero deja cuentas distintas de conexiones activas cuando las WSS duran tiempos diferentes. El hash fijo por sala concentraría carga y complicaría mover clientes al drenar. `leastconn` reparte por conexiones activas entre nodos que consultan estado común. | Requiere validar identidad y estado al reconectar en otro nodo. Se ensaya una ráfaga de reconexiones y se mide su distribución. |
| PowerDNS propio para el ingreso inicial y lista autenticada para conmutar | Anycast propio podría cambiar la ruta sin esperar DNS, pero exige coordinación de BGP y puede afectar conexiones establecidas. PowerDNS da un punto de entrada autooperado. La lista de ingresos permite recuperar la WSS durante un corte sin exigir que la caché DNS expire. | Se valida independencia de los DNS, coherencia de la lista y recuperación con una dirección almacenada. GeoIP es una ayuda de ingreso, no la medición con la que se decide el SFU. |
| HTTPS y WSS protegidos, y conexiones internas autenticadas | UDP balanceado de forma genérica no conserva el destino de una sala. Para el control se usan HTTPS y WSS para intercambios autenticados y persistentes. Para medios se anuncia la IP y el puerto del SFU, con TURN/TLS si ICE necesita relay. Entre servicios, mTLS identifica al interlocutor aun dentro de una red propia. | Se verifica reconexión de WSS, ruta directa y relay con UDP bloqueado. Se prueba por separado el cifrado por cuadro y la denegación de conexiones a otra zona. |
| Drenaje para medios, reemplazo por lotes para señalización y azul-verde como candidato clínico | Reiniciar un SFU termina los transportes, de modo que se deja concluir la sala salvo urgencia. La señalización puede reconectar a otra instancia y admite lotes. Mantener dos versiones clínicas durante una transición facilita retroceder ante un error, a costa de capacidad y esquemas compatibles. | Se mide mantenimiento sin perder reserva y se simula la reversión clínica. Para componentes con estado se prueba actualizar réplicas de a una sin perder quórum o romper la replicación. |

[Propuestas de orquestación](../decisiones/propuesta/orquestacion-y-despliegue.md) · [Balanceo de señalización](../decisiones/propuesta/balanceo-de-senalizacion.md) · [Protección interna](../decisiones/propuesta/proteccion-del-trafico.md) · EXT-001, «Patrones a Nivel de Infraestructura» · [Podman, unidades Quadlet](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html).

### Persistencia, quórum y respaldo

El clúster clínico se diseña sobre PostgreSQL y Patroni autooperados.
Un esquema con varios escritores permite aceptar operaciones en
más de un sitio y exige coordinar transacciones o reconciliar
conflictos sobre pedidos y registros clínicos. Con un único escritor
y réplica asíncrona, las escrituras se confirman con menor latencia,
pero la pérdida del primario puede alcanzar observaciones ya
confirmadas. Para el volumen previsto se prioriza conservar esas
escrituras mediante un primario único con réplica síncrona. Patroni
coordina la promoción de una réplica elegible en una falla cubierta,
con un procedimiento manual para fallas fuera de ese escenario.
Un primario confirma cada escritura clínica con acuse durable del
otro núcleo. El candidato a promoción necesita quórum de control y
evidencia de aislamiento del primario anterior. El testigo es un
votante adicional de etcd que replica estado de coordinación. El tercer
colocation se ubica en Gran Mendoza (Cuyo), con una VM por clúster.
La contratación exige comprobar que las rutas físicas, la energía,
el tránsito y la operación sean independientes de AMBA y Córdoba.
La pérdida de un núcleo debe dejar dos de los tres votos
alcanzables. Si el sobreviviente pierde también el testigo, queda
bloqueada la promoción automática. Cada sitio candidato también
alberga un votante del etcd de medios. Ese clúster conserva el destino,
la reserva y la generación de cada sala con identificadores opacos.
Con votos únicamente en los dos núcleos, una partición dejaría la
promoción automática sin una mayoría independiente. Alojar el
tercer voto en una zona que comparte energía o rutas con AMBA o
Córdoba arriesga perderlo junto con el núcleo. Cuyo ofrece una
ubicación candidata que debe demostrar esa independencia. Separar
los etcd desacopla los cambios de destino de medios del mantenimiento
del control clínico. A cambio, hay que operar dos quórums, probar
sus dependencias comunes y medir la latencia de confirmación entre
sitios.
[Ubicación del testigo](../decisiones/aceptado/ubicacion-del-testigo-de-quorum.md) · [Propuesta de continuidad](../decisiones/propuesta/despliegue-geografico-y-continuidad.md) · EXT-001, secciones «Bases de Datos» y «Escalamiento de Bases Relacionales» · [Patroni, modos de replicación](https://patroni.readthedocs.io/en/latest/replication_modes.html).

Los sitios conservan respaldos propios de la base y un archivo
continuo de WAL. Una réplica también reproduce un borrado válido
en el primario y una copia periódica deja expuestos los cambios
desde la última captura. Combinar el respaldo con WAL permite
elegir un punto anterior a la corrupción. Una copia cifrada y
aislada de las credenciales de operación reduce el riesgo de que
el mismo incidente afecte al original y al respaldo. El costo
incluye almacenamiento, custodia de claves y ensayos. Capacidad
y velocidad de restauración se
calculan con el volumen efectivo de la base para verificar el objetivo
de 4 horas. Los objetos de estudios se estiman por separado.

| Decisión de persistencia o coordinación | Por qué se prefiere | Cómo se contrasta |
|---|---|---|
| Dos nodos PostgreSQL por núcleo como propuesta | Con uno por sitio se logra una copia remota, pero perder un servidor dejaría al sitio sin recambio local. El segundo nodo permite preparar mantenimiento y reemplazar una instancia. Agrega cómputo y disco, y solo cuentan para confirmar escrituras los acuses de otro sitio. | Se prueban por separado pérdida de nodo y corte WAN. Un acuse de una réplica local no debe presentarse como protección ante pérdida del sitio. Cantidad y tamaño se validan con el ensayo. |
| Enrutar las operaciones al sitio del primario | Cruzar la WAN por cada consulta SQL encadenaría demoras de red dentro de una petición. Enrutar al proceso clínico junto al primario agrupa esos accesos. El servicio de ingreso depende de una señal fiable del primario vigente. | Se mide la latencia antes y después de cambiar primario. En una partición se comprueba que el ingreso deje de anunciar al escritor anterior. |
| Promoción automática con quórum e aislamiento del primario anterior | La decisión exclusivamente manual protege contra acciones precipitadas y alarga la respuesta a una caída simple. Promover solo porque se perdió un latido puede dejar dos escritores vivos. Se automatiza el caso en que el candidato conserva el acuse y se prueba que el otro primario queda aislado. | Si falta quórum, se deja suspendida la promoción automática. Cualquier recuperación manual depende de acreditar aislamiento y consistencia. |
| Gran Mendoza para un voto de cada clúster | Dos votos, uno por núcleo, exigirían ambos para decidir. Ubicar dos votos en un núcleo sesgaría la tolerancia hacia un solo caso de pérdida de sitio. Un tercero en un dominio independiente permite que cualquiera de los dos núcleos sobreviva con mayoría. | Se comprueban corte del tercer sitio, caída de cada núcleo y partición entre los tres. Se elige el establecimiento que pruebe independencia y cumpla los objetivos de recuperación. |
| Las VMs de quórum llevan coordinación y las réplicas clínicas quedan en los núcleos | Incluir una copia clínica en el tercer sitio permitiría estudiar otros esquemas de escritura, con capacidad, custodia y operación adicionales. Los votos previstos coordinan la promoción clínica y el destino de medios. Son dos clústeres con instancias, redes y credenciales separadas, aunque pueden compartir el dominio geográfico. | Se ensaya aislar el control clínico conservando el de medios. Se identifican las fallas comunes de conectividad y del hipervisor. |
| JetStream por sitio con espejo asíncrono y recuperación desde el outbox | Obligar al broker a replicar cada evento entre núcleos agregaría una dependencia WAN a tareas que toleran atraso. El espejo facilita recuperar eventos ya copiados. El outbox retenido da una fuente para republicar los que falten, con deduplicación al consumir. | Se ensayan caída de instancia, pérdida de sitio y atraso del espejo. La retención del outbox tiene que cubrir la ventana de recuperación que se mida. |
| pgBackRest y restauración a un punto en el tiempo como candidatos | Recuperar solo desde la última copia simplificaría el procedimiento, pero podría perder una ventana de escrituras sanas o recuperar una base ya dañada. Combinar copias y WAL permite elegir un punto anterior al incidente. | Se mide el último momento recuperable y el tiempo hasta reabrir el servicio. Las 4 horas son un objetivo de ensayo para la base, pendiente de medir con volumen representativo. |
| Archivo de respaldo protegido y copia cifrada aislada | Con respaldos bajo el usuario operativo, un error o credencial comprometida podría borrar originales y copias. El bloque propone archivo con retención protegida y una copia separada para recuperarse de ese mismo dominio de falla. | Se prueba restaurar desde las dos vías y que el usuario habitual carezca de permisos para modificar el archivo protegido. |
| Datos de estudios en almacén de objetos y referencias en PostgreSQL | Guardar cada estudio binario en las tablas permitiría un único almacén y trasladaría al respaldo clínico el costo de objetos voluminosos. El almacén de objetos separa el plano de bytes de los metadatos y permisos del núcleo. | Se valida la tecnología y la copia definitiva con el bloque de datos. Volumen, retención y restauración del archivo requieren su propio ensayo. |

[Propuesta de continuidad](../decisiones/propuesta/despliegue-geografico-y-continuidad.md) · [Propuesta de acceso a estudios](../decisiones/propuesta/acceso-y-visualizacion-de-estudios.md) · EXT-001, «Escalamiento de Bases Relacionales».

### Observación y alertas

Medir procesos y puertos es más simple y permite localizar un
servidor caído, pero una señalización accesible puede fallar al
asignar un SFU o al devolver una ruta ICE utilizable. Se combinan
medición local, métricas del cliente y sondas WebRTC externas a
ambos núcleos. Así se observa el deterioro que ve el participante
y el operador conserva métricas del sitio durante un aislamiento.
Se evalúan Prometheus y Alertmanager autooperados para separar
recolección y notificación. Las sondas requieren rutas y cuentas
independientes y métricas sin identificadores clínicos. En un
corte de sitio se debe recibir un aviso que distinga pérdida de
medios de falta de acuse remoto aun cuando el ingreso HTTPS siga
respondiendo.
[Propuesta de monitoreo](../decisiones/propuesta/monitoreo-y-verificacion-operativa.md) · EXT-001, «Calidad» · PR-007, devolución de Campañas SMS.

| Decisión de observación | Criterio frente a la alternativa | Prueba o pendiente |
|---|---|---|
| Prometheus recolecta y Alertmanager gestiona notificaciones | Alertar directamente desde cada proceso simplificaría el primer aviso, pero dispersaría los umbrales y duplicaría avisos causados por la misma falla. La combinación propone centralizar reglas y agrupar notificaciones por un canal propio. | Se debe comprobar el aviso de un corte aunque uno de los colectores quede aislado. La topología y las ventanas de alerta se validan con los ensayos. |
| Recolección local con sondas fuera de los núcleos | Recoger todo desde un núcleo facilitaría operar el tablero y haría que perderlo o perder su enlace oculte métricas del otro. Las sondas externas prueban lo que ve el cliente. Los colectores locales conservan detalle cuando el acceso exterior se corta. | Se aísla cada núcleo y se mide qué evidencia queda disponible y cuánto tarda en llegar al operador. |
| Señales separadas por flujo, sitio y ruta | Un promedio nacional puede ocultar degradación en una región o una interfaz que responde sin transmitir medios. Separar los indicadores permite distinguir la ruta, el relay, la cola y la escritura. | Se comprueba el diagnóstico provocando una falla a la vez. El nivel de detalle debe mantener cardinalidad y costo de almacenamiento operables. |
| Llamadas sintéticas y métricas agregadas | Observar solo tráfico real cubriría equipos y redes auténticos, pero deja huecos cuando cae la demanda y aumenta el riesgo de recopilar identificadores clínicos. Las llamadas de prueba mantienen una señal controlada y se complementan con estadísticas agregadas de usuarios reales. | Se verifica una muestra de datos y se conserva el inventario de rutas representativas. La identidad y el contenido de la consulta no se envían a los colectores. |

[Propuesta de monitoreo](../decisiones/propuesta/monitoreo-y-verificacion-operativa.md) · [Prometheus, función de Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/).

### Inventario de despliegue por zona

| Zona y plataforma | Componentes y conexiones | Condición de capacidad |
|---|---|---|
| Ingreso clínico en cada núcleo, VMs KVM | HAProxy para HTTPS y WSS. Encaminamiento a la API clínica, la señalización o al ingreso alternativo durante una falla. | Par de instancias como propuesta. Se mide la reconexión de hasta 400 participantes más la actividad de espera. |
| Núcleo de aplicaciones en cada sitio, VMs KVM con OCI | API clínica, señalización, orquestador, publicador del outbox y, según la propuesta de identidad, Keycloak. NATS para mensajes y JetStream para eventos durables. | Reservar CPU, conexiones y margen de colas para el funcionamiento con un solo núcleo. Separar roles y credenciales. |
| Zona de farmacia, VMs con ingreso HTTPS propio | Portal y rol de validación. La consulta de evidencia y la auditoría usan permisos restringidos. | Estimar las validaciones con un perfil propio y ensayar saturación sin compartir el presupuesto de la API clínica. |
| Datos de cada núcleo, hosts o VMs KVM en zona restringida | PostgreSQL y Patroni, con tráfico SQL y replicación por TLS. Almacenamiento de objetos para estudios según la propuesta del bloque de datos. Archivo WAL y copia aislada. | Se proponen dos nodos de base por núcleo. El candidato a promoción debe conservar el último acuse remoto confirmado. Capacidad de disco y red según volumen y restauración. |
| Coordinación en AMBA, Córdoba y Gran Mendoza, VMs | Un votante por sitio del etcd clínico y otro del etcd de medios, con redes y credenciales separadas y mTLS. | Cada clúster opera con dos de sus tres votos. Se ensayan pérdida de sitio y pérdida del enlace entre núcleos. |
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

| Decisión o supuesto de dimensionamiento | Qué perdería la alternativa | Dato necesario para cerrar el valor |
|---|---|---|
| Pico de 200 consultas por núcleo y espera calculada aparte | Dimensionar por consultas anuales o repartir las 200 de forma fija entre sitios ocultaría simultaneidad y falla de un núcleo. Usar 400 participantes como límite de señalización omitiría a quienes esperan y los reintentos. | Medir usuarios en cola, forma de la ráfaga, tiempo de reconexión y uso concurrente de los endpoints clínicos. |
| Modelar varios bitrates, con 2 Mbps como ejemplo | Un único resultado aparentaría predicción aun si cambian códec, contenido o pérdidas. Los tres valores muestran cuánto cambia la red al variar el bitrate. | La tabla es sensibilidad, no una especificación del códec ni del enlace. Se ensaya 720p30 y Full HD oportunista en clientes representativos. |
| Dimensionar por dirección y añadir TURN por separado | Una cifra de tráfico agregado puede esconder una salida saturada aunque sobre entrada. Tratar TURN como si fuera directo omite el tramo de relay y su procesamiento. | Medir techo por interfaz y por ruta, uso de TURN/TLS, paquetes por segundo, audio, retransmisiones y sobrecarga. |
| Capacidad por `worker` y margen al retirar un host | Contar núcleos o el bitrate de la NIC como única medida omite saturación de CPU y latencia. Usar todos los hosts para alcanzar 200 en circunstancias normales impide mantener esa capacidad al sacar uno. | Encontrar salas útiles por host con carga reproducible y un conjunto mixto de rutas. El ejemplo de tres hosts con 100 salas útiles cada uno ilustra el cálculo, sin fijar el inventario. |
| Filtro de salud del SFU y activación del desborde | La salud y la capacidad por SFU determinan la elegibilidad del nodo. Para ampliar capacidad, se inicia el alta al 70 % del límite propio de admisión, o antes si se prevé agotar el margen durante el arranque. | Se prueban detección, falsos positivos y reintentos. El umbral se contrasta con el crecimiento neto y el tiempo medido de alta. |
| Objetivos diferenciados de recuperación | Un promedio único oculta llamadas con cortes largos y un plazo absoluto como única medida no muestra la experiencia habitual. Se conservan p95 ≤ 10 s y máximo de 30 s para el caso cubierto. | Los umbrales son hipótesis. Se mide desde el último intercambio de medios hasta la recuperación en ambos sentidos y se cuenta como incumplimiento cada sala que exceda el máximo. |
