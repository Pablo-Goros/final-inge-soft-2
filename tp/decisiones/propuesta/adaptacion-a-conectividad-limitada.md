# Adaptación a conectividad limitada

## Contexto

La consigna exige "cero fluctuación en las transmisiones de video",
"operación continua ininterrumpida ante cualquier eventualidad o fallas en
zonas remotas" y registrar en la historia clínica "sin interrumpir la
transmisión" (PR-001, p. 2). En el paciente rural (4G débil, 2G, satelital,
saldo de datos agotado), la fluctuación se decide en un último tramo que la
plataforma no controla. Ahí "cero fluctuación" literal no se puede cumplir.
Esta decisión define una **degradación controlada, declarada y medible**,
en la que el audio es lo último que se pierde.

### Base de la que depende

- [Topología](topologia-de-transmision-de-video.md): SFU mediasoup en el
  borde, SFrame obligatorio sobre DTLS-SRTP, sin modo sin cifrar, y coturn
  por TLS/443.
- [Plataforma](plataforma-de-infraestructura.md): SFU a RTT p95 ≤ 40 ms y
  la métrica boca-oído p95 ≤ 150 ms.
- [Descomposición](descomposicion-del-sistema.md): WebRTC y HTTPS son
  conexiones independientes; la observación no enviada se reenvía de forma
  idempotente.
- [Identidad](identidad-y-control-de-acceso.md): token de consulta con DPoP;
  un token acotado de 24 h después del cierre; el teléfono no es un factor.

**Carga acordada:** 200 consultas activas simultáneas, cada una de un
paciente y un médico. El ensayo supone buena red del médico y red degradada
del paciente remoto. Los
umbrales sin origen citado son supuestos que se calibran con `tc netem`.

## Alternativas

El fundamento técnico es conocimiento general sobre WebRTC, a verificar con
los clientes y las versiones objetivo.

### Adaptación del video

| | Ventajas | Desventajas |
|---|---|---|
| **A. Simulcast (VP8; H.264 condicional) con capas temporales** | Cada capa es un flujo con su SSRC, así que el SFU la elige sin leer la carga cifrada. H.264 tiene codificador por hardware en casi todo teléfono, pero con SFrame necesita cifrado consciente de NAL (ver [protección del tráfico](proteccion-del-trafico.md)); hasta verificarlo, la gama baja usa VP8 con capas reducidas. mediasoup lo soporta de forma madura. | Más subida que SVC. Subir de capa espacial pide un cuadro clave. |
| **B. SVC (VP9 k-SVC / AV1)** | Un solo flujo; bajar de capa no pide cuadro clave. | Se codifica por software en la gama baja (CPU, calor y fluctuación en el propio dispositivo). Con SFrame exige la extensión *Dependency Descriptor* legible, y su soporte en mediasoup está a verificar. |

### Recuperación de pérdidas

- **Audio:** Opus con FEC propia (va dentro del cuadro, así que queda
  cifrada) y RED (RFC 2198, encapsula cuadros ya cifrados).
- **Video:** NACK/RTX y PLI en el tramo corto hasta el SFU de borde.
- **FlexFEC siempre activa:** suma un 20–50 % de ancho de banda justo en el
  enlace que no lo tiene. Solo paga cuando NACK no llega a tiempo.

### Respaldo cuando WebRTC no alcanza

| | Ventajas | Desventajas |
|---|---|---|
| **C0. Sin *gateway*** | Ninguna excepción al E2EE; ni componente ni contrato | El paciente con voz celular y sin datos útiles queda sin atención en tiempo real |
| **C1. *Gateway* dentro del grupo E2EE** | Una sola sala | FreeSWITCH y Asterisk no implementan SFrame ni MLS (a verificar). Exige un puente propio y pone material de claves en un servidor. **Descartada.** |
| **C2. *Gateway* en una pierna separada** | La sala E2EE queda intacta. Usa FreeSWITCH estándar. Cubre EDGE, donde el RTT de 300–1000 ms rompe incluso el audio por WebRTC y la voz por circuito tiene latencia fija y baja | Audio en claro en el *gateway* y en la red telefónica (sin cifrar; A5/1 y SS7 son interceptables). Costo por minuto y un contrato con una telco |
| **D. Continuidad asíncrona** | Reusa la API clínica, el token y la auditoría | No es tiempo real; el contenido pasa a la HC |

### Observaciones y recetas con mala red

- **F1. Sin cola, con la falla visible:** pierde texto e interrumpe al médico.
- **F2. Borrador en el servidor:** sin red no guarda nada.
- **F3. Bandeja de salida cifrada e idempotente:** sobrevive a cortes y
  recargas, a cambio de dejar datos de salud cifrados en el dispositivo.

## Elección

