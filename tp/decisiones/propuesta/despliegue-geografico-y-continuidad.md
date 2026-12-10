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
- PR-003 aceptó una réplica asíncrona en el sitio de DR. En este caso,
  perder una receta emitida u observación confirmada dejaría sin efecto una
  confirmación dada al usuario. La validación de firma y su auditoría se
  distinguen de la dispensa, que realiza y registra la farmacia.
- La disponibilidad se mide como proporción de operaciones completadas
  (consultas y recetas), no solo como tiempo operativo (EXT-001,
  «Calidad»).

**Carga acordada:** 200 consultas activas simultáneas y espera dimensionada
por separado. [Requisitos de producto](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación).

## Alternativas

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **A. Activo-pasivo completo** | Simple; un solo escritor | La caída del sitio activo corta todo el país, incluido el video. Deja ociosa la mitad de los medios. El camino de conmutación casi no se ejercita. Descartada |
| **B. Activo-activo con base multimaestro** (BDR, Spock) o SQL distribuido (YugabyteDB) | Los dos sitios escriben | El multimaestro asíncrono requiere resolver asignaciones y escrituras clínicas concurrentes. El SQL distribuido requiere diseñar y operar los dominios de falla del quórum de datos. |
| **C. Sin estado activo-activo, más datos con primario único y réplica síncrona en el otro sitio** | Permite conservar las escrituras confirmadas si la réplica del otro sitio confirmó su persistencia | Cada `COMMIT` paga el RTT entre sitios. Sin bordes, las zonas remotas quedan a 40–60 ms del SFU |
| **D. C más bordes SFU/TURN por región y desborde IaaS** | Lo de C, con video cerca del paciente remoto. La caída de un núcleo no corta las salas de borde | Hardware fuera de la sala cofre; más inventario de secretos TURN |
| **E. Partición por jurisdicción** | Los dos sitios escriben | Dos clústeres que operar. Las operaciones entre jurisdicciones pueden cruzar primarios. |
| **F. Modo isla provincial** | El borde sigue operando aislado | Lleva datos y secretos a sitios con menor seguridad y crea escritores divergentes. Descartada |
| **G. Anycast BGP propio** | Conmuta el ingreso sin depender del DNS | Exige ASN y bloque de direcciones propios (LACNIC) y acuerdos con los carriers. Rompe sesiones largas ante cambios de ruta. Descartada |

## Elección

**Recomendada por el debate: D.** Los planos sin estado y de medios operan
activo-activo. El borrador evalúa PostgreSQL y Patroni autooperados, con
primario único y acuse síncrono obligatorio en otro sitio. Los bordes se
justifican con mediciones de demanda y rutas.
El desborde IaaS nacional es opcional.

| Sitio | Ubicación (supuesto) | Qué corre |
|---|---|---|
| **Núcleo A** | AMBA, operador 1 | Patroni, Keycloak, núcleo clínico, NATS, OpenBao, HSM, Ceph RGW, sellador, señalización, SFU/TURN base, PowerDNS |
| **Núcleo B** | Córdoba, operador 2, otro tránsito | Lo mismo que A |
| **Bordes** | Candidatos en NOA, NEA, Cuyo y Patagonia, sujetos a medición | SFU/TURN y *leaf node* NATS de la cuenta de medios |
| **Testigo etcd** | Colocation candidato en Gran Mendoza (Cuyo), independiente de AMBA y Córdoba | Dos VMs separadas, una por clúster etcd, con estado de coordinación |
| **Desborde** | Solo Argentina. Proveedor y capacidad pendientes de verificación | SFU/TURN |

Con AMBA fuera de servicio y luego con Córdoba fuera de servicio, la
capacidad propia del otro núcleo debe sostener hasta 200 consultas
activas en total, incluidas las salas que se reconectan, con bordes
y desborde indisponibles. La prueba se ejecuta en ambos sentidos.
Hay que calcular el margen efectivo por sitio y ruta con el perfil de
video acordado y medir la ráfaga de reconexiones. El desborde nacional
se evalúa para demanda adicional. El plano de datos se dimensiona para
la carga completa en cada núcleo.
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
  - *Resolución aceptada:* buscar el tercer colocation en Gran Mendoza
    (Cuyo) según la
    [decisión de ubicación](../aceptado/ubicacion-del-testigo-de-quorum.md).
    La instalación puede coincidir con un borde si cumple los criterios
    de operación.
