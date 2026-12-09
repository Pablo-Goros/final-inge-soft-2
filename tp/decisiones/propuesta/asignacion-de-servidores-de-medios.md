# Asignación de servidores de medios

## Contexto

Con la [topología](topologia-de-transmision-de-video.md) elegida (SFU
mediasoup en los dos núcleos nacionales, bordes solo si la medición los
justifica, cifrado por cuadro sobre DTLS-SRTP y coturn de respaldo), cada
consulta vive en la memoria de un SFU. Hay que decidir quién
elige el SFU de cada sala, por qué camino de red llega cada paquete, qué pasa
cuando un SFU cae y cómo se verifica todo esto.

La consigna exige cero fluctuación y operación continua ante fallas, incluso
en zonas remotas (PR-001, p. 2), y solo IaaS: un balanceador, DNS o IP
flotante gestionados del proveedor reprueban (PR-001, p. 1). PR-005 calificó
de **omisión crítica** no documentar el balanceo completo de un SFU con
estado: era ambiguo si la aplicación elegía la instancia o si "el servicio
interno de Kubernetes enruta el tráfico", y el "health status en un Redis con
TTL" era una pieza suelta. Por eso cada paso del flujo nombra software,
protocolo y dónde vive el estado.

### Dependencias y conflictos resueltos

- [Plataforma](plataforma-de-infraestructura.md): base en dos colocation y
  borde provincial, desborde en IaaS; RTT p95 cliente→SFU ≤ 40 ms (nacional)
  y ≤ 80 ms (desborde); todos los SFU y TURN se alojan en Argentina. "GeoDNS" y
  "LB L7" pasan a **PowerDNS** y **HAProxy** propios.
- [Descomposición](descomposicion-del-sistema.md): señalización y
  orquestador candidato en Node.js/TypeScript y mensajería NATS;
  claim-check; *leaf nodes* de borde limitados a la cuenta de medios.
- [Identidad](identidad-y-control-de-acceso.md): la señalización valida el
  token de consulta. **La API clínica no habla con el orquestador** (la
  versión anterior sí, cruzando la cuenta clínica hacia la de medios).
- **Carga acordada:** 200 consultas activas simultáneas. Con 720p30 a
  unos 2 Mbps por sentido, cada sala suma 4 Mbps de ingreso y 4 Mbps de
  egreso en el SFU: unos 800 Mbps en cada dirección para las 200 salas,
  como en la [vista física](../../latex/secciones/vista-fisica.tex), antes de audio,
  retransmisiones y sobrecarga. La fracción TURN, el bitrate medido de
  720p30 y el tamaño de la cola quedan por validar.

## Alternativas

El fundamento técnico es conocimiento general sobre WebRTC, mediasoup y NATS.

### A. Balanceador UDP L4 propio (IPVS/LVS) delante de los SFU

- **Ventajas:** una sola IP pública.
- **Desventajas:** reparte por flujo y no por sala, así que no garantiza que
  los participantes coincidan; rompe la ligadura de ICE/DTLS a un IP:puerto
  estable; concentra el tráfico, el DDoS y la falla en una pieza. Es la
  ambigüedad que marcó PR-005. **Descartada.**

### B. Orquestador por sala + conexión directa a la IP pública del SFU

- **Ventajas:** el balanceo ocurre una vez por sala y nada se interpone
  entre el cliente y el SFU.
- **Desventajas:** tal como estaba escrita, no decía cuándo se asigna, con
  qué criterio de cercanía ni cómo se detecta la caída.

### C. *Rendezvous hashing* sin orquestador

- **Ventajas:** sin componente central.
- **Desventajas:** ignora carga, RTT y residencia; con vistas distintas los
  participantes pueden divergir. Mantiene ese riesgo durante una partición. **Descartada para admitir salas.**

### D. Cascada siempre (cada uno a su SFU cercano, unidos por `PipeTransport`)

- **Desventajas:** en 1 a 1 duplica SFU y puntos de falla, y el tramo entre
  SFU es largo: no baja el RTT total. **Descartada como base.**

### E. B + asignación al admitir según el RTT medido + reserva preasignada + cascada condicional