**Confirmado para el borrador.** El perfil nominal es 720p30 en ambos
sentidos. Se permite 1080p con margen en ambos enlaces y en los
servidores. La adaptación actúa por sentido y prioriza el audio.
Se elige C0 para mantener el cifrado de extremo a extremo y se aplica
una pausa si se pierde la conexión IP. C2 habría mantenido audio con
algunos cortes de datos, a costa de entregar contenido legible al
gateway y al tramo telefónico.

El debate propone simulcast (A) o SVC (B) por cliente, recuperación de
pérdidas y una bandeja de salida cifrada (F3). Quedan por decidir los
perfiles técnicos y las medidas de la red. El borrador usa 2 minutos
para conservar el pedido en espera y 5 minutos para retomar la consulta.
Los plazos quedan pendientes de validación asistencial.

### Escalera de degradación

| Nivel | Entrada (BWE del tramo) | Qué se envía | Audio | Boca-oído p95 |
|---|---|---|---|---|
| 0 | Presupuesto de red nominal por validar | 720p30 por sentido, 1080p con margen | `ptime` 20, sin DTX | ≤ 150 ms |
| 1 | 0,4–1,5 Mbps | 360p | igual | ≤ 150 ms |
| 2 | 150–400 kbps o pérdida > 5 % | 180p15 + RED de audio | igual | ≤ 150 ms |
| 3 | < 150 kbps o pérdida > 10 % durante 5 s | **solo audio**, video pausado | `ptime` 40, DTX, RED | ≤ 300 ms (G.114 tolera hasta 400 ms; conocimiento general) |
| 4 | sin medios > 2 s | ICE restart UDP → ICE-TCP → TURN/TLS 443, con la sala y las claves retenidas | — | — |
| 5 | sin reconexión dentro del presupuesto de recuperación | la consulta entra en pausa y conserva su identidad durante el plazo de reconexión | — | — |

- Se baja en cuanto se cumple la condición; se sube solo tras 10 s
  estables, para evitar el serrucho.
- La política vive en el código propio de mediasoup (BWE por consumidor,
  `setPreferredLayers`, `pause`) y en el cliente emisor, que desactiva las
  capas que nadie consume (*dynacast*). No se agrega ningún componente.
- La prueba previa elige el nivel inicial. La cantidad de capas y sus
  bitrates se medirán por perfil de cliente. En el nivel 3 se propone
  subir `jitterBufferTarget`.
- **Invariante:** ninguna transición de los niveles 0 a 4 renegocia el
  códec ni el cliente de forma que se pierda el cifrado por cuadro, y el ICE
  restart reutiliza las claves.

### Veredictos del debate

- **Simulcast frente a SVC:** coincidieron, por el codificador por hardware
  y porque elige la capa sin leer la carga.
- **Canal lateral por tamaño de paquete (S).** Con tasa variable, el tamaño
  cifrado permite inferir frases (Wright et al., 2008, conocimiento
  general). Ganó S con cVBR siempre, que cuesta ≈ 0 kbps. DTX se partió por
  nivel: en los niveles 0–2 ahorraría unos 22–26 kbps por sentido, < 15 %
  del total, y no paga la fuga del patrón de habla. En el nivel 3 ahorra
  unos 15 kbps, que deciden si se entra en 40 kbps.
- **`ptime` en solo audio:** el sobrecosto es de unos 70 B por paquete
  (IP, UDP, RTP, extensiones, SRTP y SFrame): 28 / 14 / 9 kbps a 20 / 40 /
  60 ms. Se eligió 40 ms, que recupera la mitad. 60 ms solo suma 5 kbps
  más, a cambio de +20 ms y ráfagas de pérdida mayores; queda como opción si
  la prueba previa mide ≤ 32 kbps.
- **FlexFEC:** ganó R: solo con RTT > 150 ms, porque a ≤ 40 ms NACK llega
  dentro del *buffer* de jitter. **Escalera (R):** S la aceptó y le agregó
  el invariante y el nivel 5 no automático.
- **Rotación de claves:** solo cuando entra o sale un participante. La
  reconexión del mismo participante (mismo `consulta_id` y misma clave
  DPoP, dentro de la pausa) no cuenta, para que cada corte rural no fuerce
  un cuadro clave. El
  mecanismo lo fija [protección del tráfico](proteccion-del-trafico.md).
- **Hora de las observaciones diferidas:** ganó S, porque la autorización
  usa solo el alcance del token y la hora del servidor (la del cliente se
  puede falsificar). Ganó R en la ventana de 24 h de la identidad y en el
  orden por número de secuencia por consulta.
- **Bandeja de salida (R):** cerrar sesión no borra lo pendiente; solo se
  descarta de forma explícita y auditada. La idempotencia también cubre la
  emisión de recetas. S agregó ligar la clave al contenido (ver F3).

