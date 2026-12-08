# Topología de transmisión de video

## Contexto

La consigna pide videollamadas en alta definición entre profesionales y
pacientes, con "cero fluctuación en las transmisiones de video", "protección
absoluta del tráfico contra intercepciones" y "operación continua
ininterrumpida ante cualquier eventualidad o fallas en zonas remotas"
(PR-001, p. 2). Durante la consulta el médico también ve estudios, receta y
registra en la historia clínica sin interrumpir la transmisión.

En toda videollamada WebRTC un **servidor de señalización** intercambia la
descripción de la sesión y las direcciones de red. Por ese servidor no pasa
video. Esta decisión define **por dónde viajan el audio y el video** una vez
establecida la sesión, qué servidor de medios open source se usa y qué
propiedad de confidencialidad debe cumplir ese camino.

### Restricciones

- **Solo IaaS:** si se usa nube pública, los servicios gestionados o
  privativos del proveedor implican reprobación automática (PR-001, p. 1).
  Quedan descartados Twilio, Vonage y Agora, LiveKit Cloud, los TURN
  gestionados y cualquier balanceador de medios del proveedor. El servidor de
  medios y el TURN se despliegan sobre VMs propias.
- **Antecedentes:** el informe de Clases Virtuales eligió mediasoup como SFU
  (PR-004, p. 14) y su SFU descifraba SRTP salto a salto (PR-004, p. 13). La
  devolución no objetó el SFU, pero sí que no se detallara la implementación
  de los TURN ("coturn o similares") y que no se documentara de punta a punta
  el balanceo del SFU con estado (PR-005). Lo primero se resuelve acá; lo
  segundo, en [asignación de servidores de medios](asignacion-de-servidores-de-medios.md).

### Supuestos y preguntas abiertas

- **Carga acordada:** 200 consultas activas entre un paciente y un médico,
  con una conexión por participante. Un acompañante presencial puede
  compartir el dispositivo del paciente.
- **Umbrales de "cero fluctuación" (supuestos).** La consigna no da números
  (ver las preguntas abiertas en [la consigna](../../consigna.md)). Se proponen:
  - latencia boca a oído < 150 ms en un sentido (recomendación ITU-T G.114,
    conocimiento general);
  - jitter visto por el receptor < 30 ms;
  - ningún congelamiento de video > 500 ms por consulta en condiciones
    nominales;
  - en red degradada, el video baja de calidad o se suspende antes de que se
    corte el audio.
- **Perfil acordado para el borrador:** 720p30 bidireccional, con 1080p
  cuando haya margen. Los clientes requieren cifrado de extremo a extremo.

## Alternativas

El fundamento técnico de esta sección es conocimiento general sobre WebRTC, no
material de la materia.

### A. P2P puro (solo STUN)

- **Ventajas:** el camino más corto; DTLS-SRTP de punta a punta sin servidor
  que descifre; sin costo de ancho de banda en servidores.
- **Desventajas:** falla detrás de NAT simétricos o redes que bloquean UDP,
  lo que incumple la continuidad; expone la IP del paciente al médico y
  viceversa (candidatos ICE, dato personal); malla limitada a 3 o 4
  participantes. **Descartada.**

### B. P2P con relay TURN propio (coturn)

- **Ventajas:** conserva el cifrado de punta a punta (coturn reenvía bytes
  cifrados); con `iceTransportPolicy: relay` también oculta las IP; atraviesa
  firewalls por TLS/443; sin servidor de medios con estado en el camino.
- **Desventajas:**
  - Las retransmisiones (NACK/RTX) cuestan un RTT completo de punta a punta.
    Con un paciente rural de RTT alto, el paquete llega tarde al buffer de
    jitter y se ve como congelamiento.
  - Sin adaptación por receptor: con un tercero, el emisor sube una copia
    por participante y su enlace de subida degrada a todos.
  - Las métricas dependen de lo que reporten los clientes (`getStats`), así
    que no hay medición del lado servidor para verificar el umbral.
  - Sumar un tercero obliga a cambiar de topología durante la consulta.

### C. SFU siempre + coturn de respaldo, solo DTLS-SRTP salto a salto

- **Ventajas:**
  - Un solo camino de medios que operar, medir y probar.
  - Adaptación por receptor con simulcast/SVC y bajada a solo audio.
  - NACK/RTX y PLI en el tramo corto, si el SFU está cerca del paciente.
  - Medición central de pérdida, jitter y bitrate por participante.
  - Las IP de los participantes quedan ocultas, y un tercero se suma sin
    cambiar de topología.