- **Confirmación clínica tras perder un sitio.** Se confirma una escritura
  clínica después de persistirla en ambos sitios. Tras perder la copia
  remota, las nuevas operaciones quedan pendientes hasta restablecerla.
  Activar un escritor local adelantaría la confirmación, con riesgo de
  perder sus operaciones si también falla el sitio sobreviviente.
  Mecanismo propuesto: las réplicas del mismo sitio que el primario llevan
  la etiqueta `nosync` de Patroni, así que el conjunto síncrono solo tiene
  réplicas del otro sitio, con `synchronous_mode_strict`. Como PostgreSQL
  hace visible un `COMMIT` local antes del acuse remoto, al encontrar una
  entrada existente por su clave de idempotencia `api-clinica` comprueba en
  `pg_stat_replication` que una réplica remota ya persistió esa posición del
  WAL antes de responder «confirmada»; si no, responde pendiente.
  Las transacciones de admisión usan `synchronous_commit = local` y no
  esperan la copia remota, para seguir admitiendo con un sitio caído
  ([admisión](admision-y-recuperacion-de-consultas.md)).
- **Respaldo y restauración.** El borrador usa archivado continuo de WAL,
  copia cifrada aislada y restauración ensayada con objetivo inicial de
  4 h para la base clínica. La implementación candidata usa pgBackRest
  para restaurar a un punto anterior al incidente. La frecuencia de
  copias y ensayos se valida con un tamaño de base representativo.
- **Promoción forzada sin quórum (S).** Solo es manual, con dos operadores
  y constancia de aislamiento del primario anterior. Debe verificarse que
  exista un solo escritor antes de habilitar nuevas confirmaciones.
- **OpenBao.** Va con 3 votantes en A y 2 no votantes en B (S); se rechazó
  un tercer colocation por costo. *Condición de R:* como el desborde se
  enciende justo mientras OpenBao puede estar caído, sus credenciales se
  emiten por adelantado.
- **RTO de medios de un sitio caído.**
  - *Posiciones:* S pedía ≤ 5 s y R, < 10 s.
  - *Objetivo propuesto:* p95 ≤ 10 s y máximo de 30 s para llamadas
    afectadas con clientes y rutas utilizables. Se verifica con hasta
    200 salas afectadas y 400 participantes.

## Justificación

El modo se eligió por plano, según su estado. PR-001, p. 2, pide
continuidad ante fallas. Los valores de RTO y RPO que siguen son objetivos
del diseño. Para medios se usa la [carga y recuperación acordadas](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación)
y la política de confirmación define el RPO clínico ante un solo sitio.

| Plano | Modo | RPO | RTO nodo | RTO sitio |
|---|---|---|---|---|
| Medios (SFU/TURN) | Activo-activo; sala fija a un SFU | n/a | < 2 s *worker*, < 3 s VM ([topología](topologia-de-transmision-de-video.md)) | Salas en borde o B: 0. Salas del sitio caído: p95 ≤ 10 s y máximo de 30 s |
| Señalización y orquestador | Activo-activo; sala anclada a su sitio | n/a: se recrea desde el cliente | < 2 s | ≤ 5 s |
| HC, recetas, consentimiento, auditoría | Primario único propuesto, con confirmación clínica condicionada a copia remota | 0 para escrituras clínicas confirmadas ante la pérdida de un sitio | < 30 s, supuesto | Promoción ≤ 60 s como supuesto. Nueva confirmación tras recuperar la copia remota |
| Validación de farmacias | Portal propio. La respuesta depende de la evidencia de firma y del registro de auditoría | Pendiente para auditoría degradada | Por medir | Por acordar según la política de evidencia y auditoría durante la promoción |
| Identidad (Keycloak) | Activo-activo sobre la misma base | 0 | < 30 s | Logins ≤ 60 s; consultas en curso: 0 |
| Estudios (Orthanc + Ceph RGW, propuestos) | Tránsito local y copia definitiva en ambos sitios para confirmar | 0 para aportes incorporados, según la propuesta de estudios. El tránsito puede requerir otra subida | Por validar | Lectura ≤ 60 s, supuesto |
| Eventos clínicos (NATS JetStream) | Un clúster R=3 por sitio, *gateways* y espejo asíncrono | Recuperación desde el outbox retenido; medir atraso del espejo | atraso < 5 s | Drenaje ≤ 2 min desde que vuelven el destino y el outbox, con hasta 1.000 eventos pendientes |
| Secretos (OpenBao) | 3 votantes en A y 2 no votantes en B | Depende de la última copia recuperable en B | < 30 s | ≤ 30 min como objetivo de recuperación manual, si está disponible la clave de desellado |
| Firma (HSM) | Dos HSM por sitio | según [custodia](custodia-de-claves-y-firma-de-recetas.md) | — | — |

Cómo funciona cada pieza:

- **Control del primario.** Se proponen dos nodos por sitio y tres
  votantes de etcd. Para promover, hay que comprobar que la réplica
  conserva las escrituras confirmadas y que el primario anterior ya no
  puede escribir. Se verificará el mecanismo de aislamiento en pruebas
  de partición. El quórum de control autoriza la promoción y la copia
  remota condiciona la confirmación de escrituras clínicas.
