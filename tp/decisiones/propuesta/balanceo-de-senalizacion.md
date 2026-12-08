# Balanceo de la señalización

## Contexto

La señalización lleva por WebSocket seguro (WSS) la descripción de sesión,
los parámetros ICE, los eventos de sala ("entró X", "el médico admitió al
paciente") y los mensajes MLS. Un WSS es **una** conexión TCP que dura toda
la consulta: mientras vive ya está fija a su nodo, sin tabla de afinidad. Lo
que se decide es **dónde vive el estado de la sala, cómo se reparten los
mensajes entre nodos y quién los ordena**.

- Operación continua ante cualquier eventualidad y cero fluctuación
  (PR-001, p. 2): perder un nodo o un sitio no puede cortar el medio ni
  partir una sala. La señalización no está en el camino del medio; su
  latencia no causa fluctuación, pero una bifurcación del grupo MLS sí
  congela el video.
- Solo IaaS (PR-001, p. 1): nada de balanceadores ni gateways WebSocket del
  proveedor.
- PR-005 criticó usar Redis sin alternativas y dejar el balanceo con estado
  como "piezas sueltas (health status en un Redis con TTL)" sin un proceso
  completo "para su validación y posterior verificación". El antecedente
  usaba Redis Pub/Sub (PR-004, p. 17).

Base fijada por otras decisiones:

- [Descomposición](descomposicion-del-sistema.md): señalización ×N en
  Node.js/TS; bus **NATS** (núcleo + JetStream); claim-check.
- [Asignación](asignacion-de-servidores-de-medios.md): HAProxy + keepalived,
  PowerDNS con DNSSEC; el orquestador, **único escritor** de `salas`.
- [Protección](proteccion-del-trafico.md): la señalización es el *Delivery
  Service* (DS) **no confiable** de MLS y secuencia los *commits*, cuya tasa se mide con altas y rotaciones.
- [Identidad](identidad-y-control-de-acceso.md) y
  [adaptación](adaptacion-a-conectividad-limitada.md): token con `cnf`
  DPoP. Los dispositivos pueden conservar la época MLS si siguen
  autorizados y conservan el estado de cifrado de medios.
- [Despliegue](despliegue-geografico-y-continuidad.md) y
  [orquestación](orquestacion-y-despliegue.md): núcleos A (AMBA) y B
  (Córdoba), sala anclada a su sitio, JetStream R=3 por sitio, VM libvirt,
  RTO < 2 s por nodo y ≤ 5 s por sitio.

**Carga acordada:** 200 consultas activas. Con un WSS por participante
son hasta 400 conexiones activas. Sumar conexiones de espera si usan
WSS y dimensionarlas con su carga propia. Medir mensajes por segundo,
*commits* MLS y tasa de reintentos TLS y DPoP en la reconexión por sitio.

### Ingreso confirmado para el borrador

HAProxy distribuye HTTPS y WSS. La señalización devuelve el SFU
concreto de la sala. ICE comprueba primero la conectividad directa y
usa TURN cuando requiere relay. El cliente conserva una lista
autenticada de los dos ingresos y puede conmutar sin esperar la
expiración del DNS. La lista añade una configuración que se debe
versionar y verificar. En preproducción se corta un ingreso con una
respuesta DNS aún cacheada y se comprueba que ambos clientes lleguen
al mismo SFU autorizado en el otro sitio, incluso con UDP bloqueado.

### Cómo se balancea cada plano

| Plano | Protocolo | Estado | Balanceo |
|---|---|---|---|
| Global | DNS | — | PowerDNS propio, GeoIP + DNSSEC: elige el sitio |
| API | HTTPS | No | HAProxy L7 (TLS 1.3), [despliegue](despliegue-geografico-y-continuidad.md) |
| Señalización | WSS (TCP) | Conexión larga; sala en NATS | **Esta decisión**: HAProxy `leastconn` + NATS |
| Medios (SFU) | UDP (SRTP) | Sala en memoria | Orquestador y quórum de medios en etcd, [asignación](asignacion-de-servidores-de-medios.md) |
| TURN | UDP/TCP/TLS | Asignación de relay | Credenciales del mismo sitio, [asignación](asignacion-de-servidores-de-medios.md) |

## Alternativas

Fundamento técnico: conocimiento general sobre HAProxy, WebSocket y NATS.

### A. Cualquier nodo + bus NATS núcleo por sala

HAProxy reparte por `leastconn`; cada nodo se suscribe a
`senal.sala.<sala_id>` mientras tenga un participante de la sala.

- **Ventajas:** nodos intercambiables; reconexión, caída y despliegue usan
  el mismo camino; la URL no lleva nada y la autenticación ocurre antes de
  cualquier ruteo; la revocación se difunde a todos los nodos; < 1 ms extra
  en el sitio.
- **Desventajas:** el núcleo NATS es *at-most-once* y no ordena entre
  publicadores: dos *commits* concurrentes desde dos nodos bifurcan el grupo
  MLS, y quien reconecta pierde lo publicado mientras no estaba. Un nodo
  comprometido con permiso sobre `senal.sala.>` ve metadatos de todo el
  sitio.

### A'. A + JetStream como secuenciador del DS

Como A, pero los mensajes **que cambian estado** (admisión, *commits*,
*proposals*, *Welcome*) van a un stream JetStream con CAS optimista.

- **Ventajas:** un solo mecanismo da orden total por sala y recuperación al
  reconectar; sin líder ni estado en el nodo; hay que medir la latencia de confirmación con R=3.
- **Desventajas:** JetStream entra en el camino de altas y rotaciones; la
  señalización escribe en un stream propio (puede negar servicio, como ya
  podía cortando el WSS, pero no inyectar miembros).

### B. Hash consistente por sala en HAProxy

`balance url_param sala` + `hash-type consistent`.

- **Ventajas:** sin bus en el caso normal; el nodo dueño secuencia en
  memoria; un nodo comprometido ve ≈ 1/N de las salas.
- **Desventajas:**
  - La sala va en la URL antes de autenticar (el navegador no permite
    encabezados propios en el WSS): queda en logs y permite concentrar
    conexiones sin token en un nodo.
  - El estado en memoria muere con el nodo; el que lo reemplaza no conoce la
    última época MLS aceptada (justo donde aparecen las bifurcaciones).
  - En el *rolling*, cada nodo que sale y vuelve remapea sus salas dos
    veces; un nodo que oscila en el chequeo las mueve en cada oscilación.
  - No resuelve participantes en sitios distintos y el bus sigue haciendo
    falta para la revocación: termina siendo B + A.
  - La variante con `jwt_verify` en HAProxy exige el token en la URL o en
    `Sec-WebSocket-Protocol` y duplica la validación.

### Descartadas

- **Embebida en el SFU:** descartada en
  [descomposición](descomposicion-del-sistema.md) (acopla modos de falla).
- **Embebida en el orquestador:** juntaría el WSS público con el único
  escritor de `salas`, contra el mínimo privilegio de
  [asignación](asignacion-de-servidores-de-medios.md).
- **XMPP/SIP de terceros (Prosody, Kamailio):** otro servidor sin resolver
  el DS MLS.
- **Redis Pub/Sub o Streams:** réplica asíncrona que pierde mensajes
  confirmados al conmutar y un clúster más
  ([descomposición](descomposicion-del-sistema.md)).

## Elección

**Ingreso y autoridad para el borrador.** HAProxy con `leastconn` en
cada sitio, NATS núcleo para mensajes efímeros y registro de la sala
en el etcd de medios. El sitio ancla es quien coordina la señalización
en una generación dada. La elección del sitio alternativo se confirma
en el registro con quórum. El sitio ancla en el token inicial orienta
el ingreso. El destino vigente se verifica contra el registro de
medios antes de admitir o conmutar.

**Videollamadas propone A'.** El médico y el paciente pueden quedar
conectados a nodos distintos, así que los mensajes de la sala tienen que
pasar por un bus. Los mensajes que cambian el estado (admisión y
*commits* MLS) necesitan además orden y recuperación: si dos nodos
publican *commits* a la vez sin un orden común, el grupo de claves se
bifurca y el video deja de descifrarse. A no lo garantiza. B ata la sala a
un nodo, pierde ese estado cuando el nodo cae y expone la sala en la URL
antes de autenticar.

La propuesta A' usa una secuencia JetStream por sala para ordenar
mensajes MLS dentro del sitio ancla. Un espejo asíncrono puede omitir
el último mensaje tras una caída de sitio. Los clientes autenticados
reutilizan claves si prueban un estado criptográfico común y vigente.
Si la rotación se pierde, forman un grupo nuevo con claves nuevas y
conservan la identidad de la consulta. Si el sistema no puede verificar
ambos clientes, la llamada queda en pausa. La época MLS y la generación
de asignación son campos distintos. Se renuevan las claves ante pérdida
de estado, reemplazo de dispositivo o cambio de autorización, según
[protección del tráfico](proteccion-del-trafico.md#elección).
[RFC 9750, arquitectura MLS](https://www.rfc-editor.org/rfc/rfc9750.html).

## Justificación

- **Disponibilidad:** caer un nodo cuesta una reconexión sin pérdida de
  mensajes de estado. Sin JetStream quedan en espera las altas y las
  llamadas que requieran renovar las claves.
- **Cero fluctuación:** el orden total evita bifurcaciones MLS. Si se
  conserva la época MLS al reconectar, el cifrado puede continuar con
  las claves vigentes.
- **Protección:** autenticación ligada a DPoP antes de suscribir a nada; la
  URL no lleva token ni sala; el DS sigue sin poder inyectar miembros.
- **Simplicidad, costo y solo IaaS:** NATS ya se opera; sin remapeos en
  despliegues. El número de VMs depende del ensayo con carga de recuperación.

## Flujo de punta a punta

1. **Creación.** `api-clinica`, en el sitio al que PowerDNS envió al médico,
   fija `sitio` y lo pone en el token de consulta junto a `sala_id`. El DNS
   elige el sitio una vez, al crear.
2. **Conexión.** El cliente abre `wss://senal-<sitio>.<dominio>/v1` (sin
   token ni sala en la URL). PowerDNS devuelve las **dos VIP activo-activo**
   del sitio (cada HAProxy es maestro de una en keepalived). HAProxy termina
   TLS 1.3 (certificado ACME), reparte por `leastconn` y re-cifra con
   **mTLS** (intermedia de servicios) hacia el nodo.
3. **Autenticación (≤ 5 s o cierre).** El nodo manda un *nonce* (128 bits,
   30 s). El primer mensaje trae el token + prueba DPoP sobre el `htu` del
   WSS y el *nonce*. El nodo valida firma, vencimiento, `cnf.jkt`, lista de
   revocadas, la consulta y la generación vigente. El sitio del token orienta el ingreso inicial.
4. **Sesión única por (consulta, rol, jkt).** Con el mismo jkt, la conexión
   nueva reemplaza a la anterior sin rotar la época MLS. Con otro jkt y el
   mismo token: rechazo y alerta.
5. **Suscripción.** El nodo se suscribe a `senal.sala.<sala_id>` (núcleo) y
   consume `ds.<sala_id>` desde la última secuencia que informa el cliente.
6. **Admisión.** El médico admite → mensaje en `ds.<sala_id>`. El nodo del
   médico sigue el flujo de [asignación](asignacion-de-servidores-de-medios.md)
   (lee `salas`, pide `orq.asignar`, `sfu.<id>.ctl`).
7. **Commits MLS.** El cliente manda el *commit* con la secuencia vista; el
   nodo publica con `Nats-Expected-Last-Subject-Sequence`. Si otro entró
   antes, responde "época MLS vieja" y el cliente rehace.
8. **Latido.** *Ping* del servidor cada 5 s; el cliente da el WSS por caído
   a los 10 s sin tráfico, o a 1 s si además falta RTP (≈ 2 s de
   [despliegue](despliegue-geografico-y-continuidad.md) sin falsos positivos
   en enlaces rurales).
9. **Revocación y cierre.** `consulta.revocada.<consulta_id>` llega por la
   exportación clínico → medios a todos los nodos, que cierran los WSS
   afectados en < 1 s. El cliente del médico emite el *Remove* MLS (el DS no
   puede). Al cerrar, se purga `ds.<sala_id>`.

**Stream `DS`:** cuenta de medios, sujetos `ds.<sala_id>`, R=3 en el sitio
ancla, retención = duración máxima de la consulta. Solo `sala_id` opaco, IDs
de participante opacos y MLS cifrado (claim-check).

**Re-anclaje.** Si cae el ingreso original, el cliente usa la lista
de ingresos conocida y vuelve a probar su identidad. El nodo
sobreviviente consulta el registro de medios. El orquestador cambia
la generación con quórum antes de mover la sala. Una caché local o
la caída observada por un solo cliente no autoriza otro destino.

## Consecuencias

- **Dependencia hacia [identidad](identidad-y-control-de-acceso.md):** debe
  extender DPoP a la señalización (una prueba por conexión WSS, con *nonce*
  del servidor).
- **Dependencia hacia [asignación](asignacion-de-servidores-de-medios.md):**
  el paso 1 del flujo debe leer el **sitio ancla del token**; el DNS resuelve
  `senal-<sitio>`, no el sitio más cercano.
- **Permisos NATS de la señalización:** pub/sub en `senal.sala.>` y
  `ds.>`, publicación en `orq.*` y suscripción a revocaciones autorizadas.
  La señalización consulta la asignación en modo lectura.
- **Límites en HAProxy (supuestos):** ≤ 20 conexiones **sin autenticar** por
  IP y tasa de apertura en *stick-table*; **sin límite por IP** para las
  autenticadas (CGNAT móvil), sí por jkt; tramas ≤ 64 KiB (entra un
  *Welcome* con cadena X.509); ≤ 50 msg/s por conexión; `timeout tunnel` =
  duración máxima de la consulta; chequeo de salud por puerto de
  administración.
- **Logs:** métricas agregadas y un registro técnico separado de acceso
  restringido para incidentes, con borrado automático a los 7 días desde
  la captura. Se excluyen tokens y cuerpos. Solo HAProxy en el ingreso de
  señalización captura la IP, de forma puntual si es indispensable para un
  incidente. La IP se envía al registro restringido.
  [Protección del tráfico](proteccion-del-trafico.md#tratamiento-de-metadatos).
- **Despliegue:** drenado por lotes (≤ 10 % de conexiones/min).
- **Dimensionamiento pendiente:** recalcular cantidad de nodos, vCPU, RAM,
  conexiones por nodo y capacidad TLS de HAProxy. Usar el peor reparto de
  consultas entre sitios, la carga de espera y sus reintentos.

### Modos de falla

| Falla | Efecto | Respuesta |
|---|---|---|
| Cae un nodo | Sus WSS se cortan; el medio sigue | HAProxy lo saca; reconexión con *jitter* a otro nodo, paso 3 y relectura de `ds` desde su secuencia; sin rotar época MLS. < 2 s |
| Cae un HAProxy | Se cortan los WSS de su VIP (la mitad) | keepalived mueve la VIP; reconexión con *jitter* |
| JetStream sin quórum o bus caído | Sin altas, admisiones ni renovación de claves | La llamada puede seguir cifrada con la época vigente mientras ambos dispositivos conserven el estado y la autorización. Si se requiere renovar claves, el medio queda en pausa hasta completar la renovación |
| Cae el sitio ancla | WSS y salas de SFU del sitio caen | Re-anclaje en el otro sitio por la lista firmada ([despliegue](despliegue-geografico-y-continuidad.md)) |
| Token robado sin la clave DPoP | — | Rechazo en el paso 3 |
| Token y clave DPoP robados | Desplaza la sesión | Dispositivo comprometido: el médico ve el cambio en el roster MLS |
| Inundación sin autenticar | Nodo saturado | Límites de HAProxy; cierre a los 5 s |
| Nodo comprometido descarta o reordena *commits* | Disponibilidad, no confidencialidad | MLS rechaza *commits* inválidos; el cliente cambia de nodo tras 2 fallos |

## Verificación

| Qué | Umbral | Origen |
|---|---|---|
| Matar un nodo con la carga que se le asigne en el ensayo de pico | p95 < 2 s; 0 rotaciones de época MLS por reconexión; 0 cortes de medio | despliegue; adaptación |
| Caída del sitio ancla en pico | señalización p95 ≤ 5 s | despliegue |
| *Commits* concurrentes en la misma época (200 salas, 2 nodos) | 0 grupos bifurcados | protección |
| Matar nodos en plena rotación | 0 mensajes de estado perdidos; 0 cuadros indescifrables > 1 s | protección |
| Salas con participantes en sitios distintos sin caída declarada | 0 | elección |
| *Rolling* de todos los nodos en pico | 0 cortes de medio; ≤ 10 %/min reconectando | orquestación |
| Latencia de eventos entre nodos del sitio | p99 < 50 ms | supuesto |
| Token reenviado sin prueba DPoP o con otra clave | 100 % rechazado | identidad |
| WSS sin autenticar a los 5 s | 100 % cerrados | supuesto |
| Tokens o `sala_id` en URL o logs de HAProxy | 0 coincidencias | elección |
| Revocación de una consulta: WSS cerrados en todos los nodos | p99 < 1 s | supuesto |
| Cambio del registro de asignación desde la señalización | 0 éxitos | asignación |
| Suscripción de la señalización a sujetos clínicos | 0 éxitos | descomposición |
| Escaneo del bus y de `DS` en busca de DNI, nombre o `paciente_id` | 0 | claim-check |
| Inventario de OpenTofu: LB gestionado | 0 recursos | PR-001, p. 1 |

## Votación del equipo

Cada integrante indica qué alternativa prefiere (por su letra o nombre en la
sección Alternativas, o "la recomendada por el debate") y la justifica en
pocas líneas.

### Lucas

**Voto:**

**Justificación:**

### Mateo

**Voto:** A'. HAProxy con `leastconn` sobre nodos intercambiables, NATS
núcleo para los mensajes efímeros, JetStream para ordenar los que cambian
el estado y la sala anclada al sitio indicado en el token.

**Justificación:**

- Si cae un nodo, el cliente se reconecta a cualquier otro y relee lo que
  se perdió desde su última secuencia. El video no se corta, porque la
  señalización no lleva medios.
- El orden total por sala evita que dos *commits* concurrentes bifurquen
  el grupo de claves, que congelaría el video aunque la red esté sana.
- La URL no lleva ni el token ni la sala, y la autenticación con DPoP
  ocurre antes de suscribirse a nada.

### Manu

**Voto:**

**Justificación:**

### Pablo

**Voto:**

**Justificación:**