- **Desventajas:** el SFU termina DTLS-SRTP, así que **el medio queda en
  claro en la memoria de una VM**. Un SFU comprometido o un acceso al
  hipervisor de la IaaS permitiría interceptar la consulta, lo que no cumple
  "protección absoluta". Además agrega un salto, un componente con estado y
  costo de ancho de banda en todas las llamadas.

### D. SFU siempre + coturn, con un SFU que no inspecciona la carga útil y es compatible con cifrado por cuadro

- El cliente cifra cada cuadro codificado antes de empaquetarlo (por
  ejemplo SFrame o Encoded Transforms). El SFU sigue leyendo los encabezados
  RTP, RTCP y la información de capas, pero no el contenido. DTLS-SRTP salto
  a salto se mantiene como segunda capa.
- **Ventajas:** conserva todas las de C y cierra su hueco. Ni el SFU ni la
  IaaS ven el contenido, lo que también permite ubicar SFU en IaaS o en el
  borde regional sin exponer el medio. Un ICE restart contra otro SFU no
  exige volver a negociar claves, porque las claves viven en los clientes.
- **Desventajas:**
  - Excluye las funciones de servidor que necesitan el contenido: MCU,
    transcodificación, composición y grabación en servidor sin claves.
  - Exige clientes compatibles (navegadores recientes con
    `RTCRtpScriptTransform` o insertable streams, apps nativas con
    `FrameEncryptor` de libwebrtc; versiones a verificar).
  - El cambio de capa con SVC (VP9/AV1) exige que la información de capa
    siga legible, por ejemplo con la extensión *Dependency Descriptor*. Hay
    que verificarlo con mediasoup.
  - Rotar claves no fuerza un cuadro clave gracias al KID de SFrame, salvo
    para el participante que entra (corrección de la
    [protección del tráfico](proteccion-del-trafico.md)).

### E. Híbrido P2P → SFU

- **Ventajas:** la latencia y el costo de P2P en el caso común; pasa a SFU
  cuando entra un tercero o cuando cae la calidad.
- **Desventajas:**
  - Son dos caminos de medios y dos modelos de cifrado que operar, auditar
    y verificar.
  - La conmutación renegocia la sesión y corta de cientos de ms a segundos,
    justo cuando la calidad ya es mala, lo que va contra "sin interrumpir la
    transmisión".
  - El E2EE "gratis" del tramo P2P desaparece al pasar a SFU, así que la
    seguridad igual tiene que cubrir el caso SFU.
  - Es mucha complejidad para ahorrar centavos por consulta. **Descartada.**

### F. MCU (mezcla en servidor)

Decodifica y recodifica, lo que suma latencia y CPU por sala y es
incompatible con el cifrado por cuadro. **Descartada.**

### Servidor de medios (SFU) open source, autoalojado

| | mediasoup | LiveKit OSS | Janus | Jitsi Videobridge |
|---|---|---|---|---|
| Forma | Librería (Node.js o Rust) con *workers* en C++ | Servidor en Go (Pion) | Servidor en C con plugins | Java + Jicofo + Prosody (XMPP) |
| Licencia (verificar) | ISC | Apache 2.0 | GPLv3 | Apache 2.0 |
| Señalización y salas | Propias | Incluidas, con SDK | API del plugin | XMPP/Jicofo |
| Multinodo | `PipeTransport` + orquestación propia | Ruteo con Redis propio | Sin clustering nativo | Octo / relays |
| Cifrado por cuadro | No toca la carga útil | SDK con E2EE incorporado | Soportado en VideoRoom | Vía Jitsi Meet |
| Superficie a operar | Mínima, pero con código propio | Servidor + Redis (+ egress) | Plugins amplios | Varios componentes |

- **mediasoup:** tiene la mayor eficiencia por núcleo y la menor superficie
  de ataque, con control total para el failover (decidir el SFU de cada
  sala, ICE restart y SFU de reserva) y para la cascada entre regiones. El
  costo es escribir la señalización y la orquestación.
- **LiveKit OSS:** es el que menos código propio exige, pero su modelo de
  ruteo fijaría de antemano la asignación de medios y el balanceo de la
  señalización. Solo es válido **autoalojado, nunca LiveKit Cloud**.
- **Janus:** no tiene clustering nativo, sus plugins amplían la superficie y
  tiene antecedentes de CVE de memoria en C (conocimiento general).
- **Jitsi Videobridge:** el stack completo agrega demasiados componentes
  para consultas 1 a 1.

## Elección

**D como base del borrador.** Se evaluará mediasoup como SFU nacional y
coturn propio como respaldo. Los núcleos cursan medios en operación normal
y los bordes se incorporan según las rutas. Los clientes cifran el
contenido de extremo a extremo y el SFU reenvía los cuadros cifrados
sobre DTLS-SRTP por salto. Segunda opción de implementación: LiveKit OSS
autoalojado. Si se adopta, las decisiones de asignación y de balanceo deben
adoptar explícitamente su modelo de ruteo.

