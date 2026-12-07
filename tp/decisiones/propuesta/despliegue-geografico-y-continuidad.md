# Despliegue geográfico y continuidad

## Contexto

Esta decisión fija los sitios, el modo de operación de cada plano, el RTO y
el RPO de cada uno y el flujo de conmutación ante fallas. Parte de las
decisiones previas:

- [Plataforma de infraestructura](plataforma-de-infraestructura.md): datos
  y claves en dos colocation nacionales de operadores distintos; bordes
  provinciales solo con SFU/TURN; IaaS solo para el desborde y el testigo de
  quórum; sin quórum, la base pasa a solo lectura.
- [Descomposición del sistema](descomposicion-del-sistema.md): plano de
  medios aparte, núcleo con roles, un clúster PostgreSQL, NATS y outbox.
- [Topología de transmisión de video](topologia-de-transmision-de-video.md):
  SFU con cifrado por cuadro y claves en los clientes.
- [Identidad y control de acceso](identidad-y-control-de-acceso.md):
  Keycloak en los dos sitios y copia WORM de la auditoría en el otro sitio.

Requisitos y antecedentes que la motivan:

- La consigna exige "operación continua ininterrumpida ante cualquier
  eventualidad o fallas en zonas remotas", "cero fluctuación" y alcance
  nacional (PR-001, p. 2).
- PR-007 penalizó no cuantificar la disponibilidad; PR-005, no documentar de
  punta a punta el failover del SFU con estado.
- PR-003 aceptó una réplica asíncrona en el sitio de DR, con pérdida de
  "segundos o minutos". Acá no alcanza: perder una receta emitida habilita
  la doble dispensa.
- La disponibilidad se mide como proporción de operaciones completadas
  (consultas y recetas), no solo como tiempo operativo (EXT-001,
  «Calidad»).

**Carga (supuesto):** 10.000 consultas simultáneas en el pico.

## Alternativas

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **A. Activo-pasivo completo** | Simple; un solo escritor | La caída del sitio activo corta todo el país, incluido el video. Deja ociosa la mitad de los medios. El camino de conmutación casi no se ejercita. Descartada |
| **B. Activo-activo con base multimaestro** (BDR, Spock) o SQL distribuido (YugabyteDB) | Los dos sitios escriben | Con multimaestro asíncrono, dos farmacias pueden dispensar la misma receta. El consenso exige tres sitios con datos, contra la regla de la plataforma (sin datos en IaaS). Descartada |
| **C. Sin estado activo-activo, más datos con primario único y réplica síncrona en el otro sitio** | RPO 0 ante la pérdida de un sitio; la dispensa sigue siendo un `UPDATE` local | Cada `COMMIT` paga el RTT entre sitios. Sin bordes, las zonas remotas quedan a 40–60 ms del SFU |
| **D. C más bordes SFU/TURN por región y desborde IaaS** | Lo de C, con video cerca del paciente remoto. La caída de un núcleo no corta las salas de borde | Hardware fuera de la sala cofre; más inventario de secretos TURN |
| **E. Partición por jurisdicción** | Los dos sitios escriben | Dos clústeres que operar. Las consultas y dispensas entre provincias cruzan primarios. El volumen (10² eventos/s) no lo justifica. Queda como evolución para la [decisión 13](registro-y-validacion-de-recetas.md) |
| **F. Modo isla provincial** | El borde sigue operando aislado | Lleva datos y secretos a sitios con menor seguridad y crea escritores divergentes. Descartada |
| **G. Anycast BGP propio** | Conmuta el ingreso sin depender del DNS | Exige ASN y bloque de direcciones propios (LACNIC) y acuerdos con los carriers. Rompe sesiones largas ante cambios de ruta. Descartada |

## Elección

**Recomendada por el debate: D.** Los planos sin estado y de medios operan
activo-activo. PostgreSQL tiene un primario único con quórum síncrono entre
sitios. Se suman cuatro bordes y el desborde en IaaS.