- **Elegibilidad del acuse.** La sincronía estricta de Patroni bloquea
  escrituras si falta una réplica síncrona elegible. Hay que configurar
  y comprobar que el conjunto que permite confirmar cubre al menos una
  réplica del otro sitio antes y después de cada promoción. En pruebas
  se debe aislar el enlace WAN dejando sanas las réplicas locales,
  romper el camino de respuesta al cliente y verificar el reintento.
  [Patroni, modos de replicación](https://patroni.readthedocs.io/en/latest/replication_modes.html) · [Patroni, alta disponibilidad multisede](https://patroni.readthedocs.io/en/latest/ha_multi_dc.html).
- **API núcleo.** Está caliente en los dos sitios. El HAProxy de cada sitio
  rutea al sitio del primario, según la API REST de Patroni. Así cada
  petición paga **un** cruce WAN (≈ 10 ms, conocimiento general) y no uno
  por consulta SQL.
- **Ingreso.** PowerDNS con GeoIP y DNSSEC (TTL de 30 s, KSK en el HSM). La
  app lleva una lista firmada de los endpoints de A y B y conmuta sola. El
  SFU se entrega por IP en la respuesta de señalización.
- **Medios.** Las sesiones no se preservan entre sitios: se reconectan. Las
  claves por cuadro siguen en los clientes, así que solo se renegocian ICE y
  DTLS-SRTP por salto. Orden de asignación: borde nacional → núcleo disponible → desborde nacional habilitado.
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
   bordes y de B siguen mientras sus transportes estén sanos. La
   asignación autorizada se recupera desde el quórum de medios.
2. **≈ 2 s.** Los clientes detectan la falta de RTP o del WebSocket (no
   esperan el *consent freshness* de ICE). Reconectan a la señalización de B
   según su lista, con *backoff* y *jitter*.
3. El orquestador de B recrea la sala con el token de consulta y asigna un
   SFU según el orden y la regla de admisión, con una autoridad de
   asignación disponible. Hay ICE y DTLS nuevos y un
   cuadro clave. Medios en p95 ≤ 10 s y máximo de 30 s en las
   condiciones cubiertas.
4. En paralelo, etcd (B más el testigo) conserva el quórum. El *lock* expira
   (TTL de 30 s, supuesto). El Patroni de A, si sigue vivo, se degrada solo o
   lo reinicia el *watchdog*. Patroni promueve B1, que estaba en el quórum.
   No se pierde ningún `COMMIT`.
5. HAProxy de B apunta al nuevo primario. La recuperación del primario
   permite atender las funciones compatibles con la política de lectura.
6. Mientras no se recupere una copia en un segundo sitio, la aplicación
   presenta las observaciones y la emisión de recetas como pendientes.
   Los reintentos conservan el identificador de operación. En farmacia se
   aplica la [política propuesta de evidencia y auditoría](registro-y-validacion-de-recetas.md#fallas).
7. Keycloak de B atiende los logins. Las consultas en curso siguen con el
   token de consulta y el JWKS en caché.
8. El chequeo de salud retira A de PowerDNS. El relay de B republica el
   outbox pendiente y los consumidores deduplican por ID.
9. Se solicita el desborde según el
   [umbral y la previsión de capacidad](../aceptado/activacion-del-desborde-de-medios.md).
   Mientras arranca, rige la prioridad de admisión indicada arriba.
   El alta sigue el mecanismo de
   [credenciales por nodo](orquestacion-y-despliegue.md#elección).
10. **Failback manual en horario valle:** A vuelve como réplica
    (`pg_rewind`), se verifica la cadena Merkle completa y recién entonces se
    devuelve el primario.

### Otras fallas

| Falla | Respuesta |
|---|---|
| Cae B (réplica) | A conserva al primario si tiene quórum. Se aplazan confirmaciones clínicas hasta recuperar la copia remota |
| Cae el testigo | A y B conservan el quórum (2 de 3) |
| Se corta el enlace A–B | Solo el lado con quórum puede ejercer el rol primario. Se aplazan las confirmaciones clínicas sin copia remota |
| A caído y testigo inaccesible | Solo lectura. Promoción forzada manual: dos operadores, constancia de apagado (PDU, BMC o *remote hands*), auditada |
| OpenBao de A caído | Se propone recuperar en ≤ 30 min desde una instantánea Raft en B, siempre que el HSM de B pueda usar el material de desellado. Queda por definir cómo asegurar esa disponibilidad. Las credenciales cacheadas duran ≥ 24 h |
| Cae un borde | ICE restart al núcleo más cercano; RTT peor (≤ 80 ms), sin corte de servicio |
| Provincia aislada de Internet | Sin modo isla: se aplican los modos degradados de la decisión 10 |
| Corte de enlaces internacionales | Puede impedir el alta de desborde nacional con plano de control externo. La recuperación de medios usa la reserva propia nacional |
| Borrado lógico o *ransomware* replicado | PITR desde el WAL en el otro sitio, o copia fuera de línea |
| Robo de un nodo de borde | El disco no se desbloquea fuera de la red. Su secreto TURN se revoca en ≤ 15 min |

## Consecuencias

- **Testigo y etcd.** El árbol de Patroni en etcd no guarda secretos (se
  verifica en CI). El testigo usa mTLS y WireGuard, con solo los puertos de
  etcd abiertos hacia los núcleos.
- **Respaldo.** pgBackRest con archivo continuo de WAL hacia Ceph RGW con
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
- **Riesgos.** Una caída prolongada retrasa la confirmación de
  observaciones y recetas. Si el sobreviviente pierde también el testigo,
  la promoción automática queda bloqueada.

### Ubicación y validación del testigo

La [decisión de ubicación](../aceptado/ubicacion-del-testigo-de-quorum.md)
fija el emplazamiento y las pruebas para elegir el establecimiento.
En el ensayo clínico se mide además el tiempo de promoción cuando
queda accesible el testigo y se verifica que la promoción automática
se bloquee si el sobreviviente también pierde el testigo.

## Verificación

| Qué | Umbral | Origen |
|---|---|---|
| Simulacro trimestral: apagar A en hora pico con carga sintética | 0 escrituras clínicas confirmadas perdidas y 0 nuevas confirmaciones sin copia remota. Medir promoción, tiempo de recuperación de medios y cierres por desconexión | Política de confirmación y objetivos por plano |
| Apagar A con IaaS indisponible y demanda sostenida dentro de la carga cubierta por la reserva nacional | Medir la recuperación de las consultas activas contra los mismos objetivos de medios. Si se agota la capacidad de admisión, se encolan nuevos ingresos | regla de la [plataforma](plataforma-de-infraestructura.md#capacidad-de-medios-y-admisión-en-picos) |
| Partición A–B con el testigo visible solo desde B | Un solo primario en todo momento. Como máximo una asignación de médico por pedido | alcance de atención bajo demanda |
| Caída separada de AMBA, Córdoba y del testigo | En cada caso quedan dos votos alcanzables por clúster. Con caída de un núcleo se miden p95 ≤ 10 s y máximo de 30 s sin medios para las llamadas afectadas dentro del escenario cubierto | [carga y recuperación](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación) |
| Switchover planificado de Patroni | Mensual, en horario valle | supuesto |
| `COMMIT` síncrono A–B | p95 < 20 ms | supuesto |
| p95 de `api-clinica` desde el sitio sin primario | < 300 ms | supuesto |
| Restauración PITR y desde la copia fuera de línea | Mensual; RTO ≤ 4 h | Objetivo de recuperación supuesto. Ley 25.326, art. 9, como requisito general de seguridad |
| Promoción forzada (ensayo del runbook) | ≤ 30 min desde la decisión | supuesto |
| OpenBao caído: recuperación en B y alta de un SFU de desborde | ≤ 30 min; el desborde sirve salas; 0 consultas cortadas | supuesto |
| Caída de un borde | 0 salas sin reconectar en 10 s | supuesto |
| Robo simulado de un borde | No desbloquea fuera de la red; TURN revocado ≤ 15 min | supuesto |
| Cadena Merkle tras failover y failback | 0 huecos | [identidad](identidad-y-control-de-acceso.md) |
| Escaneo del árbol etcd en CI | 0 secretos | regla de la plataforma |
| Inventario y asignación de SFU/TURN | 0 nodos de medios habilitados fuera de Argentina | requisitos de producto |
| SLO mensual | Medios en ≤ 30 s para ≥ 99,95 % de las reservas elegibles desde la transición a Reservada. Desde el primer intento, ≥ 99 % de los pedidos elegibles con medios en ≤ 15 min, hasta 1.000 pedidos/h con dotación acorde | Objetivos propuestos |
| Drenaje de eventos clínicos | Con 1.000 mensajes pendientes y llegadas de 200/min, verificar 20 eventos/s aplicados en destino y un único efecto por identificador. Medir ≤ 2 min desde la disponibilidad del destino y del outbox hasta aplicar el último pendiente | Supuesto de cinco minutos de corte a carga de referencia |
| Capacidad de Internet por núcleo | Probar 4 Gbps simétricos útiles aun con una ruta caída. Presupuesto de 0,92 Gbps/sentido de medios, hasta otros 0,92 de relay con tramo público adicional y 1 Gbps/sentido agregado para estudios. Si la red pública lleva réplicas, se calcula esa carga además | Supuesto conservador |