[mediasoup, documentación de escalado](https://mediasoup.org/documentation/v3/scalability/) · [coturn, protocolos de cliente y relay](https://github.com/coturn/coturn/blob/master/README.md) · [RFC 9605, §3](https://www.rfc-editor.org/rfc/rfc9605.html#section-3).

Así se resolvieron las objeciones del debate:

- **SFU o P2P.** El arquitecto de rendimiento sostuvo que la fluctuación se
  decide en el último tramo del paciente remoto, y que solo un SFU cercano
  adapta por receptor, recupera pérdidas en el tramo corto y mide el SLO del
  lado servidor. El arquitecto de seguridad concedió y reconoció que el
  cifrado por cuadro no impide esa medición.
- **Confidencialidad frente al propio SFU.** El arquitecto de seguridad
  objetó que C deja el medio en claro en una VM de IaaS. Se resolvió con D,
  que divide el tema así:
  - **acá** se fija la **propiedad**: un SFU que no ve el contenido y que
    lee las capas por encabezados;
  - en [protección del tráfico](proteccion-del-trafico.md) se decide el
    **mecanismo**: SFrame u otro, distribución y rotación de claves (por
    ejemplo MLS), protección contra la sustitución de claves por la
    señalización, política para clientes sin soporte y alcance de la
    grabación.
- **Cláusula de reapertura.** Si la decisión de protección del tráfico
  concluye que el cifrado por cuadro no es viable en los clientes objetivo y
  aun así se exige que ninguna infraestructura vea el medio, esta decisión se
  reabre hacia B (P2P forzado por TURN) para las consultas 1 a 1.
- **Clientes sin soporte.** Ninguno de los dos acepta pasar en silencio a
  una llamada sin cifrado por cuadro. La compatibilidad se controla antes de
  la consulta, y cualquier excepción queda como pregunta abierta del equipo.
- **Híbrido.** Se descartó por unanimidad por la conmutación en caliente y
  los dos modelos de cifrado.

## Justificación

- **Cero fluctuación:** un único camino de medios, con simulcast/SVC por
  receptor, NACK/RTX cerca del paciente y prioridad del audio sobre el video.
  El SFU mide el SLO del lado servidor por RTCP y encabezados aun con el
  contenido cifrado.
- **Zonas remotas:** el paciente con mala conectividad recibe una capa más
  baja, o solo audio, sin degradar al médico. El SFU acepta ICE por UDP y por
  TCP, y coturn cubre las redes que solo permiten TLS/443. La adaptación se
  detalla en [adaptación a conectividad limitada](adaptacion-a-conectividad-limitada.md).
- **Protección del tráfico:** DTLS-SRTP en cada salto, más cifrado por cuadro
  que ni el SFU ni el operador de la IaaS pueden leer. Las IP de los
  participantes no se exponen entre ellos.
- **Restricción IaaS:** mediasoup y coturn son open source y corren sobre VMs
  propias. No se usa ningún servicio de medios gestionado.
- **Egreso ilustrativo:** 2 Mbps por sentido durante los 10 minutos de
  duración media dan unos 300 MB de video por consulta, antes de audio,
  retransmisiones y sobrecarga. Para dimensionar o estimar costo falta
  medir el bitrate del perfil nominal, el uso de TURN y la proporción de consultas
  cursadas por desborde.

## Consecuencias

- Hay que operar servidores SFU con estado. El flujo completo de asignación,
  failover y cascada se documenta en
  [asignación de servidores de medios](asignacion-de-servidores-de-medios.md),
  y la ubicación de los sitios en
  [plataforma de infraestructura](plataforma-de-infraestructura.md).
- La señalización, la gestión de salas y la orquestación de mediasoup son
  código propio.
- coturn se despliega en varias instancias por región, con UDP 3478, TCP y
  TLS 443. Se endurece así:
  - credenciales efímeras (TURN REST con HMAC y TTL corto);
  - `denied-peer-ip` para loopback, rangos privados y 169.254.169.254;
  - sin relay a destinos que no sean SFU o clientes de la sala.
- El sistema no tiene modo sin cifrado por cuadro. Una prueba previa a la
  llamada bloquea los navegadores o apps no soportados y pide actualizarlos.
- No hay funciones de servidor que lean el medio: ni MCU, ni
  transcodificación, ni grabación sin claves. El alcance de la grabación se
  decide en [protección del tráfico](proteccion-del-trafico.md) y en la
  historia clínica.
- **Pérdida total de conectividad IP.** La consulta pasa a pausa según
  [adaptación a conectividad limitada](adaptacion-a-conectividad-limitada.md).
  Los medios se reanudan por un canal cifrado.
- Las IP, los horarios y la duración siguen siendo metadatos visibles para la
  plataforma. Su tratamiento corresponde a la protección del tráfico y a la
  plataforma de infraestructura.

### Modos de falla

| Falla | Efecto | Respuesta esperada |
|---|---|---|
| Cae un *worker* de mediasoup | Se cortan las salas de ese núcleo | Se reinicia el *worker* y los clientes hacen ICE restart. Medios recuperados en < 2 s (supuesto) |
| Cae una VM SFU | Se cortan sus salas | La señalización reasigna a otro SFU y los clientes reconectan sin renegociar claves. Medios en < 3 s (supuesto) |
| Cae una región | Se cortan las salas de esa región | Reconexión a un SFU de otra región (despliegue geográfico) |
| Red del paciente con pérdida o jitter | Riesgo de congelamientos | Baja de capa simulcast/SVC, prioridad del audio, NACK/RTX en el tramo corto |
| UDP bloqueado | No hay medios por UDP | ICE-TCP directo al SFU; si no, TURN/TLS 443 (TCP agrega bloqueo de cabecera) |
| Cae un coturn | Afecta solo a los clientes en relay | Varias instancias por región; el cliente usa otra |
| Cliente sin cifrado por cuadro | Se pondría en riesgo la confidencialidad | Bloqueado en la prueba previa; nunca se conecta sin cifrar |

## Verificación

- **Red emulada (`tc netem`)** entre paciente y SFU, con pérdida de 1–5 %,
  jitter de 30–100 ms y ancho de banda de 1 Mbps, y con cifrado por cuadro
  activo. Se mide contra los umbrales supuestos: jitter < 30 ms, ningún
  congelamiento > 500 ms en condiciones nominales y bajada a solo audio sin
  cortar el audio.
- **Cambio de capa y solo audio con cifrado:** el SFU conmuta las capas
  simulcast/SVC y baja a solo audio igual que sin cifrado, en cada navegador
  y app soportados. Se verifica que la extensión *Dependency Descriptor* se
  lea en mediasoup. El sobrecosto de latencia por cuadro debe ser < 5 ms
  (supuesto).
- **Confidencialidad:** el volcado de memoria y la captura en la VM del SFU y
  en coturn no deben contener ningún cuadro decodificable.
- **Pentest de coturn:** se rechaza el relay a 127.0.0.1, 10/8 y
  169.254.169.254, y también las credenciales vencidas.
- **Failover:** se mata un *worker* y una VM SFU con llamadas activas, y los
  medios deben recuperarse en < 2 s y < 3 s respectivamente (supuestos).
- **Redes restrictivas:** un cliente que solo puede usar el puerto 443 debe
  establecer la llamada por ICE-TCP o TURN/TLS.
- **Clientes no soportados:** se bloquean en la prueba previa.
- **Dimensionamiento:** consultas 1 a 1 por núcleo hasta el 70 % de CPU
  (supuesto) en cada VM SFU.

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

**Voto:** D. SFU con mediasoup y coturn de respaldo, con cifrado por cuadro
de extremo a extremo.

**Justificación:**

- **Seguridad:** el cifrado por cuadro protege el contenido de la consulta
  incluso frente a un SFU comprometido, siempre que las claves se gestionen
  de forma segura. Esto responde a la protección contra intercepciones que
  pide la consigna (PR-001, p. 2). No garantiza seguridad absoluta: quedan
  riesgos como un dispositivo comprometido o la exposición de metadatos.
- **Privacidad:** los participantes se conectan al SFU, sin intercambiar sus
  IP entre sí para transmitir los medios. La plataforma sigue viendo las IP
  necesarias para establecer las conexiones.
- **Latencia:** un SFU cercano puede mantener un recorrido adecuado para una
  consulta en tiempo real. Frente a P2P directo agrega un salto, por lo que la
  diferencia depende de la ubicación y la red; debe medirse, no se puede
  asumir que sea mínima.
- **Un tercer participante:** el SFU distribuye los flujos y puede adaptar
  la calidad a cada receptor, sin que cada emisor deba enviar una copia
  independiente a cada participante como en una malla P2P. Esto ayuda a
  evitar la saturación de subida, aunque no garantiza una latencia constante.

Acepto la complejidad adicional del cifrado por cuadro y la gestión de claves,
así como la necesidad de verificar la compatibilidad de los clientes y el
rendimiento en las condiciones de red previstas.
