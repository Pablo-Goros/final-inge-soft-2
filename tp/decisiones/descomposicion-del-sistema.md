# Descomposición del sistema

**Estado:** propuesta

## Contexto

La consigna pide videollamadas HD en las que el médico vea estudios, recete
con firma digital y registre observaciones en la historia clínica (HC) "sin
interrumpir la transmisión". También exige "cero fluctuación", "protección
absoluta del tráfico contra intercepciones" y "operación continua
ininterrumpida ante cualquier eventualidad o fallas en zonas remotas"
(PR-001, p. 2). Si se usa nube pública, solo se admite IaaS. Por eso todo
componente, broker incluido, se opera sobre VMs propias (PR-001, p. 1).

Esta decisión fija las unidades de ejecución del sistema y cómo se comunican.
Es la base de la vista lógica y de desarrollo (4+1) y del nivel de
contenedores (C4).

Antecedentes y teoría:

- La devolución de Clases Virtuales critica: "La elección de un monolito
  modular no está correctamente justificada. ¿Es sólo un tema de latencia?
  ¿Por qué es tan crítico?" (PR-005). Por eso acá cada frontera se deriva de
  un criterio explícito.
- Los microservicios resuelven ante todo el crecimiento de la organización,
  "NO escalar". A cambio, traen transaccionalidad entre bases, complejidad de
  sistema distribuido y despliegues coordinados (EXT-001, «Microservicios»).
  "Es más fácil crear un servicio cuando duele que matar uno cuando sobra"
  (EXT-001, «Patrones a Nivel de Aplicación»).
- Los estilos se pueden combinar por subsistema (EXT-001, «Estilos
  Arquitectónicos»).
- Un broker es un SPOF con estado si no se replica (EXT-001, «Estilos
  Arquitectónicos», Broker).

### Criterio de corte

Un componente se ejecuta como unidad aislada **solo si difiere del resto en
al menos uno de estos ejes**. Cada eje se corresponde con un atributo:

1. **Modo de falla y aislamiento** (disponibilidad del video).
2. **Perfil de carga y escalado** (ancho de banda y UDP frente a CPU de
   negocio).
3. **Estado y cadencia de despliegue**: un proceso con sesiones en vivo no se
   reinicia como uno sin estado.
4. **Frontera de confianza**: actor externo, procesamiento de entrada no
   confiable (PDF, DICOM, SDP) o acceso a material criptográfico (HSM).

## Alternativas

### A. Monolito modular único (incluye señalización y control del SFU)

- **Ventajas:** un solo artefacto, transacciones locales, menos saltos de red
  y operación mínima.
- **Desventajas:**
  - Viola el eje 3: cada despliegue del código clínico reinicia la
    señalización y corta consultas en curso.
  - Viola el eje 1: una pérdida de memoria o una pausa de GC al procesar un
    PDF o un estudio comparte proceso con la sala.
  - Viola el eje 4: un RCE en el parser del PDF de farmacia corre con las
    credenciales de la HC.

### B. Microservicios por dominio (8 a 12 servicios con API gateway)

- **Ventajas:** aislamiento fino, credenciales por servicio, escalado y
  despliegue independientes.
- **Desventajas:**
  - Emitir una receta toca la consulta, la receta y la auditoría. Con bases
    separadas se necesitan sagas o 2PC (EXT-001, «Patrones a Nivel de
    Aplicación»). Una saga a medio ejecutar es una inconsistencia clínica y
    legal.
  - Cada salto síncrono suma latencia y un punto de falla, y exige
    cortacircuitos para evitar la bola de nieve de reintentos (EXT-001,
    «Patrones a Nivel de Comunicación»).
  - Con solo IaaS hay que operar cada servicio con su base, su certificado y
    su política de red, y la PKI interna es propia.
  - La motivación organizacional no aplica a un equipo chico.
  - No mejora el aislamiento del video, que ya resuelve el plano de medios.

### C. Híbrido: plano de medios separado y núcleo clínico como monolito modular

- **Ventajas:** el video sobrevive a fallas y despliegues del núcleo; las
  transacciones son locales; hay pocas piezas que operar.
- **Desventajas:** si el núcleo corre como un único proceso indiferenciado,
  la validación de farmacias y la firma heredan el problema del eje 4 de A.

### C'. Híbrido por planos y zonas de confianza, con el núcleo desplegado por roles

Igual que C, pero el artefacto del núcleo se despliega en **roles** aislados
por red, credenciales y perfil.

- **Ventajas:** suma el radio de impacto acotado de B y mantiene la
  transaccionalidad local y el pipeline único de C.