### F3: bandeja de salida

- **Almacenamiento:** IndexedDB cifrada con una `CryptoKey` no extraíble,
  que persiste mientras haya pendientes. La clave DPoP también es no
  extraíble.
- **Envío:**
  - Una `Idempotency-Key` (UUIDv7) por observación y por pedido de emisión
    de receta.
  - Reintentos con *backoff* exponencial con *jitter* y un cortacircuitos
    por destino (wiki: [cortacircuitos](../../../wiki/temas/cortacircuitos.md),
    EXT-001, «Patrones a Nivel de Comunicación»).
  - Una prueba DPoP nueva al **enviar**, no al encolar.
- **En el servidor:**
  - Restricción `UNIQUE (consulta_id, idempotency_key)` en la misma
    transacción *append-only*.
  - Para las recetas, la clave queda ligada al hash del contenido: la misma
    clave con otro contenido devuelve **409**.
- **Horas:** se guardan la de autoría (declarada por el cliente) y la de
  recepción. Si difieren en más de 5 min, se marca "registrada en forma
  diferida". La receta no se acepta fuera de la consulta activa.

## Justificación

- **Cero fluctuación:** adaptación por receptor en el SFU de borde,
  recuperación en el tramo corto y el audio protegido primero. La
  degradación se declara con presupuestos de 150 y 300 ms.
- **Zonas remotas:** cada falla tiene un escalón siguiente, hasta la pausa.
- **Protección del tráfico:** el cifrado de extremo a extremo se mantiene
  en todas las transiciones que transportan audio o video.
- **HC sin interrumpir:** va por HTTPS, sin pérdidas ni duplicados.

## Consecuencias

- **Plataforma:** el desborde de medios se limita a Argentina. La política
  de admisión y espera se define en la
  [propuesta de infraestructura](plataforma-de-infraestructura.md#capacidad-de-medios-y-admisión-en-picos).
- **Código propio:** la política de la escalera en mediasoup y en el
  cliente, el *dynacast*, la bandeja de salida y la UI de estados
  (pendiente / confirmada / diferida).
- **Clientes:** en zonas remotas se recomienda la app nativa
  (`FrameEncryptor`).
- **Riesgos por evaluar:** DTX en el nivel 3 revela el patrón de habla.
  La bandeja de salida conserva datos de salud cifrados en el dispositivo.
- **Pendiente de verificar:** *Dependency Descriptor* en mediasoup; cambio
  de `ptime` sin renegociar (si no se puede, se fija con la prueba previa:
  40 ms si se estiman < 400 kbps).

### Modos de falla

| Falla | Respuesta esperada |
|---|---|
| Pérdida o jitter en el tramo del paciente | Niveles 1–3, RED de audio y *buffer* relajado |
| Cambio de red (wifi → 4G) | ICE restart sin rotar claves |
| UDP bloqueado | ICE-TCP o TURN/TLS 443 |
| Se pierde la conexión IP | La consulta entra en pausa si no se restablecen los medios. Se retoma dentro del plazo de reconexión o se registra el cierre al vencerlo |
| Núcleo clínico caído o lento | La bandeja retiene y reintenta; los medios no se enteran |
| Reintento de receta tras un *timeout* | Devuelve la misma receta; con otro contenido, 409 |

## Verificación

| Qué | Umbral | Origen |
|---|---|---|
| Boca-oído, por nivel | p95 ≤ 150 ms (niveles 0–2); ≤ 300 ms (nivel 3) | ITU-T G.114 (conocimiento general); plataforma |
| Continuidad del audio con `tc netem` (40 kbps, 10 % de pérdida, 300 ms de RTT, SFrame activo) | sin cortes > 1 s; `concealedSamples` < 3 % | supuesto |
| Congelamientos de video > 500 ms en red nominal | 0 | topología |
| Paso a solo audio después de que la BWE cae por debajo de 150 kbps | ≤ 2 s, sin cortar el audio | supuesto |
| Forzar cada transición 0–4 con E2EE | 0 flujos sin SFrame; 0 renegociaciones sin cifrado | invariante del debate |
| Bitrate de audio en el nivel 3 (SFrame, RED, DTX, `ptime` 40) | ≤ 40 kbps por sentido | cálculo del debate |
| Canal lateral: tamaño de paquete con cVBR | sin correlación significativa con el habla (criterio a definir) | supuesto |
| Reconexión del mismo participante | 0 rotaciones de clave | regla del debate |
| Médico sin red 30 min con 20 observaciones, recarga y cierre de sesión | 0 perdidas, 0 duplicadas, 0 en claro en disco | supuesto |
| 1000 reintentos de receta con *timeout* inyectado; misma clave con otro contenido | 0 duplicadas; 409 | regla del debate |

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