| Sitio | Ubicación (supuesto) | Qué corre |
|---|---|---|
| **Núcleo A** | AMBA, operador 1 | Patroni, Keycloak, núcleo clínico, NATS, OpenBao, HSM, MinIO, sellador, señalización, SFU/TURN base, PowerDNS |
| **Núcleo B** | Córdoba, operador 2, otro tránsito | Lo mismo que A |
| **Bordes** | NOA (Tucumán), NEA (Resistencia o Posadas), Cuyo (Mendoza), Patagonia (Neuquén) | SFU/TURN y *leaf node* NATS de la cuenta de medios |
| **Testigo etcd** | 1.º borde de Cuyo (VM dedicada); 2.º región IaaS del exterior; **nunca** la Local Zone de Buenos Aires | Un votante etcd, sin datos ni secretos |
| **Desborde** | Orden: Local Zone de Buenos Aires → región sudamericana | SFU/TURN |

Como punto de partida para el dimensionamiento, cada núcleo prevé el 50 %
del pico de medios y los bordes su demanda regional más el 30 %. Queda por
validar que, si cae un núcleo, el otro y los bordes tengan reserva para
recuperar las llamadas en curso dentro de los objetivos de reconexión.
El desborde absorbe demanda adicional en picos. El plano de datos se
dimensiona al 100 % en cada sitio.
Se agregan bordes (por ejemplo, Patagonia sur) cuando el RTT p95 de las
capitales supera 40 ms, según el criterio de la plataforma.

Así se resolvió el debate entre el arquitecto de rendimiento (R) y el de
seguridad (S):

- **Testigo.**
  - *Posiciones:* S lo quería en el país; R, fuera del AMBA.
  - *Argumento:* la Local Zone se correlaciona con el núcleo A. Un apagón
    o un corte de fibra en el AMBA tumba los dos a la vez y deja el país en
    solo lectura por **una** falla. Además, la Local Zone depende del plano
    de control de su región padre, en el exterior.
  - *Resolución:* el borde de Cuyo cumple las dos condiciones (en el país y
    fuera de los dos núcleos). S lo concedió.
- **Configuración síncrona.**
  - *Posiciones:* S proponía `ANY 1` entre las réplicas remotas; R, un
    quórum `ANY 2 (A2, B1, B2)`.
  - *Argumento:* como hay un solo par local, dos acuses cualesquiera
    incluyen uno remoto. La latencia es la misma.
  - *Resolución:* se eligió `ANY 2`. Si cae B, baja a `ANY 1 (A2)` y
    conserva el RPO 0 ante la falla de un nodo, que `ANY 1` remoto perdía.
- **Replicación no es respaldo (S).** Se agregaron pgBackRest con PITR,
  copia fuera de línea semanal y restauración mensual de prueba.
- **Promoción forzada sin quórum (S).** Solo es manual, con dos operadores
  y constancia de apagado. Es el único camino a una doble dispensa.
- **OpenBao.** Va con 3 votantes en A y 2 no votantes en B (S); se rechazó
  un tercer colocation por costo. *Condición de R:* como el desborde se
  enciende justo mientras OpenBao puede estar caído, sus credenciales se
  emiten por adelantado.
- **RTO de medios de un sitio caído.**
  - *Posiciones:* S pedía ≤ 5 s y R, < 10 s.
  - *Resolución:* p50 ≤ 5 s y p95 ≤ 10 s, porque unas 5.000 salas que
    reconectan a la vez necesitan *backoff* con *jitter*.
- **SFU fuera del país.** Se admite con E2EE confirmado por los dos
  clientes. La topología D lo garantiza en todas las salas.

## Justificación

El modo se eligió por plano, según su estado.

