# Asignación de servidores de medios

**Estado:** propuesta

## Contexto

Con la [topología SFU](topologia-de-transmision-de-video.md), cada consulta
vive en la memoria de un servidor de medios: los SFU son, por definición,
servidores con estado. Hay que decidir cómo se reparten las salas entre los
SFU y cómo llega el tráfico de cada participante al SFU correcto.

En un balanceo web común, el balanceador reparte cada request a cualquier
servidor. En video eso no alcanza:

1. **Los participantes de una misma sala tienen que coincidir** en el mismo SFU
   (o en SFU conectados entre sí).
2. **El video viaja por UDP en tiempo real.** Un balanceador clásico en el
   medio agrega latencia, se vuelve cuello de botella y complica el
   establecimiento de la conexión, porque ICE y DTLS necesitan una IP:puerto
   estable del servidor.

### Antecedente

La devolución de Clases Virtuales (PR-005) marca como **omisión crítica** no
documentar el proceso completo de balanceo de los SFU. El equipo proponía que
una aplicación eligiera la instancia SFU, pero también que el servicio interno
de Kubernetes enrutara el tráfico hacia los pods, y la devolución señala que
no queda claro cómo llega el tráfico externo a esa instancia. Esta decisión
tiene que documentar el flujo de punta a punta.

La consigna exige cero fluctuación y operación continua ante fallas, incluso
en zonas remotas (PR-001, p. 2), y prohíbe servicios gestionados de nube
pública (PR-001, p. 1).

## Alternativas

El fundamento técnico de esta sección es conocimiento general.

### A. Balanceador UDP (capa 4) delante de los SFU

- Todos los clientes apuntan a una IP virtual; el balanceador reparte los
  flujos UDP entre los SFU.
- **Ventajas:** modelo conocido; los SFU no necesitan IP pública propia.
- **Desventajas:** no garantiza que los participantes de una sala coincidan
  en el mismo SFU; es un cuello de botella para tráfico de gigabits; agrega
  latencia y complica ICE/DTLS. Es la ambigüedad que señaló PR-005.

### B. Orquestador asigna SFU por sala + conexión directa

- Cada SFU tiene IP pública propia y reporta su carga (CPU, ancho de banda,
  pistas activas) y su estado de salud varias veces por segundo.
- Al crear la sala, un orquestador elige el SFU según región, carga y estado
  de salud, y registra "sala X → SFU 7" en un almacén compartido.
- La señalización le entrega al cliente la IP del SFU, y el cliente se conecta
  **directo**, sin balanceador en el camino del video. El balanceo ocurre una
  vez por sala, no por paquete.
- **Ventajas:** sin cuello de botella ni latencia extra; todos los de la sala
  coinciden en el mismo SFU; el flujo es explícito y verificable.
- **Desventajas:** hay que construir el orquestador; si un SFU cae, la sala
  se reasigna y los clientes hacen *ICE restart* (corte breve de 1 a 3 s,
  estimado).

### C. SFU en cascada

- Igual que B, pero cada participante se conecta al SFU más cercano a él, y
  los SFU de una misma sala se conectan entre sí.
- **Ventajas:** menor latencia para participantes lejanos (por ejemplo, un
  paciente en una zona remota y un especialista en otra provincia); escala a
  salas grandes.
- **Desventajas:** más complejidad (sincronizar SFU, enrutar entre regiones);
  más costo de infraestructura.

## Elección

_Pendiente de decisión del equipo._ Recomendación: **B**, dejando C como
evolución si la distribución geográfica de médicos y pacientes lo justifica.

## Justificación

- Resuelve de forma explícita la omisión señalada en PR-005: queda claro quién
  elige el SFU, dónde se registra la asignación y por qué camino llega el
  tráfico.
- Sin balanceador en el camino del video, no se suma latencia ni un punto
  único de falla, en línea con el requisito de cero fluctuación.
- Se implementa con software propio sobre IaaS, sin servicios gestionados.

## Flujo de punta a punta

1. El cliente resuelve el dominio; GeoDNS devuelve la región más cercana.
2. El cliente pide unirse a la consulta por HTTPS. El LB L7 lo envía a
   cualquier instancia de la API, que valida el rol (médico o paciente) y
   emite un token.
3. La API consulta al orquestador. Si la sala no existe, el orquestador elige
   un SFU sano y con capacidad en la región, y registra la asignación.
4. El cliente abre el WebSocket de señalización y recibe la oferta SDP con la
   IP del SFU asignado y las direcciones TURN de respaldo.
5. El cliente se conecta por UDP directo al SFU (o por TURN si UDP está
   bloqueado).
6. El otro participante repite los pasos y recibe el mismo SFU desde el
   registro.

## Consecuencias

- **Health checks:** cada SFU publica su estado con un TTL. Si deja de
  hacerlo, el orquestador lo considera caído.
- **Conmutación ante fallas:** el orquestador reasigna las salas de un SFU
  caído, la señalización avisa a los clientes y estos hacen *ICE restart*
  hacia el nuevo SFU.
- **Autoescalado** según ancho de banda o pistas activas, no solo CPU.
- **Drenado:** antes de apagar un SFU, se deja de asignarle salas nuevas y se
  espera a que terminen las actuales.
- **TURN de respaldo** (coturn) si el UDP directo al SFU está bloqueado.
- El orquestador y su almacén de asignaciones pasan a ser críticos; requieren
  réplica.

## Verificación

- Prueba de caída de un SFU en plena consulta: medir el tiempo hasta que el
  video se restablece en el nuevo SFU.
- Prueba de carga: confirmar que el orquestador no asigna salas a SFU
  saturados y que los participantes de una sala siempre coinciden.
- Prueba de drenado: un SFU marcado para apagarse no recibe salas nuevas y no
  corta las existentes.