- **Ventajas:** un solo SFU por sala en el caso típico; la cercanía se mide,
  no se infiere; el failover no elige destino en plena falla.
- **Desventajas:** más lógica en el orquestador; la prueba previa suma ≈ 1 s;
  capacidad ociosa para las reservas.

### Variantes de conmutación
| Variante | Veredicto |
|---|---|
| Reasignación reactiva (se elige el destino al caer el SFU) | Más lenta, porque decide en plena falla |
| **Reserva preasignada, sin conexión** | **Elegida** |
| Transporte de reserva precalentado, o audio duplicado hacia la reserva | Duplica el estado DTLS por consulta para cubrir un evento raro. Se reabre si la verificación no logra < 3 s |

## Elección

**E, propuesta por Videollamadas.** Un orquestador propio es el único escritor
de la asignación. La señalización se la pide recién cuando el médico admite
al paciente y elige con el RTT medido. Cada sala tiene un SFU de reserva preasignado y disponible. Si el
principal está en AMBA o Córdoba, la reserva se asigna en el otro
núcleo. Se usa capacidad ya operativa y se crean transportes al
conmutar, según la elección para el borrador. La cascada queda para una
etapa posterior.
Si se pierde la autoridad sobre la asignación, se suspenden nuevas
admisiones y se priorizan las reconexiones que puedan resolverse con
una asignación confirmada.

Por qué E y por qué la reserva sin transportes abiertos:

- **Un solo destino por sala.** El balanceador UDP (A) y el cálculo sin
  orquestador (C) pueden mandar al médico y al paciente a SFU distintos.
  Con un único escritor y escritura condicionada en el etcd de medios hay
  una sola asignación válida, que es lo que PR-005 pidió documentar.
- **La cercanía se mide.** En redes móviles la IP de salida no indica la
  provincia del paciente, así que se usa el RTT medido en la prueba previa.
- **Ante una falla ya se sabe adónde ir.** Elegir el destino recién al
  caer el SFU decide en plena ráfaga de reconexiones. Dejar transportes
  abiertos contra la reserva acorta la negociación, pero duplica el estado
  de cada consulta para cubrir un evento raro. La reserva preasignada sin
  transportes es el punto medio: se reabre la alternativa precalentada si
  el ensayo no logra < 3 s ante la caída de un host.
- **Sin cascada en el despliegue inicial.** Con 200 consultas y dos núcleos,
  un solo SFU por sala alcanza. La cascada queda para cuando haya bordes.

Veredictos del debate (R: rendimiento y operación; S: seguridad):