| Plano | Modo | RPO | RTO nodo | RTO sitio |
|---|---|---|---|---|
| Medios (SFU/TURN) | Activo-activo; sala fija a un SFU | n/a | < 2 s *worker*, < 3 s VM ([topología](topologia-de-transmision-de-video.md)) | Salas en borde o B: 0. Salas del sitio caído: p50 ≤ 5 s, p95 ≤ 10 s |
| Señalización y orquestador | Activo-activo; sala anclada a su sitio | n/a: se recrea desde el cliente | < 2 s | ≤ 5 s |
| HC, recetas, consentimiento, auditoría | Patroni con primario único y quórum `ANY 2`, no estricto | **0** | < 30 s | ≤ 60 s de escritura; lectura continua |
| Validación de farmacias | Activo-activo; sigue al primario | 0 | < 30 s | ≤ 60 s; durante la promoción la dispensa se rechaza |
| Identidad (Keycloak) | Activo-activo sobre la misma base | 0 | < 30 s | Logins ≤ 60 s; consultas en curso: 0 |
| Estudios (Orthanc + MinIO) | Replicación asíncrona entre sitios | ≤ 15 min (se pueden volver a pedir al origen) | < 30 s | Lectura ≤ 60 s |
| Eventos (NATS JetStream) | Un clúster R=3 por sitio, *gateways* y espejo asíncrono | 0 efectivo: el outbox republica | atraso < 5 s | atraso ≤ 2 min |
| Secretos (OpenBao) | 3 votantes en A y 2 no votantes en B | 0 | < 30 s | ≤ 30 min, recuperación manual sin cortar consultas |
| Firma (HSM) | Dos HSM por sitio | según [custodia](custodia-de-claves-y-firma-de-recetas.md) | — | — |

Cómo funciona cada pieza:

- **Patroni.** Dos nodos por sitio y etcd con 1 + 1 + 1 votantes. Solo se
  promueve un nodo que estaba en el quórum síncrono; *watchdog* obligatorio
  con *fencing* doble; alerta activa mientras el RPO de sitio sea mayor que
  0. El modo *quorum* requiere Patroni ≥ 4 (conocimiento general, a
  verificar); si no está disponible, se usa `ANY 1` remoto.
- **API núcleo.** Está caliente en los dos sitios. El HAProxy de cada sitio
  rutea al sitio del primario, según la API REST de Patroni. Así cada
  petición paga **un** cruce WAN (≈ 10 ms, conocimiento general) y no uno
  por consulta SQL.
- **Ingreso.** PowerDNS con GeoIP y DNSSEC (TTL de 30 s, KSK en el HSM). La
  app lleva una lista firmada de los endpoints de A y B y conmuta sola. El
  SFU se entrega por IP en la respuesta de señalización.
- **Medios.** Las sesiones no se preservan entre sitios: se reconectan. Las
  claves por cuadro siguen en los clientes, así que solo se renegocian ICE y
  DTLS-SRTP por salto. Orden de asignación: borde → núcleo vivo → Local
  Zone → región sudamericana.
- **Admisión con capacidad nacional escasa.** La reserva nacional se
  destina primero a sostener las consultas activas y recuperar las
  interrumpidas. Dentro de la capacidad restante se mantiene la
  preferencia nacional para las guardias. Los nuevos ingresos pueden
  pasar al desborde cuando esté listo. Si se agota la capacidad de
  admisión, esperan hasta que se libere capacidad.
- **Costo.** El RTT AMBA–Córdoba se paga solo en el `COMMIT`. El video no
  lo paga, y la HC viaja por HTTPS con reenvío idempotente.

### Flujo: cae el núcleo A (primario) en hora pico

1. **t = 0.** Las salas con SFU en A pierden medios y WebSocket. Las de los
   bordes y de B siguen, porque su estado sala→SFU vive en el NATS KV de B o
   del borde.
2. **≈ 2 s.** Los clientes detectan la falta de RTP o del WebSocket (no
   esperan el *consent freshness* de ICE). Reconectan a la señalización de B
   según su lista, con *backoff* y *jitter*.
3. El orquestador de B recrea la sala con el token de consulta y asigna un
   SFU según el orden y la regla de admisión. Hay ICE y DTLS nuevos y un
   cuadro clave. Medios en p50 ≤ 5 s y p95 ≤ 10 s.
