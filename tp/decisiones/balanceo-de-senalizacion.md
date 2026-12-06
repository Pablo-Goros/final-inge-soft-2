# Balanceo de la señalización

**Estado:** propuesta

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
  Node.js/TS; bus **NATS** (núcleo + JetStream + KV); claim-check.
- [Asignación](asignacion-de-servidores-de-medios.md): HAProxy + keepalived,
  PowerDNS con DNSSEC; el orquestador, **único escritor** de `salas`.
- [Protección](proteccion-del-trafico.md): la señalización es el *Delivery
  Service* (DS) **no confiable** de MLS y secuencia los *commits* (≈ 17/s).
- [Identidad](identidad-y-control-de-acceso.md) y
  [adaptación](adaptacion-a-conectividad-limitada.md): token con `cnf`
  DPoP; reconectar con la misma clave DPoP no rota la época MLS.
- [Despliegue](despliegue-geografico-y-continuidad.md) y
  [orquestación](orquestacion-y-despliegue.md): núcleos A (AMBA) y B
  (Córdoba), sala anclada a su sitio, JetStream R=3 por sitio, VM libvirt,
  RTO < 2 s por nodo y ≤ 5 s por sitio.

**Carga (supuesto):** 10.000 consultas simultáneas en pico, casi todas 1 a
1 → **≈ 22.000 WSS**. 10³ msg/s en régimen. El volumen es trivial; lo que
dimensiona es la **tormenta de reconexión** al caer un sitio (≈ 11.000–22.000
TLS + DPoP en segundos) y la corrección del orden MLS.

### Cómo se balancea cada plano

| Plano | Protocolo | Estado | Balanceo |
|---|---|---|---|
| Global | DNS | — | PowerDNS propio, GeoIP + DNSSEC: elige el sitio |
| API | HTTPS | No | HAProxy L7 (TLS 1.3), [despliegue](despliegue-geografico-y-continuidad.md) |
| Señalización | WSS (TCP) | Conexión larga; sala en NATS | **Esta decisión**: HAProxy `leastconn` + NATS |
| Medios (SFU) | UDP (SRTP) | Sala en memoria | Orquestador + NATS KV `salas`, [asignación](asignacion-de-servidores-de-medios.md) |
| TURN | UDP/TCP/TLS | Asignación de relay | Credenciales del mismo sitio, [asignación](asignacion-de-servidores-de-medios.md) |

## Alternativas

Fundamento técnico: conocimiento general sobre HAProxy, WebSocket y NATS.

### A. Cualquier nodo + bus NATS núcleo por sala

HAProxy reparte por `leastconn`; cada nodo se suscribe a
`senal.sala.<sala_id>` mientras tenga un participante de la sala.

- **Ventajas:** nodos intercambiables; reconexión, caída y despliegue usan
  el mismo camino; la URL no lleva nada y la autenticación ocurre antes de
  cualquier ruteo; la revocación se difunde a todos los nodos; < 1 ms extra
  en el sitio; el sujeto de sala ya lo exige el modo degradado.
- **Desventajas:** el núcleo NATS es *at-most-once* y no ordena entre
  publicadores: dos *commits* concurrentes desde dos nodos bifurcan el grupo
  MLS, y quien reconecta pierde lo publicado mientras no estaba. Un nodo
  comprometido con permiso sobre `senal.sala.>` ve metadatos de todo el
  sitio.

### A'. A + JetStream como secuenciador del DS

Como A, pero los mensajes **que cambian estado** (admisión, *commits*,
*proposals*, *Welcome*) van a un stream JetStream con CAS optimista.

- **Ventajas:** un solo mecanismo da orden total por sala y recuperación al
  reconectar; sin líder ni estado en el nodo; R=3 cuesta 1–3 ms × 17/s.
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
    falta (revocación, modo degradado): termina siendo B + A.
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

**Recomendada por el debate: A' con anclaje por sitio.** HAProxy
`leastconn` sobre nodos intercambiables, NATS núcleo para lo efímero,
JetStream con CAS para lo que cambia estado, y la sala anclada al sitio que
indica el token.

R y S llegaron por separado a lo mismo. Lo que se resolvió:

- **A contra B:** B pierde su única ventaja (secuenciar en memoria) en la
  primera falla, necesita el bus igual y expone la sala antes de autenticar.