| Tema | Ganó | Resolución |
|---|---|---|
| Quién escribe en `salas` | S | **Solo el orquestador.** La señalización lee y solicita. Cambiar la generación exige escritura confirmada por el quórum de medios |
| Modo degradado | Entrevista | Se mantiene la espera hasta recuperar autoridad. Las reconexiones se priorizan sobre asignaciones confirmadas |
| Latido | R | Cada 500 ms con TTL de 2 s. Con TTL de 3 s la detección sola consumía el umbral de < 3 s de la topología |
| Atributos de residencia (país, sitio, tipo) | S | Se toman del certificado de la PKI propia, la NKey y el inventario de OpenTofu. Del latido solo se toman la carga y la salud |
| Failover pedido por los clientes | R, con condiciones de S | Siempre hacia la reserva. Exige el reporte de ambos clientes, o el de uno corroborado por las estadísticas del SFU. Máximo 2 migraciones cada 5 min por sala (supuesto) |
| SFU aislado del control pero con medios sanos | R, con condiciones de S | No se migra la sala. El agente cierra localmente las salas vencidas y la expulsión se garantiza rotando las claves de cuadro ([protección del tráfico](proteccion-del-trafico.md)) |
| Cercanía | R | Sondeo de RTT en la prueba previa en lugar de GeoIP, porque en redes móviles con CGNAT la IP de salida no está en la provincia del paciente. El sondeo va contra el STUN de coturn, ya que el `WebRtcServer` es ICE-lite. Los resultados no se persisten |
| Cuándo se asigna | R | Al admitir: así hay dos sondeos y un solo SFU, y el paciente sin admitir no recibe ninguna IP de SFU |
| Cascada futura | R en el criterio, S en los controles | `PipeTransport` con SRTP dentro de WireGuard es una alternativa entre nodos nacionales. La protección del enlace se decide con [Seguridad](proteccion-del-trafico.md#perfil-inicial-de-medios-y-privacidad-del-audio) si se incorpora la cascada |
| KV local en el borde | Acuerdo | No. Habría dos dominios para la misma sala |
| Endurecimiento | S | `allowed-peer-ip` en coturn por CIDR de los SFU, DNSSEC, keepalived, migración inmediata ante un CVE crítico |

## Justificación

- **PR-005:** el flujo nombra quién elige el SFU (el orquestador), dónde
  queda la decisión (registro de medios en etcd) y por qué camino llega el medio (WebRTC
  al destino específico, con relay TURN cuando hace falta).
- **Cero fluctuación:** se minimiza el RTT del paciente, cuyo tramo es el que
  fluctúa; el failover cuesta detección (≤ 2 s) más ICE restart, sin
  renegociar las claves de cuadro, que viven en los clientes.
- **Continuidad:** las consultas en curso no dependen del orquestador ni del
  etcd de medios para seguir intercambiando medios. Las admisiones requieren que se
  pueda confirmar la asignación de médico y servidor (PR-001, p. 2).
- **Seguridad:** la señalización solo lee y pide; la residencia no depende
  de lo que declara el nodo; un SFU comprometido ve metadatos, no contenido.
- **Solo IaaS:** todo es open source sobre VM o bare metal (PR-001, p. 1).

## Flujo de punta a punta

### Autoridad de la sala y estado del SFU

El borrador usa un etcd de medios separado del etcd clínico, con un
votante en AMBA, otro en Córdoba y el tercero en
[Gran Mendoza](../aceptado/ubicacion-del-testigo-de-quorum.md).
Al perder un sitio, los dos votantes alcanzables conservan la
autoridad. El orquestador confirma por transacción la asignación
`salas/<sala_id>` con el principal, la reserva, el sitio que coordina
la sala y la generación. La sala usa un identificador opaco distinto
del identificador clínico. El registro contiene metadatos de control.
Los medios y las claves de cuadro quedan fuera de ese registro.

La señalización lee la asignación. El orquestador es su único escritor
lógico y compara la revisión anterior al modificarla. Los eventos
de salud del SFU circulan por NATS. Un latido o un espejo de eventos
permite detectar fallas, y el consenso del registro determina la
asignación válida. El clúster y la latencia entre sitios agregan
operación y se prueban durante el alta y la reconexión.
[etcd, garantías de API](https://etcd.io/docs/v3.5/learning/api_guarantees/).

0. **Alta del SFU.** El agente Node de cada host SFU publica en
   `sfu-estado.<su_id>` cada 500 ms, autenticado con mTLS, su certificado y
   su NKey: CPU por *worker*, egreso, pistas y si drena. Escucha en
   `WebRtcServer` (un puerto UDP y uno TCP por *worker*, `announcedIp` = su
   IP pública), recibe órdenes solo por `sfu.<id>.ctl` desde la cuenta de la
   señalización y se administra solo por WireGuard.
1. **DNS.** El cliente resuelve `app.` y `senal.` en PowerDNS, que es
   autoritativo propio en los dos colocation y usa DNSSEC. PowerDNS devuelve
   la VIP de HAProxy del sitio sano más cercano. **El DNS elige el sitio de
   la señalización, no el SFU.** El sitio que vale para la sala es el
   sitio ancla que `api-clinica` fija en el token de consulta, para que
   médico y paciente no queden en sitios distintos (ver
   [balanceo de señalización](balanceo-de-senalizacion.md)); el DNS solo
   resuelve `senal-<sitio>.`.
2. **Ingreso por HTTPS.** HAProxy, con su VIP en keepalived/VRRP, termina
   TLS 1.3 y reparte hacia `api-clinica`. Esta emite el token de consulta con
   `sala_id` (pasos 1 a 3 de [identidad](identidad-y-control-de-acceso.md)).
3. **Prueba previa.** El cliente verifica que soporta cifrado por cuadro y
   mide el RTT por STUN contra los coturn de los dos núcleos y, si existe,
   del borde de su región.
4. **Señalización por WSS.** El cliente se conecta a través de HAProxy (el
   balanceo lo define [balanceo de señalización](balanceo-de-senalizacion.md)).
   La señalización valida el token localmente y recibe los sondeos. Mientras
   el paciente está en la sala de espera, no recibe ninguna IP de SFU.
5. **Asignación al admitir.**
   La señalización lee `salas/<sala_id>`; si no existe, pide `orq.asignar`
   (*request/reply* NATS) a una réplica del orquestador (≥ 2 por sitio, sin
   estado propio). El orquestador distingue los ingresos nuevos de las
   reconexiones y aplica la [política de admisión de la plataforma](plataforma-de-infraestructura.md#capacidad-de-medios-y-admisión-en-picos).
   Si se agotó el margen de admisión, la consulta nueva sigue en espera.
   Para asignar, filtra SFU con latido vigente, sin drenar, con CPU y
   egreso < 70 % (supuesto) y residencia según el certificado (borde →
   colocation → desborde nacional). Elige el que
   minimiza el RTT del paciente con el del médico ≤ 80 ms, y una reserva en
   el otro núcleo si el principal está en AMBA o Córdoba. Para salas
   de borde se asigna un núcleo en otro dominio de falla. Escribe con **crear si no existe
   (CAS)**: si dos réplicas compiten, gana una y la otra lee. El servidor
   descarta los RTT; el cliente los conserva durante la consulta y los
   reenvía si hace falta elegir otro SFU.
6. **Alta en el SFU.** La señalización pide por `sfu.<id>.ctl` los
   transportes del participante. El SFU devuelve IP, puerto, credenciales
   ICE por transporte y la huella DTLS.
7. **Oferta.** Por WSS, el cliente recibe esos parámetros y credenciales TURN
   efímeras (HMAC, TTL ≤ duración de la consulta) para el coturn habilitado para el SFU elegido.
8. **Medios.** UDP directo al SFU; si falla, ICE-TCP al mismo SFU; si solo
   hay 443, TURN/TLS (coturn releva solo hacia los CIDR de SFU). DTLS-SRTP
   salto a salto más cifrado por cuadro.
9. **Segundo participante.** Lee la misma clave de asignación y llega al
   mismo SFU. Si más adelante una medición por región justifica usar una
   cascada para un par de participantes, se evaluará `PipeTransport` y la
   protección del enlace entre los SFU.
10. **Failover.** La señalización detecta pérdida del ingreso o de
    medios según el escenario y solicita la recuperación. El orquestador
    comprueba que la reserva sigue disponible y actualiza de forma
    atómica el servidor activo y la generación en etcd. La señalización
    del sobreviviente publica esos parámetros. Cada cliente acepta
    una asignación autorizada de generación vigente, descarta el
    transporte anterior y negocia ICE y DTLS-SRTP con el destino de
    reserva. El SFU autoriza nuevos transportes para la asignación
    vigente. Si falta el quórum se conserva cualquier medio sano y se
    pausa la conmutación que necesite nueva autorización. Si la reserva
    tampoco tiene latido, el orquestador elige otro SFU con latido y carga
    menor al 70 %, en cualquier núcleo, con la misma escritura con quórum.
    Si no hay ninguno, la consulta pasa a pausa. Cuando cae un SFU que
    era reserva de salas cuyo principal sigue sano, el orquestador les
    asigna una reserva nueva con la misma escritura, sin mover los medios.
    Las claves de
    cuadro no cambian, porque viven en los clientes. La secuencia completa
    está en el [diagrama de recuperación de medios](../../recursos/recuperacion-de-medios.md).
11. **Drenado y cierre.** Al desplegar, el SFU sigue atendiendo sus salas
    activas pero deja de recibir nuevas. Una migración anticipada requiere
    autorización operativa ante un incidente urgente y se mide el corte.
    Al cerrar la consulta, el orquestador libera su capacidad y elimina
    la asignación cuando ya no puede reusarse el intento.

### Modo degradado (sin autoridad de asignación)

La autoridad pasa por tres estados: *Con autoridad*, *Sin autoridad* y
*Recuperando*. Al volver una réplica y el quórum, se atienden primero las
reconexiones y conmutaciones pendientes y después se reabren las
admisiones ([diagrama](../../recursos/control-de-salas.md)).

Si no puede confirmarse de forma consistente el turno o su servidor,
los nuevos pedidos permanecen en espera y los medios sanos continúan.
Las reconexiones usan primero el destino autorizado y comprobable de la
sala. El quórum del sitio sobreviviente más Gran Mendoza permite confirmar la
generación nueva. Las cachés ayudan a detectar y diagnosticar, y el
registro con quórum mantiene una sola asignación autorizada.

### Fallas

| Falla | Efecto | Respuesta |
|---|---|---|
| Cae un *worker* de mediasoup | Se cortan las salas de ese núcleo | El agente reinicia el *worker* y se hace ICE restart en el mismo host (< 2 s) |
| Cae una VM o un host SFU | Se cortan sus salas | Reserva preasignada e ICE restart (< 3 s) |
| Cae un SFU que era reserva de salas sanas | Ninguno para los medios | El orquestador asigna otra reserva a esas salas con generación nueva |
| Caen el principal y la reserva de una sala | Se cortan sus medios | Otro SFU con latido y margen, con generación nueva; sin destino, pausa y cierre a los 5 min |
| SFU aislado del control con medios sanos | Ninguno para las salas en curso | No se migra. No recibe salas nuevas. El agente cierra las salas vencidas. Alerta si el aislamiento supera 5 min |
| Cae una réplica del orquestador | Ninguno | Otra réplica atiende |
| Caen todas las réplicas, o el etcd de medios pierde el quórum | Las salas en curso siguen intactas | Se suspenden las admisiones. Se priorizan las reconexiones con una reserva que siga autorizada y disponible |
| Cae un nodo de señalización | El medio no se corta | El cliente reconecta el WSS a otro nodo, revalida el token y relee la asignación en el etcd de medios |
| Cae un colocation | Se cortan sus salas y su señalización | Los clientes conmutan con la lista autenticada de ingresos y PowerDNS deja de anunciar el sitio. Las salas van a sus reservas en el otro núcleo, dimensionado para las 200 activas: p95 ≤ 10 s y máximo de 30 s sin medios ([diagrama](../../recursos/recuperacion-de-medios.md)) |
| Un borde pierde el enlace con el centro | Las salas del borde siguen | El borde deja de ser elegible (su latido no llega) y los ingresos nuevos van a los colocation |
| Cliente que reporta pérdidas falsas | Riesgo de migraciones en bucle | Sin corroboración no se migra. El destino es siempre la reserva, con un límite por sala |
| SFU falsificado o con certificado revocado | — | No recibe salas |
| Se cumple un [criterio de activación](../aceptado/activacion-del-desborde-de-medios.md) | Riesgo de saturación | El orquestador solicita el desborde. Al agotarse el margen, prioriza reconexiones y aplica la [espera por saturación](../aceptado/espera-por-saturacion-de-medios.md) a los pedidos nuevos |

## Consecuencias

- **Dimensionamiento pendiente:** medir capacidad por host según CPU por
  *worker*, paquetes por segundo, egreso, carga TURN y máximo admisible por
  ruta. Recalcular NIC, hosts y reserva para 200 activas con la pérdida de
  cualquiera de los dos núcleos. Sitios y modo los fija el
  [despliegue geográfico](despliegue-geografico-y-continuidad.md); VM u
  `hostNetwork`, la [orquestación](orquestacion-y-despliegue.md). Acá se fija
  el invariante: **IP y puerto estables por servidor**. Si el desborde usa NAT 1:1, se verifica el anuncio ICE y el relay antes de habilitarlo.
- **Código propio (Node.js/TS):** orquestador, agente del SFU y failover en
  la señalización.
- **NATS:** transporta los latidos `sfu-estado` y los pedidos `orq.*`. La
  señalización solo lee la asignación en el etcd de medios y publica en
  `orq.*`; cada SFU publica solo en su `sfu-estado`.
- **Bloques de IP:** CIDR reservados para SFU por sitio, borde y desborde,
  versionados en Ansible (los usa `allowed-peer-ip` de coturn).
- **Registro operativo:** `sala_id`, `sfu_id` y motivo de cada asignación y
  migración, sin datos de salud ni RTT, 90 días (supuesto).
- **Dependencia hacia la ola 3:**
  [balanceo de señalización](balanceo-de-senalizacion.md) debe adoptar
  el ingreso y la señalización propuestos y respetar la misma suspensión
  de admisiones al perder la autoridad de asignación.

## Verificación

| Qué | Umbral | Origen |
|---|---|---|
| Matar un host SFU con 200 consultas: tiempo hasta restablecer los medios | p95 < 3 s | [topología](topologia-de-transmision-de-video.md) |
| Destinos autorizados adicionales para la misma generación (orquestadores concurrentes) | 0 | invariante de la decisión |
| Asignaciones a SFU con CPU o egreso > 70 %, o drenando | 0 | supuesto |
| Latencia de asignación (desde la admisión hasta los parámetros ICE) | p95 < 300 ms | supuesto |
| RTT p95 paciente→SFU asignado | ≤ 40 ms nacional / ≤ 80 ms desborde | [plataforma](plataforma-de-infraestructura.md) |
| Salas con SFU o TURN fuera de Argentina | 0 | requisitos de producto |
| SFU aislado del control con clientes sanos: salas migradas | 0 | regla de la elección |
| Pérdida del orquestador o el quórum de medios durante 10 min | 0 llamadas sanas cortadas y 0 admisiones nuevas mientras falte autoridad | PR-001, p. 2 |
| Drenado en despliegue: salas cortadas sin ICE restart controlado | 0 | [descomposición](descomposicion-del-sistema.md) |
| Escaneo del etcd de medios en busca de DNI, CUIR o `paciente_id` | 0 coincidencias | descomposición (claim-check) |
| Cambio del registro de asignación desde la señalización | 0 éxitos | mínimo privilegio |
| Publicación de un SFU en el `sfu-estado` de otro ID | 0 éxitos | residencia por certificado |
| Salas recibidas por un SFU cuyo país declarado difiere del certificado | 0 | Ley 25.326, art. 12 |
| Migraciones disparadas por reportes falsos de un solo cliente | 0 sin corroboración | regla de la elección |
| Relay de coturn hacia destinos que no son SFU | 0 éxitos | [topología](topologia-de-transmision-de-video.md) |
| Participantes sin admitir que reciben la IP de un SFU | 0 | regla de la elección |
| Sondeos de RTT persistidos en el etcd de medios o en los logs | 0 | regla de la elección |
| Caída de un núcleo con 200 salas activas | p95 ≤ 10 s y máximo de 30 s sin medios; 0 salas en dos destinos | [requisitos de producto](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación) |
| Política de OpenTofu: LB, DNS o IP flotante gestionados | 0 recursos | PR-001, p. 1 |

## Votación del equipo

Cada integrante indica qué alternativa prefiere (por su letra o nombre en la
sección Alternativas, o "la recomendada por el debate") y la justifica en
pocas líneas.

### Lucas

**Voto:**

**Justificación:**

### Mateo

**Voto:** E. Orquestador como único escritor, asignación al admitir según
el RTT medido y reserva preasignada en el otro núcleo, sin transportes
abiertos.

**Justificación:**

- Es la única opción que garantiza un solo destino por sala y documenta de
  punta a punta quién elige el SFU, dónde queda la decisión y por dónde
  llega el medio, que es la omisión crítica que marcó PR-005.
- Ante la caída de un SFU o de un núcleo, el destino ya está decidido y
  las claves de cuadro siguen en los clientes, así que solo se renegocian
  ICE y DTLS. Eso cabe en el objetivo de p95 ≤ 10 s y máximo de 30 s.
- Si se pierde el quórum, prefiero suspender las admisiones nuevas antes
  que arriesgar que el médico y el paciente terminen en SFU distintos.

### Manu

**Voto:**

**Justificación:**

### Pablo

**Voto:**

**Justificación:**