4. En paralelo, etcd (B más el testigo) conserva el quórum. El *lock* expira
   (TTL de 30 s, supuesto). El Patroni de A, si sigue vivo, se degrada solo o
   lo reinicia el *watchdog*. Patroni promueve B1, que estaba en el quórum.
   No se pierde ningún `COMMIT`.
5. HAProxy de B apunta al nuevo primario y el quórum pasa a `ANY 1 (B2)`,
   con alerta de RPO de sitio mayor que 0.
6. Durante los ≤ 60 s de la promoción:
   - las observaciones de HC quedan en el cliente y se reenvían de forma
     idempotente
     ([adaptación a conectividad limitada](adaptacion-a-conectividad-limitada.md));
   - la dispensa se rechaza (fallo cerrado) y la farmacia reintenta;
   - la emisión de recetas espera.
7. Keycloak de B atiende los logins. Las consultas en curso siguen con el
   token de consulta y el JWKS en caché.
8. El chequeo de salud retira A de PowerDNS. El relay de B republica el
   outbox pendiente y los consumidores deduplican por ID.
9. Si la ocupación supera el umbral preventivo (70 % como supuesto), se
   enciende el desborde con credenciales emitidas por adelantado
   (vigencia ≥ 24 h), sin depender de OpenBao. Mientras arranca, rige la
   prioridad de admisión indicada arriba.
10. **Failback manual en horario valle:** A vuelve como réplica
    (`pg_rewind`), se verifica la cadena Merkle completa y recién entonces se
    devuelve el primario.

### Otras fallas

| Falla | Respuesta |
|---|---|
| Cae B (réplica) | A sigue con `ANY 1 (A2)`; alerta de RPO de sitio > 0 |
| Cae el testigo | A y B conservan el quórum (2 de 3) |
| Se corta el enlace A–B | Solo el lado con quórum (con el testigo) mantiene el primario; el otro sirve medios y señalización |
| A caído y testigo inaccesible | Solo lectura. Promoción forzada manual: dos operadores, constancia de apagado (PDU, BMC o *remote hands*), auditada |
| OpenBao de A caído | Recuperación desde instantánea Raft en B, con *auto-unseal* por el HSM de B, en ≤ 30 min. Las credenciales duran ≥ 24 h y están cacheadas |
| Cae un borde | ICE restart al núcleo más cercano; RTT peor (≤ 80 ms), sin corte de servicio |
| Provincia aislada de Internet | Sin modo isla: se aplican los modos degradados de la decisión 10 |
| Corte de enlaces internacionales | Se pierden el desborde exterior y, si es el caso, el testigo exterior. El servicio nacional sigue |
| Borrado lógico o *ransomware* replicado | PITR desde el WAL en el otro sitio, o copia fuera de línea |
| Robo de un nodo de borde | El disco no se desbloquea fuera de la red. Su secreto TURN se revoca en ≤ 15 min |

## Consecuencias

- **Testigo y etcd.** El árbol de Patroni en etcd no guarda secretos (se
  verifica en CI). El testigo usa mTLS y WireGuard, con solo los puertos de
  etcd abiertos hacia los núcleos.