- **Orden MLS (S2 de S, A' de R):** núcleo NATS no alcanza; JetStream con
  `Nats-Expected-Last-Subject-Sequence` secuencia y permite recuperar.
- **Sala partida entre sitios (R):** el KV `salas` es por sitio; si médico y
  paciente resolvieran sitios distintos, se pedirían dos asignaciones. Se
  resuelve con el sitio ancla en el token.
- **DPoP (S):** la adaptación supone "misma clave DPoP" al reconectar, cosa
  que solo se sabe verificando una prueba. Se exige una por conexión.
- **Quién rota la época MLS periódicamente:** el cliente del médico, que
  también emite el *Remove* al revocar; reduce conflictos de CAS.
- **Nombres:** "época MLS" (claves) y "época de asignación" (campo de
  `salas`) son cosas distintas y se nombran siempre con su calificativo.

## Justificación

- **Disponibilidad:** caer un nodo cuesta una reconexión sin pérdida de
  mensajes de estado; sin JetStream se degradan altas, no llamadas.
- **Cero fluctuación:** el orden total evita bifurcaciones MLS; la
  reconexión con la misma clave no rota la época ni pide cuadro clave.
- **Protección:** autenticación ligada a DPoP antes de suscribir a nada; la
  URL no lleva token ni sala; el DS sigue sin poder inyectar miembros.
- **Simplicidad, costo y solo IaaS:** NATS ya se opera; sin remapeos en
  despliegues; ~8 VM propias para todo el país.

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
   revocadas, `sitio` = el propio y sala vigente.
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

**Re-anclaje:** solo cuando el sitio ancla se declara caído (la señal que
lo retira de PowerDNS), nunca por decisión de un cliente, que si no lo
alcanza reintenta con *backoff* mientras el medio sigue.

## Consecuencias

- **Dependencia hacia [identidad](identidad-y-control-de-acceso.md):** debe
  extender DPoP a la señalización (una prueba por conexión WSS, con *nonce*
  del servidor).
- **Dependencia hacia [asignación](asignacion-de-servidores-de-medios.md):**
  el paso 1 del flujo debe leer el **sitio ancla del token**; el DNS resuelve
  `senal-<sitio>`, no el sitio más cercano.
- **Permisos NATS de la señalización:** pub/sub en `senal.sala.>` y
  `ds.>`, lectura de `salas`, publicación en `orq.*`, suscripción a
  `consulta.revocada.>` importado. Nada clínico; nunca escritura en `salas`.
- **Límites en HAProxy (supuestos):** ≤ 20 conexiones **sin autenticar** por
  IP y tasa de apertura en *stick-table*; **sin límite por IP** para las
  autenticadas (CGNAT móvil), sí por jkt; tramas ≤ 64 KiB (entra un
  *Welcome* con cadena X.509); ≤ 50 msg/s por conexión; `timeout tunnel` =
  duración máxima de la consulta; chequeo de salud por puerto de
  administración.
- **Logs:** sin tokens ni cuerpos; IP 30 días ([protección](proteccion-del-trafico.md)).
- **Despliegue:** drenado por lotes (≤ 10 % de conexiones/min).
- **Dimensionamiento (supuesto, a validar):** 4 nodos por sitio (2 vCPU,
  4 GB), ≤ 8.000 WSS cada uno: un sitio absorbe las ≈ 22.000 del país con un
  nodo caído. HAProxy: unos 4.000–5.000 handshakes TLS/s en la tormenta, con
  ECDSA P-256 (conocimiento general, a medir).

### Modos de falla

| Falla | Efecto | Respuesta |
|---|---|---|
| Cae un nodo | Sus WSS se cortan; el medio sigue | HAProxy lo saca; reconexión con *jitter* a otro nodo, paso 3 y relectura de `ds` desde su secuencia; sin rotar época MLS. < 2 s |
| Cae un HAProxy | Se cortan los WSS de su VIP (la mitad) | keepalived mueve la VIP; reconexión con *jitter* |
| JetStream sin quórum o bus caído | Sin altas, admisiones ni rotación | La época MLS vigente sigue cifrando; el medio no se corta; nunca se degrada a sin cifrar |
| Cae el sitio ancla | WSS y salas de SFU del sitio caen | Re-anclaje en el otro sitio por la lista firmada ([despliegue](despliegue-geografico-y-continuidad.md)) |
| Token robado sin la clave DPoP | — | Rechazo en el paso 3 |
| Token y clave DPoP robados | Desplaza la sesión | Dispositivo comprometido: el médico ve el cambio en el roster MLS |
| Inundación sin autenticar | Nodo saturado | Límites de HAProxy; cierre a los 5 s |
| Nodo comprometido descarta o reordena *commits* | Disponibilidad, no confidencialidad | MLS rechaza *commits* inválidos; el cliente cambia de nodo tras 2 fallos |

## Verificación

| Qué | Umbral | Origen |
|---|---|---|
| Matar un nodo con 8.000 WSS | p95 < 2 s; 0 rotaciones de época MLS por reconexión; 0 cortes de medio | despliegue; adaptación |
| Caída del sitio ancla en pico | señalización p95 ≤ 5 s | despliegue |
| *Commits* concurrentes en la misma época (1.000 salas, 2 nodos) | 0 grupos bifurcados | protección |
| Matar nodos en plena rotación | 0 mensajes de estado perdidos; 0 cuadros indescifrables > 1 s | protección |
| Salas con participantes en sitios distintos sin caída declarada | 0 | elección |
| *Rolling* de todos los nodos en pico | 0 cortes de medio; ≤ 10 %/min reconectando | orquestación |
| Latencia de eventos entre nodos del sitio | p99 < 50 ms | supuesto |
| Token reenviado sin prueba DPoP o con otra clave | 100 % rechazado | identidad |
| WSS sin autenticar a los 5 s | 100 % cerrados | supuesto |
| Tokens o `sala_id` en URL o logs de HAProxy | 0 coincidencias | elección |
| Revocación de una consulta: WSS cerrados en todos los nodos | p99 < 1 s | supuesto |
| Escritura en `$KV.salas.>` desde la señalización | 0 éxitos | asignación |
| Suscripción de la señalización a sujetos clínicos | 0 éxitos | descomposición |
| Escaneo del bus y de `DS` en busca de DNI, nombre o `paciente_id` | 0 | claim-check |
| Inventario Terraform: LB gestionado | 0 recursos | PR-001, p. 1 |

## Votación del equipo

Cada integrante indica qué alternativa prefiere (por su letra o nombre en la
sección Alternativas, o "la recomendada por el debate") y la justifica en
pocas líneas.

### Lucas

**Voto:**

**Justificación:**

### Mateo

**Voto:**

**Justificación:**

### Manu

**Voto:**

**Justificación:**

### Pablo

**Voto:**

**Justificación:**
