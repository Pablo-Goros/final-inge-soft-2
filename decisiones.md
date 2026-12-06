# Decisiones

## Topología de transmisión de video

### Disyuntiva

En una videollamada siempre existe un **servidor de señalización** que pone en
contacto a los participantes: intercambia la descripción de la sesión (códecs,
claves de cifrado) y las direcciones de red. Por ese servidor **no pasa video**,
solo mensajes de control.

La decisión de arquitectura es **por dónde viaja el audio y el video** una vez
establecida la sesión:

- **Directo entre los participantes**: menor latencia y costo de
  infraestructura casi nulo, pero sin control centralizado (no hay grabación
  del lado del servidor, ni medición de calidad, ni adaptación por
  participante) y no escala a más de 3 o 4 personas.
- **A través de un servidor**: más costo de ancho de banda y algo más de
  latencia, a cambio de control: grabación, adaptación de calidad, métricas y
  escalabilidad a muchos participantes.

Además, la conexión directa no siempre es posible: algunas redes (firewalls
corporativos, NAT estrictos) la bloquean, por lo que hace falta un plan de
respaldo.

### Alternativas

#### 1. P2P (conexión directa)

```
PC A ═════════ video ═════════ PC B
   ╲                          ╱
    └── señalización (solo texto) ──┘
```

- El video viaja directo entre las dos computadoras.
- Funciona cuando el router lo permite: con STUN cada equipo descubre su IP
  pública. Es el caso más común en redes hogareñas.
- **Ventajas**: mínima latencia, sin costo de ancho de banda para el
  proveedor.
- **Desventajas**: no permite grabar en el servidor ni medir calidad de forma
  centralizada; no escala a más de 3 o 4 participantes.

#### 2. P2P con relay (TURN)

```
PC A ══ video ══> [TURN] ══ video ══> PC B
```

- Se usa cuando la red bloquea la conexión directa (firewall corporativo, NAT
  estricto).
- El video **sí pasa por el servidor**, pero cifrado: el TURN solo reenvía
  bytes y no puede ver el contenido.
- Lógicamente sigue siendo P2P; el relay funciona como un "caño".
- Suele necesitarse en aproximadamente el 10–20 % de las llamadas, según el
  tipo de red.
- **Ventajas**: atraviesa casi cualquier firewall (puede ir por TLS en el
  puerto 443).
- **Desventajas**: agrega latencia y costo de ancho de banda; no aporta
  control sobre la calidad.

#### 3. Servidor de medios (SFU)

```
PC A ══ video ══> [SFU] ══ video ══> PC B
```

- El video **siempre pasa por el servidor**, aunque la conexión directa sea
  posible.
- El SFU no es un caño pasivo: lee los encabezados, elige qué calidad enviar a
  cada participante (simulcast), retransmite paquetes perdidos, mide la
  calidad y puede grabar.
- **Ventajas**: grabación, adaptación de calidad por participante, métricas,
  escala a muchos participantes.
- **Desventajas**: mayor costo de infraestructura y ancho de banda; latencia
  levemente mayor que el P2P directo.

### Referencia de mercado

- Twilio ofrece salas P2P y salas con SFU (Group Rooms), y recomienda SFU.
- Vonage ofrece modo *relayed* (P2P) y modo *routed* (SFU).
- Agora envía siempre el video por su propia red de servidores (no P2P).

En telemedicina y educación online se suele elegir **SFU**, porque esos
servicios necesitan grabación, métricas de calidad y adaptación a conexiones
malas.

### Decisión

_Pendiente._

---

## Balanceo de carga

### Disyuntiva

En una aplicación web común, un balanceador reparte cada request a cualquier
servidor, porque los servidores no guardan estado. En una videollamada eso no
alcanza, por dos motivos:

1. **Los participantes de una misma sala tienen que coincidir** en el mismo
   servidor de medios (o en servidores conectados entre sí); no se los puede
   repartir al azar.
2. **El video viaja por UDP en tiempo real**: poner un balanceador clásico en
   el medio agrega latencia, se vuelve cuello de botella y complica el
   establecimiento de la conexión (ICE/DTLS necesitan una IP:puerto estable del
   servidor).

Por eso cada plano del sistema se balancea de forma distinta:

| Plano | Protocolo | ¿Tiene estado? | Balanceo habitual |
|---|---|---|---|
| API | HTTPS | No | LB capa 7 clásico (round robin / menos conexiones) |
| Señalización | WebSocket (TCP) | Sí (conexión larga) | **A decidir** (ver 1) |
| Medios (SFU) | UDP (SRTP) | Sí (sala en memoria) | **A decidir** (ver 2) |
| TURN | UDP/TCP/TLS | Sí (asignación de relay) | Anycast o GeoDNS + DNS round robin |
| Global | DNS | — | GeoDNS por región |