- **Actualización pendiente.**
  [Plataforma de infraestructura](plataforma-de-infraestructura.md) debe
  cambiar la ubicación preferida del testigo ("preferentemente en la Local
  Zone de Buenos Aires") por "borde de Cuyo; si no, región IaaS del
  exterior; nunca la Local Zone de Buenos Aires".
- **Respaldo.** pgBackRest con archivo continuo de WAL hacia MinIO con
  *object lock* en el otro sitio y credenciales distintas de las del DBA;
  copia cifrada fuera de línea semanal, con la clave en el HSM; restauración
  de prueba mensual (Ley 25.326, art. 9; conocimiento general).
- **OpenBao.** 3 votantes en A y 2 no votantes en B, coherente con la
  [custodia de claves](custodia-de-claves-y-firma-de-recetas.md). Ninguna
  admisión de consultas depende de OpenBao.
- **Bordes.** Secure Boot, sin SSH, LUKS con Clevis Shamir 1 de 2 contra
  los Tang de A y B, alojados en IXP o colocation con registro de acceso.
  Secreto TURN por nodo, rotado y revocable; la señalización emite la
  credencial efímera para el nodo asignado.
- **SFU en el exterior.** Solo con E2EE confirmado por los dos clientes, IDs
  opacos y sin registro de IP. Se evalúa forzar el relay por un coturn
  nacional para no exponer la IP del paciente; si no, queda como riesgo
  aceptado, sujeto a consulta legal.
- **NATS.** mTLS en los *gateways* y en los *leaf nodes*. El outbox sigue
  siendo la fuente de verdad.
- **Decisiones afectadas.**
  - [Orquestación y despliegue](orquestacion-y-despliegue.md): un clúster
    por sitio, nunca estirado entre A y B.
  - [Asignación de servidores de medios](asignacion-de-servidores-de-medios.md):
    debe adoptar el orden de asignación, la regla de admisión y la recreación
    de la sala en B.
  - [Historia clínica](historia-clinica-alcance-y-persistencia.md) y
    [registro de recetas](registro-y-validacion-de-recetas.md): definen el
    comportamiento en solo lectura. La partición por jurisdicción (E) queda
    como evolución.
- **Riesgos aceptados.** Una segunda falla de sitio mientras B está caído
  pierde lo escrito durante ese lapso. Si el testigo quedó en el exterior, un
  corte internacional sumado a la caída de un núcleo deja la base en solo
  lectura.

## Verificación

| Qué | Umbral | Origen |
|---|---|---|
| Simulacro trimestral: apagar A en hora pico con carga sintética | 0 `COMMIT` perdidos (LSN idéntico); escritura ≤ 60 s; medios p50 ≤ 5 s, p95 ≤ 10 s; ≤ 0,1 % de consultas cortadas | PR-001, p. 2; supuesto |
| Apagar A con IaaS indisponible y demanda sostenida dentro de la carga cubierta por la reserva nacional | Medir la recuperación de las consultas activas contra los mismos objetivos de medios. Si se agota la capacidad de admisión, se encolan nuevos ingresos | regla de la [plataforma](plataforma-de-infraestructura.md#capacidad-de-medios-y-admisión-en-picos) |
| Partición A–B con el testigo visible solo desde B | Un solo primario en todo momento; 0 dispensas dobles | invariante de recetas |
| Switchover planificado de Patroni | Mensual, en horario valle | supuesto |
| `COMMIT` síncrono A–B | p95 < 20 ms | supuesto |
| p95 de `api-clinica` desde el sitio sin primario | < 300 ms | supuesto |
| Restauración PITR y desde la copia fuera de línea | Mensual; RTO ≤ 4 h | supuesto; Ley 25.326, art. 9 |
| Promoción forzada (ensayo del runbook) | ≤ 30 min desde la decisión | supuesto |
| OpenBao caído: recuperación en B y alta de un SFU de desborde | ≤ 30 min; el desborde sirve salas; 0 consultas cortadas | supuesto |
| Caída de un borde | 0 salas sin reconectar en 10 s | supuesto |
| Robo simulado de un borde | No desbloquea fuera de la red; TURN revocado ≤ 15 min | supuesto |
| Cadena Merkle tras failover y failback | 0 huecos | [identidad](identidad-y-control-de-acceso.md) |
| Escaneo del árbol etcd en CI | 0 secretos | regla de la plataforma |
| SFU en el exterior sin E2EE confirmado | 0 salas | Ley 25.326, art. 12 (conocimiento general) |
| SLO mensual | Ingreso a consulta ≥ 99,95 %; consultas cortadas (> 5 s sin medios) < 0,1 %; recetas ≥ 99,9 %; dispensas dobles = 0 (invariante) | supuesto; operaciones completadas (EXT-001, «Calidad») |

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
