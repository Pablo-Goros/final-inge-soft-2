# Plataforma de infraestructura

## Contexto

Esta decisión define el tipo de infraestructura en el que corre cada plano
del sistema:

- **Medios:** señalización, SFU y TURN.
- **Núcleo clínico:** historia clínica, registro de recetas y estudios.
- **Identidad y auditoría.**
- **Custodia de claves.**

Cuántos sitios hay y en qué modo opera cada uno se resuelve en
[despliegue geográfico y continuidad](despliegue-geografico-y-continuidad.md).

### Requisitos y restricciones que la motivan

- **Cero fluctuación, protección absoluta del tráfico y operación continua
  "ante cualquier eventualidad o fallas en zonas remotas"** en una plataforma
  **nacional** (PR-001, p. 2).
- **Solo IaaS:** si se usa nube pública, un servicio gestionado o privativo
  del proveedor implica reprobación automática (PR-001, p. 1; reiterado en
  PR-010).
- **Video en Argentina.** La capacidad habitual, la reserva ante la caída
  de un sitio y el desborde se alojan en el país.
  [Requisitos de producto](../../requisitos-de-producto.md#5-ubicación-del-desborde-de-video).
- **Antecedentes de la cátedra:**
  - PR-005 penalizó dejar ambiguo por dónde pasa el tráfico y quién balancea.
  - PR-007 penalizó no cuantificar la disponibilidad y presentar una vista
    física que no mapea sistemas a hardware.
  - PR-003 (Liquidación de Haberes) eligió colocation con sala cofre por la
    sensibilidad de los datos, con un HSM por PKCS#11. Ese informe señala el
    SLA con el datacenter como el punto crítico (PR-003, §4.2.1).

### Condiciones de contratación por verificar

- **IaaS nacional.** Confirmar qué ubicaciones pueden alojar las VM de
  desborde en Argentina, las cuotas de red y cómputo, los tiempos de alta
  y si la capacidad depende de un plano de control externo.
- **Colocation.** Cotizar alojamiento de hardware propio, tránsito,
  redundancia y el servicio de intervención física del operador. Los
  HSM físicos y las claves de plataforma quedan en estos sitios.
- **Conectividad.** Medir rutas desde las redes objetivo antes de elegir
  bordes y comparar costos de tránsito y egreso con el perfil de carga.

### Antecedentes de despliegue

| Caso y fuente | Qué propuso el equipo | Aplicación en telemedicina |
|---|---|---|
| Liquidación de Haberes, informe PR-003, §§4.2.1, 4.2.6, 8 y 9.1.2 | Sala cofre en colocation, software autooperado y sitio de recuperación con réplica asíncrona. Aceptó segundos o minutos de pérdida ante la caída completa del sitio principal. | Mantener el control físico y exigir redundancia de energía y tránsito e intervención en el SLA. El video de este sistema exige capacidad utilizable en ambos sitios y las escrituras clínicas confirmadas requieren copia remota. |
| Clases Virtuales, informe PR-004, pp. 9 y 12, y devolución PR-005 | Monolito modular y SFU en EKS, TURN/STUN sobre EC2 y frontend distribuido con CloudFront. La devolución señaló ambigüedad en el recorrido hasta el SFU y falta de detalle sobre TURN. | Explicitar quién elige el servidor, cómo anuncia sus direcciones y cuándo se usa el relay. En este final se autooperan los componentes sobre IaaS según PR-001, p. 1. |
| Campañas SMS, informe PR-006, p. 9 del PDF, figura 1, y devolución PR-007 | Diagrama de servicios, datos y colas alrededor de Kubernetes. La devolución señaló que faltaba mapear a hardware y cuantificar disponibilidad. | Asociar cada componente a servidores, sitios y enlaces. Medir la recuperación de medios y escrituras clínicas por separado. |
| Vigilancia On-Line, informe PR-009, §§4.4 y 6.3.2, y devolución PR-010 | Google Compute Engine para web y almacenamiento remoto con HDFS. El monitoreo seguía en la red local al perder Internet. La devolución pidió dimensionar video y aclaró la regla de solo IaaS. | Sostener el camino crítico con capacidad propia ante la pérdida del desborde. Dimensionar usando tasas y duraciones de este sistema. |

### Supuesto de carga

- **Carga acordada.** 700.000 consultas completadas al año, 10 minutos de
  duración media y 200 consultas activas simultáneas en el pico. Cada
  consulta tiene un paciente y un médico. La espera se cuenta por separado.
  [Carga de referencia](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación).
- **Ejemplo de dimensionamiento.** Con 2,5 Mbps por sentido como supuesto,
  los SFU envían 5 Mbps por consulta, alrededor de **1 Gbps de egreso** para
  200 consultas activas antes de sumar el tráfico adicional del protocolo,
  audio y retransmisiones. A esa tasa durante toda la duración media de
  todas las consultas, serían unos **262,5 TB de egreso de video al año**.
  Todavía hay que validar el perfil de video, su bitrate y la proporción
  efectiva de tráfico que pasaría por IaaS.

El costo y la latencia los domina el plano de medios. La normativa y la
custodia los domina el plano de datos. Por eso la plataforma se decide por
plano.

## Alternativas

### A. IaaS pública única con núcleo en una región extranjera

- **Ventajas:**
  - Elasticidad inmediata, con varias zonas de disponibilidad.
  - Sin capital inicial.
  - Un solo modelo operativo.
- **Desventajas:**
  - Alojar los servidores de video en esa región incumple el requisito de
    ubicarlos en Argentina.
  - Un corte de los enlaces internacionales o una caída regional deja sin
    servicio a todo el país.
  - El costo quedaría expuesto al precio del egreso de todo el video.
  - La opción requiere resolver la custodia de claves fuera del esquema
    de HSM propio previsto para el núcleo.
  - La historia clínica queda fuera del país.
  - Tiene la mayor superficie para colar un servicio gestionado (ALB,
    Route 53, NAT gateway).

### B. Solo colocation nacional (2–3 datacenters)

- **Ventajas:**
  - Latencia mínima y *peering* local.
  - Costo de tránsito plano y predecible.
  - Admite HSM físico.
  - Los datos quedan en el país.
  - Sin proveedor de nube, el riesgo de usar un servicio gestionado es cero.
  - El informe de Liquidación de Haberes eligió colocation para alojar
    datos sensibles y señaló el SLA con el operador como condición para
    la continuidad (PR-003, §4.2.1).
- **Desventajas:**
  - No hay elasticidad: hay que comprar para el pico más un margen N+1 por
    sitio, con plazos de compra de semanas o meses.
  - Un tercer sitio solo para el quórum es caro.
  - Implica más operación física.
  - Un pico imprevisto (epidemia, catástrofe) satura el plano de medios.

### C. Híbrido: núcleo y medios base en colocation nacional, más IaaS acotada

- **Colocation nacional:**
  - El núcleo sensible va en colocation nacional.
  - La capacidad base de medios va en esos sitios y en nodos de borde
    provinciales.
- **IaaS:** en Argentina para el desborde de SFU/TURN, con la opción de alojar el
  testigo de quórum si no es viable ubicarlo en un sitio nacional independiente.
- **Ventajas:**
  - Latencia y costo de B en el caso base.
  - Elasticidad de IaaS para absorber picos de demanda de medios, incluso
    si coinciden con la caída de un sitio.
  - Un sitio independiente puede alojar el testigo de quórum en una VM,
    sin agregar una tercera réplica clínica.
  - El HSM y los datos quedan en el país.
  - La superficie de nube pública se reduce a un inventario corto.
- **Desventajas:**
  - Hay dos modelos operativos.
  - Hacen falta túneles propios entre la IaaS y la colocation.
  - El desborde solo sirve si la imagen del SFU está probada.

### D. Dos proveedores IaaS

- **Ventajas:** independencia ante la falla de un proveedor.
- **Desventajas:**
  - No resuelve la latencia, la residencia de datos, el HSM ni la
    dependencia de los enlaces internacionales.
  - Duplica la superficie de servicio gestionado y la operación.
- Descartada.

### E. On-premise propio

- **Desventajas:** no aporta nada sobre B y exige construir y operar el
  edificio, la energía y la climatización.
- Descartada. ARSAT puede ser uno de los sitios de colocation.

### Variante: IaaS nacional como plataforma única

Cumpliría la ubicación del video si un proveedor ofrece capacidad local
suficiente. Como plataforma única, habría que justificar la independencia
de fallas y la custodia de claves. En la opción híbrida se evalúa esa IaaS
como destino del desborde de video.

## Elección

**Colocation nacional con desborde IaaS opcional.** La entrevista confirmó
esta opción para el borrador. La reserva de los sitios propios sostiene la
recuperación de hasta 200 consultas activas si cae uno de los dos núcleos.
El desborde IaaS en Argentina puede habilitarse como capacidad adicional
cuando se verifiquen el inventario, la capacidad y el tiempo de alta.

- **Colocation nacional.** En los dos sitios acordados, AMBA y Córdoba, de
  operadores distintos, se alojan la historia clínica, las recetas, los
  estudios, la identidad, la auditoría y la custodia de claves de plataforma
  (PKI, HSM y OpenBao). También corren la señalización y parte de la
  capacidad base de SFU/TURN.
- **Bordes provinciales.** Se incorporan si las mediciones de rutas o la
  demanda justifican acercar SFU/TURN a los participantes. La ubicación
  y el número de nodos se definen en
  [despliegue geográfico y continuidad](despliegue-geografico-y-continuidad.md).
- **IaaS.** Puede alojar SFU/TURN de desborde solo en Argentina y, como
  alternativa de ubicación, el testigo de quórum de etcd. Se usan VM,
  discos de bloque, red virtual, IP públicas y grupos de seguridad. Los
  nodos usan credenciales efímeras limitadas al propio nodo. Los datos
  clínicos persistentes y las claves
  del HSM se conservan en los sitios nacionales. El software se opera de
  forma propia, según la restricción de IaaS (PR-001, p. 1).

### Capacidad de medios y admisión en picos

Ante la caída de AMBA o Córdoba, se dimensiona el sitio sobreviviente y
los nodos nacionales disponibles para sostener y recuperar **hasta 200
consultas activas** con la reserva propia de medios. Ambos núcleos
cursan video en operación normal. Se solicita el alta del desborde nacional
antes de agotar el margen de admisión y con tiempo para que esté operativo.
Si la capacidad asignable se agota, se priorizan las consultas activas y
sus reconexiones. Los nuevos ingresos quedan en espera.

Quedan por dimensionar la reserva en servidores y ancho de banda y por
acordar el umbral de activación, el tiempo de reconexión, las condiciones
de red cubiertas y la espera admisible. El detalle corresponde al
[despliegue y continuidad](despliegue-geografico-y-continuidad.md) y a la
[carga acordada](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación).

### Candidata IaaS para desborde

AWS publica la Local Zone de Buenos Aires `us-east-1-bue-1a` con
familias EC2 C5 y M5, entre otras, y volúmenes de bloque EBS gp2. La
configuración candidata consta de VMs en una subred pública de VPC
ubicada en esa zona, disco de arranque gp2, grupo de seguridad, tabla
de rutas, Internet Gateway con salida local y una IPv4 pública por
nodo. SFU, TURN y el túnel hacia los sitios propios se operan en las
VMs. El DNS y la asignación por sala quedan en la infraestructura
propia. Este inventario se evalúa como infraestructura de cómputo,
disco y red según PR-001, p. 1.
[AWS, características por zona](https://aws.amazon.com/es/about-aws/global-infrastructure/localzones/features/) · [AWS, salida local a Internet](https://docs.aws.amazon.com/local-zones/latest/ug/local-zones-connectivity-igw.html).

El Internet Gateway traduce cada IPv4 pública a la privada de la VM
mediante NAT 1:1. La [propuesta de asignación](asignacion-de-servidores-de-medios.md)
requiere que el cliente llegue al nodo elegido con su IP y puerto
estables y actualmente excluye NAT. El borrador admite el mapeo fijo 1:1 en la candidata si el ensayo
verifica el anuncio de candidatos ICE y el relay TURN. El camino de
relay requiere anunciar las direcciones y puertos de la VM en la zona
y probar ida y vuelta con UDP y con TURN/TLS desde redes restrictivas. También faltan las cuotas reales, el rendimiento,
el tiempo de alta y el comportamiento al perder acceso al plano de
control de la región padre `us-east-1`. La reserva de los sitios
propios cubre la recuperación acordada.
[AWS, IPv4 y NAT](https://docs.aws.amazon.com/vpc/latest/userguide/VPC_Internet_Gateway.html#vpc-igw-ip-addressing) · [AWS, zonas y regiones padre](https://docs.aws.amazon.com/local-zones/latest/ug/available-local-zones.html#south-america).

### Ubicación, cifrado y quórum

- **Orden de asignación de medios.** Se priorizan el borde, el núcleo
  nacional disponible y luego la IaaS nacional de desborde. Todo SFU/TURN
  se ubica en Argentina y los medios conservan el cifrado de extremo a
  extremo de la [propuesta de protección del tráfico](proteccion-del-trafico.md).
- **Cercanía de los nodos.** Se toma como supuesto un RTT p95 de hasta 40 ms
  entre cliente y SFU de capacidad propia y de hasta 80 ms en la IaaS
  nacional de desborde. Si las sondas de una región superan el umbral de
  capacidad propia, se evalúa agregar un nodo de borde. La demora boca a
  oído se mide por separado en
  [adaptación a conectividad limitada](adaptacion-a-conectividad-limitada.md).
- **Testigo de quórum.** Se prefiere ubicarlo en un sitio nacional
  independiente de los dos núcleos, con Cuyo como ubicación candidata.
  Si ese sitio no es viable, se reevalúa la ubicación por su
  independencia de fallas y se revisa el esquema de promoción. El
  testigo participa en las votaciones de etcd y usa mTLS y un túnel
  propio. No aloja PostgreSQL ni almacena información clínica.
- **Pérdida de quórum.** Si cae un sitio núcleo y el sobreviviente pierde
  acceso al testigo, la base queda en solo lectura. La propuesta de
  [validación en farmacias](registro-y-validacion-de-recetas.md#fallas)
  permite verificar firmas si se confirma primero la auditoría por el canal
  alternativo. La farmacia sigue a cargo de la entrega y su registro.

## Justificación

- **Disponibilidad:**
  - La capacidad nacional sostiene la operación habitual ante una caída
    del proveedor IaaS. Con demanda por encima de la capacidad disponible,
    la política de admisión protege las consultas en curso (PR-001, p. 2).
  - Dos operadores de colocation distintos reducen el riesgo de fallas
    compartidas de energía, tránsito o contrato.
- **Rendimiento.** Los servidores de medios se alojan en Argentina. Los
  nodos regionales pueden acortar el recorrido de red en zonas remotas,
  sujeto a las mediciones desde las redes objetivo.
- **Costo.** La IaaS se contrata para la capacidad adicional. Para estimar
  cuánto cuesta la opción híbrida, se necesitan cotizaciones de colocation,
  tránsito y desborde, además de la fracción de uso esperada de este último.
- **Seguridad y cumplimiento:**
  - Los datos sensibles, la historia clínica y las claves quedan en el país
    y en hardware propio (Leyes 25.326 y 26.529).
  - El HSM físico queda disponible para la
    [custodia de claves](custodia-de-claves-y-firma-de-recetas.md).
- **Riesgo de reprobación:** el núcleo no toca la nube pública. La nube se
  reduce a una lista cerrada de tipos de recurso, verificable automáticamente
  (PR-001, p. 1).

## Consecuencias

- **Dos modelos operativos.** Se mitiga con la misma automatización para
  colocation e IaaS: imagen de SO `mkosi` idéntica, Ansible y OpenTofu (Terraform y Packer
  tienen licencia BSL; ver [orquestación](orquestacion-y-despliegue.md)). Esto
  condiciona la [orquestación y el despliegue](orquestacion-y-despliegue.md):
  el SFU/TURN debe desplegarse igual en bare metal y en una VM de IaaS.
- **Enlaces entre IaaS y colocation:** túneles WireGuard/IPsec propios, no
  VPN gestionada. El detalle queda en la
  [protección del tráfico](proteccion-del-trafico.md).
- **Despliegue geográfico.** La
  [decisión correspondiente](despliegue-geografico-y-continuidad.md)
  detalla los operadores de AMBA y Córdoba, los bordes según el RTT y la
  ubicación del testigo. El dimensionamiento y las rutas de desborde de esa
  propuesta deben ajustarse a las 200 consultas activas y a la ubicación
  nacional de todos los nodos de medios.
- **Asignación de SFU.** El orquestador de la
  [asignación de servidores de medios](asignacion-de-servidores-de-medios.md)
  debe:
  - distinguir la capacidad propia de la IaaS de desborde y preferir la
    propia;
  - aceptar únicamente nodos de medios alojados en Argentina.
- **Ingreso.** Se opera PowerDNS con GeoIP para DNS y HAProxy para balanceo
  de capa 7, de acuerdo con la propuesta de
  [balanceo de señalización](balanceo-de-senalizacion.md) y la restricción
  de IaaS (PR-001, p. 1).
- **Persistencia.** La pérdida de quórum pone la base en solo lectura. La
  [historia clínica](historia-clinica-alcance-y-persistencia.md) y el
  [registro de recetas](registro-y-validacion-de-recetas.md) deben definir su
  comportamiento en ese modo.
- **Operación física:** reemplazo de hardware, *remote hands* y SLA de cada
  datacenter con energía, climatización y tránsito redundantes (PR-003,
  §4.2.1).
- **Revisión:** si las mediciones de un año muestran que el desborde se usa
  menos del 1 % del tiempo y nunca fue crítico, se evalúa eliminar la IaaS
  para simplificar la operación.

## Verificación

| Qué | Umbral | Origen |
|---|---|---|
| RTT p95 cliente → SFU asignado desde capitales provinciales (sondas en ISP regionales) | ≤ 40 ms con capacidad propia; ≤ 80 ms en la IaaS nacional de desborde | supuestos por validar |
| Fracción mensual del egreso de medios servida desde IaaS | ≤ 10 % | supuesto (control de costo) |
| Tiempo de alta de un SFU de desborde (de la imagen a la sala asignable) | ≤ 5 min | supuesto |
| Simulacro de corte de los enlaces internacionales con carga habitual | 0 consultas activas en servidores nacionales interrumpidas por el corte. Si el testigo es externo, se registra la pérdida del voto y se comprueba el quórum | derivado de PR-001, p. 2 y de la elección |
| Pico de medios con desborde disponible | El alta se solicita antes de agotar la capacidad nacional. Los nuevos ingresos se asignan al desborde una vez listo | regla de la elección |
| Pico de medios con IaaS demorada o indisponible | 0 consultas en curso interrumpidas por admitir nuevas. Al agotarse la capacidad de admisión, los nuevos ingresos quedan en espera | regla de la elección |
| Caída de AMBA o Córdoba con 200 consultas activas y desborde de video indisponible | Se recuperan las salas afectadas con la reserva de los sitios propios. Las nuevas esperan si se agota el margen de admisión. Se mide el tiempo de reconexión contra el objetivo que acuerde el equipo | carga y recuperación acordadas |
| Política en CI sobre el plan de OpenTofu: rechaza cualquier recurso IaaS fuera de la lista (VM, disco de bloque, red virtual, IP pública, grupo de seguridad) | 0 recursos fuera de la lista | PR-001, p. 1 |
| Escaneo de volúmenes IaaS en busca de datos clínicos | 0 | regla de la elección |
| Escaneo de VMs en IaaS en busca de material del HSM, claves privadas de plataforma o credenciales de larga vida o de alcance mayor que el nodo | 0 | regla de la elección |
| Inventario y asignación de SFU/TURN fuera de Argentina | 0 nodos de medios autorizados fuera del país, incluidos los de reserva y desborde | requisitos de producto |