- **Desventajas:**
  - El núcleo escala como bloque dentro de cada rol.
  - Las fronteras entre módulos se pueden erosionar si no se verifican en CI.
  - Los perfiles y las políticas de red se vuelven configuración crítica.

### D. Variantes descartadas

- **Señalización embebida en el SFU:** acopla modos de falla. Si cae el SFU,
  se pierde también el canal para migrar la sala.
- **SOA con ESB:** resuelve la integración de sistemas heredados en grandes
  organizaciones (EXT-001, «SOA»). Acá no los hay, y el ESB sería un punto
  único de falla y de compromiso.

### Subsección: broker

**Necesidades:**

1. Pub/sub efímero de señalización entre nodos, de baja latencia. Se tolera
   perder mensajes porque el estado de la sala está aparte.
2. Eventos durables hacia ReNaPDiS, HCE federadas, notificaciones y el
   almacén de auditoría. Se requiere entrega al menos una vez y atómica con
   la transacción clínica.
3. Estado compartido de la asignación sala→SFU.

**Volumen (supuesto, a validar):** 10.000 consultas simultáneas en el pico
(supuesto unificado con la [plataforma](plataforma-de-infraestructura.md)),
unos 10 eventos de negocio por consulta. Da del orden de 10² eventos/s de
negocio y de 10³ a 10⁴ mensajes/s de señalización. El broker se elige por
operación, multisitio y aislamiento, no por rendimiento.

En todas las opciones, el productor escribe en un **outbox transaccional** en
PostgreSQL.

| Opción | Ventajas | Desventajas |
|---|---|---|
| Kafka (KRaft) | Retención y relectura de eventos, ecosistema maduro, ACL y mTLS. Apache 2.0 | Sobredimensionado para el volumen. Requiere 3+ brokers por sitio, JVM y ajuste de particiones. No sirve para el pub/sub efímero, así que exige una segunda tecnología. La retención larga es un riesgo si se publican datos sensibles |
| Redpanda | Compatible con Kafka y más liviano | Licencia BSL en la edición comunitaria (conocimiento general, a verificar). Riesgo de dependencia de proveedor |
| RabbitMQ con colas quorum | Maduro, Raft, confirmaciones por mensaje, vhosts y permisos | Multisitio por *federation* o *shovel* configurado a mano. El pub/sub efímero de baja latencia no es su fuerte. Sin relectura histórica |
| **NATS (núcleo + JetStream + KV)** | Un binario en Go, Apache 2.0. El núcleo hace pub/sub con latencia por debajo del ms; JetStream, streams replicados (R=3, Raft); KV con compare-and-set. Tiene *accounts* para aislar zonas, *gateways* entre sitios y *leaf nodes* que operan desconectados del centro (conocimiento general) | Menos maduro que Kafka para relectura masiva y menor experiencia del equipo. Es un clúster con estado más |
| Sin broker (outbox con sondeo o `LISTEN/NOTIFY`, más Redis pub/sub) | Menos piezas nuevas | Cada consumidor necesita credenciales sobre la base del productor, lo que rompe el aislamiento entre zonas. `NOTIFY` no es durable. Redis entre sitios replica de forma asíncrona y su licencia cambió en 2024-2025 (Valkey es BSD; conocimiento general, a verificar). Son dos mecanismos distintos |
| Redis Streams | Podría reutilizar el Redis de señalización | La persistencia y la réplica asíncronas pueden perder eventos confirmados al conmutar. No sirve para auditoría |

## Elección

**Recomendada por el debate: C', con NATS (núcleo + JetStream + KV) y outbox
transaccional como mensajería.** RabbitMQ con colas quorum queda como
alternativa aceptable del broker.

```
 Plano de medios (escala por ancho de banda, con estado, despliegue por drenaje)
   señalización ×N ── orquestador de salas ── SFU mediasoup ×N ── coturn ×N
   (Node.js/TypeScript)                       (estado sala→SFU en NATS KV)

 Núcleo clínico: un artefacto (Java 21 + Spring Boot/Spring Modulith),
 un repositorio, un pipeline; roles aislados por red, credenciales y perfil
   api-clinica  : consulta · HC · emisión de recetas · metadatos de estudios ·
                  consentimiento · registro de auditoría (en la transacción)
   relay-outbox : publica en JetStream los eventos del outbox
   validacion   : API de farmacias en la DMZ (imagen reducida)
   firma        : única con PKCS#11, zona del HSM (condicionado a la decisión 5)
   └── un clúster PostgreSQL con esquemas y roles por módulo

 Productos aparte: Keycloak (identidad) · Orthanc/dcm4chee (estudios)
 Almacén de auditoría append-only: lo define la decisión de identidad y auditoría
```