```
                         ┌──────────────┐
  Cliente ──── DNS ────> │   GeoDNS     │  elige región cercana
                         └──────────────┘
     │ (1) HTTPS
     ▼
 ┌────────────────┐     ┌─────────────────────────────┐
 │ LB HTTP (L7)   │───> │ API backend (sin estado) ×N │──┐
 └────────────────┘     └─────────────────────────────┘  │
     │ (2) WebSocket                         ┌──────────────────────┐
     ▼                                       │ Orquestador de salas │
 ┌────────────────┐     ┌──────────────────┐ │ "sala X → SFU 7"     │
 │ LB TCP/WS      │───> │ Señalización ×N  │<┤ (Redis / BD)         │
 └────────────────┘     └──────────────────┘ └──────────────────────┘
     │ (3) UDP directo al SFU asignado ─────────────> ┌───────────┐
     └──────────────────────────────────────────────> │  SFU 7    │
                                                      └───────────┘
```

### 1. Señalización: cómo coordinar participantes de una misma sala

La conexión WebSocket dura toda la llamada, así que el balanceador debe
mantener cada cliente en el mismo nodo (*sticky*). El problema es que dos
participantes de la misma sala pueden quedar en nodos distintos.

#### Alternativa A: sesión fija + bus pub/sub entre nodos

- Cada cliente cae en cualquier nodo; los nodos se comunican por un bus de
  mensajes (p. ej. Redis pub/sub): el nodo 1 publica "evento de la sala X" y
  el nodo 3 lo reenvía a su cliente.
- **Ventajas**: reparto de carga parejo; agregar nodos es simple.
- **Desventajas**: un componente más (el bus) y un salto extra en cada mensaje.

#### Alternativa B: enrutamiento por sala (hash del `roomId`)

- El balanceador usa el identificador de sala para que todos sus
  participantes caigan en el mismo nodo.
- **Ventajas**: sin bus intermedio; el estado de la sala está en un solo lugar.
- **Desventajas**: reparto desparejo si hay salas muy grandes; al agregar o
  quitar nodos hay que redistribuir salas (hash consistente).

En ambos casos, el estado de la sala se guarda fuera del nodo (Redis/BD): si
un nodo cae, el cliente se reconecta a otro y recupera el estado. El video no
se corta porque viaja por otro camino.

#### Decisión

_Pendiente._

### 2. Medios: cómo asignar participantes a servidores SFU

#### Alternativa A: balanceador UDP (capa 4) delante de los SFU

- Todos los clientes apuntan a una IP virtual; el balanceador reparte los
  flujos UDP entre los SFU.
- **Ventajas**: modelo conocido; los SFU no necesitan IP pública propia.
- **Desventajas**: no garantiza que los participantes de una sala coincidan
  en el mismo SFU; el balanceador pasa a ser cuello de botella para tráfico de
  gigabits; agrega latencia y complica ICE/DTLS.

#### Alternativa B: orquestador asigna SFU por sala + conexión directa

- Cada SFU tiene IP pública propia y reporta su carga (CPU, ancho de banda,
  pistas activas) varias veces por segundo.
- Al crear la sala, un orquestador elige el SFU según región, carga y
  estado de salud, y guarda "sala X → SFU 7" en Redis.
- La señalización le entrega al cliente la IP del SFU, y el cliente se conecta
  **directo**. El balanceo ocurre una vez por sala, no por paquete.
- **Ventajas**: sin cuello de botella ni latencia extra; todos los de la sala
  coinciden en el mismo SFU.
- **Desventajas**: hay que construir el orquestador; si un SFU cae, la sala
  se reasigna y los clientes hacen *ICE restart* (corte breve de 1 a 3 s).

#### Alternativa C: SFUs en cascada

- Igual que B, pero cada participante se conecta al SFU más cercano a él, y
  los SFU de una misma sala se conectan entre sí (idealmente por una red
  privada entre regiones).
- **Ventajas**: menor latencia para participantes lejanos (p. ej. Buenos
  Aires ↔ Madrid); escala a salas muy grandes.
- **Desventajas**: mayor complejidad (sincronizar SFUs, enrutar entre
  regiones); más costo de infraestructura.

#### Prácticas comunes en cualquier alternativa

- **Autoescalado** según ancho de banda o pistas activas, no solo CPU.
- **Drenado**: antes de apagar un SFU se deja de asignarle salas nuevas y se
  espera a que terminen las actuales.
- **TURN de respaldo** si el UDP directo al SFU está bloqueado.

#### Decisión

_Pendiente._
