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

- [Topología](topologia-de-transmision-de-video.md): SFU mediasoup en los
  núcleos nacionales, SFrame obligatorio sobre DTLS-SRTP, sin modo sin
  cifrar, y coturn por TLS/443.
- [Plataforma](plataforma-de-infraestructura.md): SFU a RTT p95 ≤ 40 ms y
  la métrica boca-oído p95 ≤ 150 ms.
- [Descomposición](descomposicion-del-sistema.md): WebRTC y HTTPS son
  conexiones independientes; la observación no enviada se reenvía de forma
  idempotente.
- [Identidad](identidad-y-control-de-acceso.md#permisos-posteriores-al-cierre):
  token de consulta con DPoP y permisos específicos para observaciones
  diferidas y recetas pendientes dentro de las 24 h desde el cierre.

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
| **U. Un flujo por emisor, adaptado en el dispositivo** | En consultas 1 a 1 cada flujo tiene un solo receptor, así que no hace falta que el SFU elija entre capas. No suma subida en el enlace del paciente, que suele ser el débil. Coincide con el requisito de adaptar cada sentido por separado ([requisitos de producto, §4](../../requisitos-de-producto.md#4-calidad-y-continuidad-del-video)). El SFU no tiene que conmutar capas sobre contenido cifrado. | Si se degrada la **bajada** del receptor, el SFU no puede reducir el flujo por sí mismo: la señalización informa al emisor un tope de bitrate según la estimación del SFU hacia ese receptor. La reacción tarda 1–2 s (supuesto, a medir), más que cambiar de capa. |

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

**Videollamadas propone un flujo por emisor (U)**, con la escalera de
abajo, recuperación de pérdidas y una bandeja de salida cifrada (F3):

- **Por qué U y no simulcast (A).** El debate prefería simulcast cuando se
  suponían terceros en la sala. Con dos participantes, cada flujo tiene un
  solo receptor, y mandar varias calidades a la vez gasta subida justo en
  el enlace del paciente remoto. Simulcast queda como evolución si las
  pruebas muestran que el tope de bitrate reacciona demasiado lento.
- **Por qué no SVC (B).** En la gama baja se codifica por software, con
  CPU, calor y fluctuación en el propio dispositivo.
- **Por qué C0 y no C2.** Se mantiene sin excepción el cifrado de extremo
  a extremo acordado; ante pérdida de IP la consulta se pausa.
- **Por qué F3.** Es la única que no pierde ni duplica observaciones o
  recetas ante cortes y recargas.

Quedan por medir los bitrates de cada nivel por perfil de cliente. Se
eligen 2 minutos para conservar el pedido en espera y 5 minutos desde la
interrupción para retomar una consulta confirmada. Los plazos requieren
validación asistencial.
[Requisitos de reconexión](../../requisitos-de-producto.md#alcance-acordado).

### Escalera de degradación

| Nivel | Entrada (BWE del tramo) | Qué se envía | Audio | Boca-oído p95 |
|---|---|---|---|---|
| 0 | ≥ 2,5 Mbps (supuesto con margen, según la [vista física](../../latex/secciones/vista-fisica.tex)) | 720p30 por sentido, 1080p con margen | `ptime` 20, sin DTX | ≤ 150 ms |
| 1 | 0,4 a menos de 2,5 Mbps | 360p | igual | ≤ 150 ms |
| 2 | 150–400 kbps o pérdida > 5 % | 180p15 + RED de audio | igual | ≤ 150 ms |
| 3 | < 150 kbps o pérdida > 10 % durante 5 s | **solo audio**, video pausado | `ptime` 40, DTX, RED | ≤ 300 ms (G.114 tolera hasta 400 ms; conocimiento general) |
| 4 | sin medios > 2 s | ICE restart UDP → ICE-TCP → TURN/TLS 443, con la sala y las claves retenidas | — | — |
| 5 | sin medios durante 30 s | la consulta entra en pausa y conserva su identidad y asignación hasta que se cumplan 5 min desde la interrupción | — | — |

- Se baja en cuanto se cumple la condición; se sube solo tras 10 s
  estables, para evitar el serrucho.
- Cada emisor aplica el nivel en su codificador: resolución, cuadros por
  segundo y tope de bitrate (`RTCRtpSender.setParameters`). Su subida la
  mide su propio control de congestión.
- Para la bajada del receptor, el código propio lee la estimación de
  ancho de banda de mediasoup hacia ese receptor y la señalización le
  envía al emisor un tope cada 1–2 s. Es el mismo mecanismo que usa el
  presupuesto de [estudios](acceso-y-visualizacion-de-estudios.md). En el
  nivel 3 el SFU también puede pausar el reenvío de video. No se agrega
  ningún componente.
- La prueba previa elige el nivel inicial. Los bitrates de cada nivel se
  medirán por perfil de cliente. En el nivel 3 se propone subir
  `jitterBufferTarget`.
- **Invariante:** ninguna transición de los niveles 0 a 4 renegocia el
  códec ni el cliente de forma que se pierda el cifrado por cuadro, y el ICE
  restart reutiliza las claves.

### Veredictos del debate

- **Simulcast frente a SVC:** el debate prefirió simulcast, por el
  codificador por hardware y porque el SFU elige la capa sin leer la carga.
  Con el alcance 1 a 1 acordado después, Videollamadas propone un flujo por
  emisor (ver Elección).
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
  el invariante.
- **Rotación de claves:** la reconexión del mismo participante (mismo
  `consulta_id` y misma clave DPoP, dentro de la pausa y con su estado de
  cifrado vigente) no rota claves, para que cada corte rural no fuerce un
  cuadro clave. Si se pierde el estado o cambia el dispositivo o la
  autorización, se renuevan las claves antes de retomar los medios,
  según [protección del tráfico](proteccion-del-trafico.md#elección).
- **Hora de las observaciones diferidas.** La autorización usa el alcance
  del permiso y la hora del servidor. El sistema puede conservar la hora
  de autoría declarada por el cliente como dato de contexto. La recepción
  de observaciones diferidas queda limitada a las 24 h desde el cierre que
  registra el servidor. Se mantiene el orden por secuencia de consulta.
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
  - Para observaciones y recetas, la clave queda ligada al contenido. Un
    reintento idéntico recupera el resultado y la misma clave con contenido
    distinto devuelve **409**.
- **Horas:** se guardan la de autoría (declarada por el cliente) y la de
  recepción del servidor. Una observación enviada después del cierre se
  marca como diferida y requiere el permiso específico. Durante la
  consulta, el borrador también marca como diferida una diferencia de más
  de 5 min. Después del cierre puede retomarse la firma de una receta ya
  registrada como pendiente, con un permiso para ese documento.
- **Observación vencida.** Al comprobar el vencimiento de las 24 h desde
  el cierre registrado por el servidor, la bandeja detiene el envío de
  la observación. Si nunca se envió, el dispositivo avisa al médico:
  «Venció el plazo. La observación no se incorporó a la historia clínica».
  El borrador permanece cifrado hasta su descarte explícito. Si se perdió
  la respuesta de un envío previo, la bandeja muestra «Envío en verificación»
  y consulta el resultado del identificador original. El aviso de no
  incorporación se muestra cuando el servidor confirma ese resultado.
  Si corresponde dar seguimiento, se registra una entrada nueva durante
  una atención posterior confirmada.
  [Seguimiento de observaciones vencidas](historia-clinica-alcance-y-persistencia.md#seguimiento-de-observaciones-vencidas).

## Justificación

- **Cero fluctuación:** adaptación por sentido en cada emisor, con la
  estimación del SFU, recuperación en el tramo corto y el audio protegido
  primero. La
  degradación se declara con presupuestos de 150 y 300 ms.
- **Zonas remotas:** cada falla tiene un escalón siguiente, hasta la pausa.
- **Protección del tráfico:** el cifrado de extremo a extremo se mantiene
  en todas las transiciones que transportan audio o video.
- **HC sin interrumpir:** va por HTTPS, sin pérdidas ni duplicados.

## Consecuencias

- **Plataforma:** el desborde de medios se limita a Argentina. La política
  de admisión y espera se define en la
  [propuesta de infraestructura](plataforma-de-infraestructura.md#capacidad-de-medios-y-admisión-en-picos).
- **Código propio:** la política de la escalera en el cliente, el envío
  del tope de bitrate desde la estimación del SFU, la bandeja de salida y
  la UI de estados (pendiente / confirmada / diferida).
- **Clientes:** en zonas remotas se recomienda la app nativa
  (`FrameEncryptor`).
- **Riesgos por evaluar:** DTX en el nivel 3 revela el patrón de habla.
  La bandeja de salida conserva datos de salud cifrados en el dispositivo.
- **Pendiente de verificar:** que mediasoup reenvíe un flujo VP8 con SFrame
  y reconozca sus cuadros clave (si no, prefijo VP8 visible y autenticado,
  según la [topología](topologia-de-transmision-de-video.md)); cambio de
  `ptime` sin renegociar (si no se puede, se fija con la prueba previa:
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
| Degradar solo la bajada del paciente (`tc netem`) | El emisor del médico baja de nivel en ≤ 2 s; el video que envía el paciente no cambia; 0 cortes de audio | supuesto; requisitos de producto, §4 |
| Sin medios durante 30 s | La consulta pasa a pausa y se retoma con la misma identidad dentro del plazo | requisitos de producto |
| Forzar cada transición 0–4 con E2EE | 0 flujos sin SFrame; 0 renegociaciones sin cifrado | invariante del debate |
| Bitrate de audio en el nivel 3 (SFrame, RED, DTX, `ptime` 40) | ≤ 40 kbps por sentido | cálculo del debate |
| Canal lateral: tamaño de paquete con cVBR | sin correlación significativa con el habla (criterio a definir) | supuesto |
| Reconexión del mismo participante | 0 rotaciones de clave | regla del debate |
| Médico sin red 30 min con 20 observaciones, recarga y cierre de sesión | 0 perdidas, 0 duplicadas, 0 en claro en disco | supuesto |
| Vence el plazo con una observación que nunca salió de la bandeja | Se detiene el envío, el médico ve el aviso en la bandeja y el borrador permanece cifrado hasta su descarte explícito | Elección |
| 1000 reintentos de receta con *timeout* inyectado; misma clave con otro contenido | 0 duplicadas; 409 | regla del debate |

## Votación del equipo

Cada integrante indica qué alternativa prefiere (por su letra o nombre en la
sección Alternativas, o "la recomendada por el debate") y la justifica en
pocas líneas.

### Lucas

**Voto:**

**Justificación:**

### Mateo

**Voto:** Un flujo por emisor (U) con la escalera de 6 niveles, C0 sin
respaldo telefónico y bandeja de salida cifrada (F3).

**Justificación:**

- En consultas 1 a 1 cada video tiene un solo receptor. Las capas de
  simulcast no aportan selección y gastan subida en el enlace del paciente
  remoto. Adaptar en el emisor cumple el requisito de ajustar cada sentido
  por separado.
- La escalera declara qué se pierde primero y deja el audio para el final,
  que es la forma medible de acercarse a la "cero fluctuación" cuando el
  último tramo no es nuestro.
- Sin respaldo telefónico, ninguna transición saca el contenido del cifrado
  de extremo a extremo. Ante la pérdida de IP, la consulta se pausa y se
  retoma dentro del plazo.
- La bandeja de salida evita perder o duplicar lo que el médico escribe
  durante un corte.

### Manu

**Voto:**

**Justificación:**

### Pablo

**Voto:**

**Justificación:**
