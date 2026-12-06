# Topología de transmisión de video

**Estado:** propuesta

## Contexto

La consigna pide videollamadas en alta definición entre profesionales y
pacientes, con "cero fluctuación en las transmisiones de video", "protección
absoluta del tráfico contra intercepciones" y operación continua ante fallas,
también en zonas remotas (PR-001, p. 2). Durante la consulta, el médico además
visualiza estudios, receta y registra en la historia clínica sin interrumpir la
transmisión.

En toda videollamada existe un **servidor de señalización** que pone en
contacto a los participantes: intercambia la descripción de la sesión (códecs,
claves de cifrado) y las direcciones de red. Por ese servidor no pasa video,
solo mensajes de control. La decisión es **por dónde viaja el audio y el
video** una vez establecida la sesión:

- **Directo entre participantes:** menor latencia y casi sin costo de
  infraestructura, pero sin control centralizado (sin grabación del lado del
  servidor, sin medición de calidad, sin adaptación por participante) y sin
  escala más allá de 3 o 4 personas.
- **A través de un servidor:** más costo de ancho de banda y algo más de
  latencia, a cambio de control: grabación, adaptación de calidad, métricas y
  escala.

Además, algunas redes (firewalls corporativos, NAT estrictos) bloquean la
conexión directa, así que hace falta un respaldo.

### Restricciones

- **Solo IaaS:** si se usa nube pública, los servicios gestionados o
  privativos del proveedor implican reprobación automática (PR-001, p. 1). Los
  proveedores de video como servicio (Twilio, Vonage, Agora) quedan
  descartados: el servidor de medios y el TURN deben desplegarse sobre
  infraestructura propia o IaaS.
- **Antecedente:** la devolución de Clases Virtuales (PR-005) señala como
  falta no detallar la implementación de los servidores TURN ("coturn o
  similares, o consideraciones para una implementación in-house").

### Supuestos y preguntas abiertas

- Las consultas son mayormente 1 a 1 (médico y paciente), con terceros
  ocasionales (intérprete, especialista o familiar). Es un supuesto a validar.
- Los umbrales de "cero fluctuación" están pendientes de definir (ver las
  preguntas abiertas en [la consigna](../consigna.md)).

## Alternativas

El fundamento técnico de esta sección es conocimiento general sobre WebRTC, no
material de la materia.

### 1. P2P (conexión directa)

```
PC A ═════════ video ═════════ PC B
   ╲                          ╱
    └── señalización (solo texto) ──┘
```

- El video viaja directo entre los dos equipos. Con STUN, cada uno descubre su
  IP pública; es el caso más común en redes hogareñas.
- **Ventajas:** mínima latencia; sin costo de ancho de banda en servidores.
- **Desventajas:** sin grabación del lado del servidor, sin métricas
  centralizadas ni adaptación por receptor; no escala a más de 3 o 4
  participantes; no funciona detrás de NAT estrictos sin un relay.

### 2. P2P con relay (TURN)

```
PC A ══ video ══> [TURN] ══ video ══> PC B
```

- Se usa cuando la red bloquea la conexión directa.
- El video pasa por el servidor, pero cifrado de punta a punta: el TURN solo
  reenvía bytes y no puede ver el contenido.
- Suele hacer falta en aproximadamente el 10–20 % de las llamadas, según la
  red (estimación general, no medida).
- **Ventajas:** atraviesa casi cualquier firewall (puede ir por TLS en el
  puerto 443); preserva el cifrado de punta a punta.
- **Desventajas:** más latencia y ancho de banda; no aporta control sobre la
  calidad.

### 3. Servidor de medios (SFU)

```
PC A ══ video ══> [SFU] ══ video ══> PC B
```

- El video **siempre** pasa por el servidor.
- El SFU lee encabezados, elige qué calidad enviar a cada receptor
  (simulcast/SVC), retransmite paquetes perdidos, mide la calidad y puede
  grabar.
- **Ventajas:** adaptación de calidad por participante; métricas; grabación;
  escala; facilita sumar terceros a la consulta.
- **Desventajas:** más costo de infraestructura; latencia levemente mayor; el
  SFU descifra la capa de transporte (SRTP), así que para que el servidor no
  vea el contenido hace falta cifrado adicional de punta a punta (insertable
  streams / SFrame).

### Referencia de mercado (conocimiento general)

- Twilio ofrece salas P2P y salas con SFU, y recomienda SFU.
- Vonage ofrece modo *relayed* (P2P) y modo *routed* (SFU).
- Agora envía siempre el video por su propia red de servidores.
- En telemedicina y educación online predomina el SFU. El antecedente de
  Clases Virtuales (PR-004) usó SFU con mediasoup.

## Elección

_Pendiente de decisión del equipo._ Recomendación: **SFU propio sobre IaaS
(por ejemplo, mediasoup), con TURN propio (coturn) como respaldo** para redes
que bloqueen UDP.

## Justificación

- **Cero fluctuación:** el SFU permite adaptar la calidad por receptor y
  recuperar paquetes perdidos; el P2P depende solo de los dos extremos.
- **Zonas remotas:** con simulcast/SVC, un paciente con mala conectividad
  recibe una capa más baja sin degradar al médico, y el sistema puede pasar a
  solo audio. TURN cubre las redes restrictivas.
- **Protección del tráfico:** DTLS-SRTP cifra el transporte. Si se exige que
  el servidor tampoco pueda ver el contenido, se agrega cifrado de punta a
  punta sobre el SFU.
- **Restricción IaaS:** mediasoup y coturn son open source y se despliegan en
  máquinas propias.

## Consecuencias

- Hay que operar, escalar y balancear servidores SFU con estado. Ver
  [asignación de servidores de medios](asignacion-de-servidores-de-medios.md).
- Hay que desplegar y dimensionar TURN propio (coturn) en varias regiones.
- Mayor costo de ancho de banda que con P2P puro.
- Si se suma cifrado de punta a punta, la grabación del lado del servidor
  deja de ser posible sin las claves. Es un trade-off a resolver con los
  requisitos regulatorios.

## Verificación

- Pruebas con emulación de red (pérdida, jitter, ancho de banda limitado; por
  ejemplo `tc netem`) que midan jitter, pérdida y congelamientos de video
  frente a los umbrales que se definan.
- Pruebas desde redes que bloqueen UDP para confirmar el respaldo por TURN/TLS
  en el puerto 443.
- Revisión de que ningún componente intermedio vea medios en claro (si se
  adopta cifrado de punta a punta).