### Cómo se resolvió el debate

- **¿Unidades separadas o un artefacto con roles?** Durante el debate, R
  propuso roles y S, servicios propios, y cada uno terminó concediendo la
  postura del otro. Los dos coincidieron en que el aislamiento real lo dan
  **la red y las credenciales**, no el binario. Se eligió un artefacto con
  roles desplegados como unidades aisladas: zona de red, rol de PostgreSQL,
  cuenta NATS y perfil propios. Para `validacion` y `firma`, el mismo
  pipeline genera imágenes reducidas que incluyen solo sus módulos. Se
  descartaron servicios independientes porque ninguna frontera necesita otra
  cadencia de versión, porque la dispensa y la auditoría deben seguir siendo
  transacciones locales y porque cada servicio suma un pipeline y contratos
  versionados.
- **Servicio de auditoría propio** (propuesto por S): se retiró. Separarlo
  reintroducía la saga. El registro se escribe en la misma transacción que la
  acción clínica y llega al almacén por el outbox. La aplicación no tiene
  `UPDATE` ni `DELETE` sobre la tabla de auditoría.
- **Firma junto al HSM** (S): quedó como rol, condicionado a la decisión 5.
  R agregó dos instancias, timeout corto y cortacircuitos para que un HSM
  lento no bloquee la API del médico.
- **Broker:** R aportó tener una sola tecnología para las tres necesidades y
  los *leaf nodes* para el borde. S aportó el claim-check obligatorio, las
  *accounts* por zona y la limitación de los *leaf nodes* de borde a la cuenta
  de medios. Ambos acordaron reemplazar Redis por NATS KV.

## Justificación

- **"Sin interrumpir la transmisión" (ejes 1 y 3):**
  - El cliente mantiene dos conexiones independientes: WebRTC al SFU y HTTPS
    a `api-clinica`.
  - Una caída o un despliegue del núcleo no toca ningún paquete de medios.
  - Si una observación no se puede enviar, queda en el cliente y se reenvía
    de forma idempotente (decisión `adaptacion-a-conectividad-limitada`).
  - Así se responde a PR-005: la separación no se justifica por latencia
    sino por aislamiento de fallas y de despliegue.
- **Consistencia (descarte de B):**
  - La emisión de la receta y su registro de auditoría van en una sola
    transacción.
  - La dispensa es un `UPDATE` condicional emitida→dispensada sobre el mismo
    clúster (detalle en la decisión `registro-y-validacion-de-recetas`), sin
    sagas.
- **Frontera de confianza (eje 4):**
  - Rol `validacion`:
    - Recibe PDF no confiable de farmacéuticos autenticados con WebAuthn
      (mTLS solo para integraciones de sistemas, según
      [identidad](identidad-y-control-de-acceso.md)) y corre en la DMZ, sin
      ruta al HSM ni a la administración.
    - Su rol de PostgreSQL no tiene privilegios sobre tablas: solo `EXECUTE`
      sobre funciones `SECURITY DEFINER` del esquema `recetas`, que escriben
      auditoría y outbox en la misma transacción. Sin acceso a la HC (ver
      [registro y validación de recetas](registro-y-validacion-de-recetas.md)).
    - Los módulos de HC, emisión y estudios están desactivados, sin
      secretos.
    - Tiene una cuenta NATS limitada a su sujeto.
    - Parsea el PDF con límites de tamaño, páginas y tiempo, sin contenido
      externo ni JavaScript.
    - Un RCE allí ve código, pero no datos de la HC.
    - Lleva un límite de tasa por farmacia en el borde, para proteger el pool
      de conexiones.
  - Rol `firma`:
    - Es el único con credenciales PKCS#11.
    - Acepta solo mTLS desde `api-clinica`, con el pedido ligado a una
      consulta activa y un límite por médico.
  - Normativa (conocimiento general, a verificar): Ley 25.326, art. 9, y la
    Res. AAIP 47/2018 piden segregación y mínimo privilegio. La Ley 26.529
    pide confidencialidad e inviolabilidad de la HC.
- **Operación solo IaaS:**
  - Las unidades propias son el plano de medios (2) más un artefacto con 4
    roles.
  - Un solo pipeline, una sola versión del núcleo y un solo clúster de base
    de datos y de mensajería.
- **Lenguajes:**
  - Java 21 + Spring Modulith en el núcleo, porque las librerías candidatas
    para validar PAdES (EU DSS, PDFBox + BouncyCastle) son Java. Spring
    Modulith verifica las fronteras entre módulos y los hilos virtuales
    sirven para la E/S hacia externos. Se descartó Go por su ecosistema de
    firma más débil.
  - Node.js/TypeScript en el plano de medios, porque el control de mediasoup
    es una librería de Node
    ([topología](topologia-de-transmision-de-video.md)).
- **Broker fuera del camino crítico:** el video y la validación "al instante"
  no dependen de él. Si cae el broker, el outbox acumula, las integraciones se
  atrasan y los clientes de señalización reconectan contra NATS KV. La
  replicación R=3 responde al SPOF que señala EXT-001.

## Consecuencias

- **Cambio de Redis a NATS en decisiones existentes:**
  [balanceo de la señalización](balanceo-de-senalizacion.md) (bus pub/sub) y
  [asignación de servidores de medios](asignacion-de-servidores-de-medios.md)
  (estado con TTL en Redis) deben pasar a NATS: el núcleo como bus y KV (con
  TTL) como estado. No se editan acá; se re-debaten en sus olas.
- **Claim-check obligatorio:** por los streams durables y el KV viajan solo
  IDs opacos, nunca datos de salud. Los consumidores que necesitan contenido,
  como el relay hacia ReNaPDiS, viven en la zona del núcleo y lo leen de él.
- **NATS:**
  - *Accounts* por zona (medios, clínico, farmacias) con exportaciones
    explícitas.
  - Los *leaf nodes* de borde enlazan solo la cuenta de medios, así que los
    eventos clínicos no pasan por sitios con menor seguridad física.
  - mTLS en clientes, rutas, *gateways* y *leaf nodes*.
  - NKey/JWT por servicio, con rotación según la decisión
    `proteccion-del-trafico`.
- **Rol `firma`:** depende de `custodia-de-claves-y-firma-de-recetas`. Si allí
  gana el token del médico o la firma remota con un certificador licenciado,
  el rol solo custodia claves de la plataforma o desaparece.
- **Almacén de auditoría:** su forma la define la decisión
  `identidad-y-control-de-acceso`.
- **Configuración crítica:** los perfiles por rol, los roles de base de datos
  y las políticas de red se versionan junto con el código y se prueban en CI.
- **Escalado:** el núcleo escala por rol y en bloque dentro de cada rol. Si un
  módulo empieza a doler (carga o cadencia distintas), se extrae siguiendo el
  mismo criterio de ejes.
- **Riesgo aceptado:** un error grave de un módulo puede degradar todo el rol
  `api-clinica`. Se mitiga con bulkheads (pools separados por módulo) y
  cortacircuitos hacia externos. El video no se ve afectado.

## Verificación

Todos los umbrales son supuestos, salvo que se indique otro origen.

- **Aislamiento del video:**
  - Escenario: con 200 consultas en vivo, matar `api-clinica`, la base y
    NATS, uno por vez.
  - Medición: pérdida, jitter y congelamientos en el cliente frente a la
    línea de base.
  - Umbral: 0 llamadas cortadas y sin diferencia significativa. El umbral se
    deriva de "sin interrumpir" (PR-001, p. 2).
- **Despliegue:**
  - Núcleo en azul-verde en plena carga: 0 llamadas cortadas.
  - Plano de medios por drenaje: ninguna sala migrada sin ICE restart
    controlado.
- **Aislamiento por credenciales y red:**
  - Desde `validacion`, intentar:
    - `SELECT` sobre la HC y la auditoría;
    - una conexión al HSM o a `api-clinica`;
    - suscribirse a sujetos clínicos en NATS.
  - Desde un *leaf node* de borde, suscribirse a sujetos clínicos.
  - Umbral: 0 éxitos. Se prueba en CI con la base de integración y en
    preproducción con las políticas de red reales.
- **Auditoría inmutable:** `UPDATE` o `DELETE` sobre auditoría con el rol de
  la aplicación. Umbral: 0 éxitos.
- **Outbox y broker:**
  - Atraso p99 de publicación < 5 s.
  - Con NATS caído 30 min: 0 eventos perdidos y 0 dispensas duplicadas,
    gracias a los consumidores idempotentes.
- **Claim-check:** escaneo periódico de streams y KV buscando DNI, CUIR o
  texto clínico. Umbral: 0 coincidencias.
- **Validación de farmacias:** p95 < 1 s con el pico de validación
  concurrente con la API del médico, sin degradar la p95 de esta. Es un
  supuesto para "al instante".
- **Fronteras de módulos:** una prueba de arquitectura en CI (Spring Modulith
  o ArchUnit) falla si un módulo accede a los internos de otro.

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
