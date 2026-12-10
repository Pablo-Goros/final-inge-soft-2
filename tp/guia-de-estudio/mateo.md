# Guía de estudio: Mateo (videollamadas y plano de medios)

Esta guía lista **qué tenés que saber** para defender tu bloque. No resume el
informe: te dice dónde mirar (`tp/latex/secciones/…`) y qué preguntas tenés que
poder contestar sin leer. Cada ítem es una casilla: marcala cuando puedas
explicarlo en voz alta, con las alternativas descartadas y el motivo.

Las otras tres guías están en esta carpeta: [pablo.md](pablo.md),
[manuel.md](manuel.md) y [lucas.md](lucas.md).

## 0. Base común (la sabe todo el equipo)

- [ ] Teleconsulta bajo demanda en Argentina. Un paciente y un médico por
      consulta, sin grabación. Los datos clínicos persisten en el país y, si
      se usa nube pública, es IaaS para el desborde de medios.
- [ ] Carga de diseño: 700.000 consultas/año, 10 min de media y **200 activas**
      en el pico. Son unas 13,3 activas en promedio calendario. Con 1.000
      pedidos/h, esperas medias de 5/10/15 min implican 83/167/250 en cola.
- [ ] Dos núcleos activos, AMBA y Córdoba, con capacidad propia de 200 cada
      uno. Gran Mendoza es la ubicación elegida para el testigo, sujeto a
      comprobar la independencia del establecimiento y sus rutas.
- [ ] Tres conexiones: HTTPS con DPoP para datos clínicos, WSS para
      señalización y WebRTC para medios. La llamada puede seguir si se pierde
      el control y los medios permanecen sanos.
- [ ] Plazos que hay que distinguir: 30 s de reserva, 2 min para conservar la
      antigüedad del pedido desconectado, 5 min para retomar con el médico
      asignado, 15 min de espera por saturación y 24 h después del cierre
      para la observación diferida o la firma pendiente.
- [ ] Perfil nominal: 720p30, al menos 2,5 Mbps por sentido y RTT de hasta
      40 ms por tramo al SFU. Boca a oído p95 ≤ 150 ms, jitter < 30 ms y
      ningún congelamiento > 500 ms por consulta.
- [ ] Disponibilidad: 99,95 % mensual de reservas elegibles con medios
      cifrados en ambos sentidos dentro de 30 s desde la reserva. Desde el
      primer intento se propone 99 % de pedidos elegibles con medios en
      15 min, con hasta 1.000 pedidos/h y dotación acorde. Los pedidos que
      no se reservan también cuentan. Recuperación de medios tras perder
      un núcleo: p95 ≤ 10 s, máximo 30 s. RPO 0 para las escrituras clínicas
      confirmadas ante la pérdida de un sitio.
- [ ] Seis funciones en orden: videollamada, historia clínica, emisión de
      recetas, validación en farmacias, estudios e identidad. Atributos:
      seguridad, disponibilidad, rendimiento, tolerancia a fallas,
      confiabilidad, auditabilidad, escalabilidad, interoperabilidad,
      usabilidad y mantenibilidad.
- [ ] Alcance: un acompañante puede compartir el dispositivo del paciente.
      La farmacia valida en el portal y registra la dispensa en su sistema.
      La plataforma conserva su historia y consulta la Red Nacional con
      autorización. Si hay una emergencia, orienta y deriva. Los servicios
      locales despachan y atienden.
- [ ] Para la defensa, explicar qué condiciones convierten «cero fluctuación»
      y «protección absoluta» en objetivos observables, y qué falta medir
      antes del alta operativa.

## 1. Tus secciones del informe

| Sección | Archivo |
|---|---|
| Funcionalidad requerida (las 6 funciones ordenadas) | `funcionalidad.tex` |
| Vistas C4: contexto, contenedores y componentes | `arquitectura.tex` §Vistas C4 |
| Plano de medios: topología y servidor de medios | `arquitectura.tex` |
| Plano de medios: asignación de servidores de medios | `arquitectura.tex` |
| Plano de medios: adaptación a conectividad limitada | `arquitectura.tex` |
| Plano de medios: tecnologías | `arquitectura.tex` |
| Vista física: bordes, presupuesto de video y dimensionamiento | `vista-fisica.tex` |
| Punto crítico: transporte de video y adaptación de la llamada | `puntos-criticos.tex` |
| Punto crítico: falla del control de salas | `puntos-criticos.tex` |

## 2. Decisiones y alternativas

### 2.1 Topología de transmisión
- [ ] **Elección:** SFU con cifrado por cuadro (SFrame) sobre DTLS-SRTP por salto.
- [ ] Las otras cinco y por qué se descartan:
  - A: P2P con STUN (falla con NAT simétrico o UDP bloqueado; expone IP).
  - B: P2P con relay TURN propio (**la alternativa más fuerte**: cifra de punta a
    punta con menos piezas, pero retransmisiones por todo el camino y sin
    medición desde el servidor).
  - C: SFU con DTLS-SRTP solo (el SFU descifra, contra la protección absoluta).
  - E: híbrido P2P/SFU (dos caminos y dos modelos de cifrado; la conmutación
    corta la llamada cuando la red ya está mal).
  - F: MCU (decodifica y recodifica, incompatible con extremo a extremo).
- [ ] Las tres razones de D frente a B: medir la «cero fluctuación» desde el
      servidor (RTCP), recuperar pérdidas cerca del paciente (RTT ≤ 40 ms al
      SFU), un destino que la plataforma asigna y verifica.
- [ ] Qué se paga: servidores con estado, egreso ≈ 0,9 Gbps por sentido por
      núcleo, código propio de señalización y orquestación, SFrame y MLS en los
      clientes, un salto más y metadatos visibles.
- [ ] **Condición de reapertura:** si SFrame con VP8 o la reconexión con MLS
      falla en la matriz objetivo, evaluar P2P con TURN forzado para el
      perfil afectado. La prueba previa bloquea clientes incompatibles en
      el diseño inicial.
- [ ] Riesgo abierto: que mediasoup reconozca cuadros clave VP8 cifrados con
      SFrame; plan B: prefijo del cuadro visible y autenticado.

### 2.2 Servidor de medios
- [ ] **Elegida:** mediasoup v3 (librería Node.js con *workers* C++, ISC).
- [ ] Alternativas: LiveKit OSS (segunda opción, simplifica integración y
      condiciona el ruteo), Janus y Jitsi Videobridge (más integración u
      operación para el caso 1 a 1).
- [ ] Todas libres y autooperadas (restricción de IaaS).
- [ ] Implementación: un SFU por sala, VP8 + Opus, un flujo por emisor,
      `WebRtcServer` con un puerto UDP y uno TCP por *worker*, agente en Node.js
      que publica latido y ejecuta órdenes.
- [ ] coturn: UDP 3478, TCP y TLS 443; credenciales efímeras con HMAC; solo
      releva a los bloques de IP de los SFU; rechaza *loopback*, privadas y
      169.254.169.254.
- [ ] No hay modo sin cifrado por cuadro: la prueba previa bloquea clientes
      incompatibles.

### 2.3 Asignación de servidores de medios
- [ ] **Elección:** orquestador por sala, asignación al admitir según RTT
      medido y reserva preasignada.
- [ ] Descartadas: balanceo por DNS o flujo y selección por IP. No garantizan
      un solo destino para la sala ni reflejan la ruta móvil real. La cascada
      queda como evolución si cambia la escala de una sala.
- [ ] Variantes de conmutación: elegir el destino al caer, transportes abiertos
      contra la reserva, **reserva preasignada sin transportes** (elegida);
      condición de reapertura: no recuperar con p95 < 5 s ante caída de host.
      El ensayo de control de salas fija p95 < 3 s como objetivo más exigente.
- [ ] El proceso (alta del SFU con latido 500 ms y caída a 2 s;
      ingreso por PowerDNS; prueba previa con RTT por STUN; espera sin IP de
      SFU; asignación al admitir con CAS; transportes; medios UDP → ICE-TCP →
      TURN/TLS 443; conmutación; drenado y cierre).
- [ ] Filtro de elegibilidad: latido vigente, sin drenar, CPU y egreso < 70 %,
      ubicado en Argentina; criterio: mínimo RTT del paciente con RTT del médico
      ≤ 80 ms; reserva en el otro núcleo.
- [ ] Clave `salas/<sala_id>`: SFU principal, reserva, sitio coordinador,
      generación. Un único escritor, CAS «crear si no existe», quórum 2 de 3.
      etcd de medios separado del clínico y por qué.
- [ ] Residencia del SFU sale del certificado, no de lo que declara.
- [ ] Qué pasa sin autoridad (orquestador o etcd sin quórum): llamadas sanas
      siguen, admisiones esperan, reconexiones al destino vigente sin cambio de
      generación, sala que necesita mover pasa a pausa.
- [ ] Debilidades: prueba previa +1 s, objetivo p95 < 300 ms admisión → ICE
      (supuesto), capacidad ociosa ≈ mitad, falta medir capacidad por host.
- [ ] Decisiones aceptadas: activación del desborde, espera por saturación.

### 2.4 Adaptación a conectividad limitada
- [ ] **Elegida:** un flujo VP8 por emisor adaptado en el dispositivo.
      Descartadas: simulcast (sube más, cuadro clave al cambiar), SVC VP9/AV1
      (CPU y calor en gama baja). Cuándo se reabre (objetivo de 2 s y número de
      participantes).
- [ ] **Respaldo telefónico:** elegido *no* tenerlo. Descartados: *gateway*
      dentro del grupo cifrado (FreeSWITCH y Asterisk no implementan SFrame ni
      MLS) y *gateway* en conexión separada (audio legible, costo por minuto).
- [ ] **Escalera de 6 niveles** de memoria: 0 (≥ 2,5 Mbps, 720p30/1080p),
      1 (0,4–2,5 Mbps, 360p), 2 (150–400 kbps o pérdida > 5 %, 180p15 con RED),
      3 (< 150 kbps o pérdida > 10 % por 5 s, solo audio, 40 ms, DTX, RED, 300 ms),
      4 (> 2 s sin medios, ICE restart), 5 (30 s, pausa 5 min).
- [ ] Baja al instante y sube tras 10 s estables; el tope de bitrate para el
      emisor lo estima el SFU y llega por señalización cada 1–2 s.
- [ ] Opus con RED y tasa variable restringida, NACK y RTX en el tramo corto,
      FlexFEC solo con RTT > 150 ms.
- [ ] Presupuesto estimado de latencia: 30 + red + 3 + red + 30 + 20 + 5 ≈
      128 ms con 40 ms de RTT en cada tramo. Si un tramo sube a 80 ms de
      RTT, el total estimado es 148 ms y el objetivo p95 del desborde es 200 ms.
- [ ] Bandeja de salida cifrada e idempotente para observaciones y recetas.
- [ ] Debilidades: 1–2 s de reacción en la bajada, paciente sin datos queda sin
      atención, DTX revela cuándo habla cada uno.

### 2.5 Tecnologías de medios (tabla del informe)
- [ ] Node.js + TypeScript, mediasoup, coturn, NATS + JetStream, etcd v3,
      HAProxy + keepalived, PowerDNS, `RTCRtpScriptTransform` (web),
      libwebrtc con `FrameEncryptor` (nativo), OpenMLS o mls-rs, VP8 y Opus,
      con licencia y motivo de cada una. Por qué VP8 y no H.264 (NAL).

### 2.6 Vistas C4 (las explicás vos)
- [ ] **Contexto:** actores (paciente, médico, farmacéutico, operación) y
      externos (Red Nacional, RENAPER/Mi Argentina, REFEPS, REFES,
      certificadores; repositorios de receta e índice nacional previstos).
- [ ] **Contenedores:** cómo viaja cada cosa (HTTPS+DPoP, WSS, WebRTC/TURN 443,
      NATS, etcd donde solo escribe el orquestador); las dos figuras (consulta y
      núcleo).
- [ ] **Componentes de medios:** gestor de conexión, secuenciador MLS, cliente
      de asignación, control de topes; monitor de salud y asignador del
      orquestador; sujetos NATS.
- [ ] **Componentes de `api-clinica`:** filtro común (token + DPoP + OPA),
      módulos, auditoría + idempotencia + outbox en una transacción.
- [ ] Convención C4: azul para clínica, verde para medios, violeta para
      farmacia y firma, gris punteado para externos y trazo grueso para
      audio y video.
- [ ] Cruzar C4 con las vistas lógica y de desarrollo de Manuel.

## 3. Puntos críticos que defendés

### 3.1 Transporte de video y adaptación de la llamada
- [ ] Problema (cero fluctuación, paciente rural, nada saca el contenido del
      cifrado) y las cuatro piezas de la solución: establecimiento, escalera,
      rutas alternativas, reconexión.
- [ ] Establecimiento: prueba previa antes de la cola; SFU al admitir; el médico
      crea el grupo MLS; confirmación a los 30 s con intercambio cifrado en los
      dos sentidos.
- [ ] Rutas: ICE UDP → ICE-TCP → TURN/TLS 443 y por qué TCP solo si falta UDP.
- [ ] Reconexión: nivel 4 a los 2 s, WSS nuevo con DPoP nueva, ICE restart al
      mismo SFU, claves conservadas si hay estado; sala cambia de SFU solo si
      falta latido o la pérdida se corrobora.
- [ ] Ensayos con `tc netem`: perfil nominal, cortes de 20 y 60 s, degradación
      de subida o bajada, solo audio a 40 kbps y cliente limitado a TCP/443.
      Revisar que los cambios de nivel no dejen cuadros sin cifrar.
- [ ] Caída de un *worker* de mediasoup: transportes nuevos en el mismo host,
      sin rotar claves, < 2 s.

### 3.2 Falla del control de salas
- [ ] Principio: **los medios sanos no dependen del control**.
- [ ] Casos: cae un SFU o un núcleo (lista autenticada de ingresos, 1 s sin RTP,
      latido, corroboración, generación siguiente con quórum); cae también la
      reserva; se pierde la autoridad (estados *Sin autoridad* → *Recuperando*,
      reconexiones antes que altas); cae la señalización; partición AMBA–Córdoba
      (gana el lado con el testigo).
- [ ] Orden de plazos: 1 s, 2 s, 2 s de latido, 10 s de WSS, 30 s de pausa.
- [ ] Ensayos con 200 consultas y cifrado activo. Caída de un núcleo: p95
      ≤ 10 s y máximo 30 s para las salas afectadas. Un corte de
      señalización se mide aparte: WSS p95 < 2 s sin cortar medios.
- [ ] Dos orquestadores que intentan conmutar a la vez producen una sola
      generación. Se limita a dos migraciones por sala cada 5 min como supuesto.
- [ ] Justificación: por qué suspender admisiones antes que arriesgar una sala
      partida; por qué cachés locales o copias asíncronas no sirven.

## 4. Vista física (tu parte)
- [ ] Bordes regionales: cuándo se justifican (demanda o RTT medido de ambos
      participantes), SFU elegible por residencia, salud, capacidad, conectividad.
- [ ] Presupuesto de video: 2 Mbps de referencia, +15 % margen → ≈ 0,9 Gbps por
      sentido por núcleo; 1,5/2/3 Mbps → 600/800/1.200 Mbps; nivel 0 pide
      2,5 Mbps.
- [ ] Capacidad útil por host (CPU por *worker*, pps, ancho de banda, calidad);
      ejemplo 100 salas por host → 3 hosts por núcleo.
- [ ] Presupuesto por núcleo: 0,92 Gbps por sentido de medios, hasta otros
      0,92 por tramos públicos adicionales de relay y 1 Gbps agregado por
      sentido para estudios. Se proponen 4 Gbps útiles simétricos por sitio
      aun con una ruta caída. El relay local también carga la red interna.
- [ ] Presupuesto de descarga de estudios por nivel del video (tabla de
      `estudios durante la consulta`): lo defendés junto con Lucas.

## 5. Atributos, riesgos, supuestos y trade-offs
- [ ] Atributos que liderás: Rendimiento y Tolerancia a fallas.
- [ ] Riesgos de videollamada (5): navegadores sin cifrado por cuadro, paciente
      sin datos, mediasoup/VP8/SFrame, DTX y tamaño de paquetes, capacidad real
      del host.
- [ ] Supuestos de videollamada (5): 2 Mbps/sentido, clientes con cifrado por
      cuadro, mediasoup + SFrame, RTT p95 ≤ 40 ms, pocos relays TURN; y qué
      pasa si resultan falsos.
- [ ] Parámetros a medir: bitrate por nivel, tiempo del tope, capacidad por host,
      latencia de asignación, plazos 2 y 5 min.
- [ ] Trade-offs: control y medición sobre simplicidad; confidencialidad sobre
      continuidad; consistencia de asignación sobre admisión; estado mínimo sobre
      velocidad de conmutación.

## 6. Preguntas que te van a hacer
1. ¿Por qué un SFU si en 1 a 1 alcanzaría P2P con TURN?
2. ¿Qué ve el SFU? ¿Qué ve coturn? ¿Qué ve la señalización?
3. ¿Cómo se evita que médico y paciente caigan en SFU distintos?
4. ¿Qué pasa con una llamada en curso si muere el etcd de medios?
5. ¿Cuánto tarda en recuperarse una sala si cae AMBA y cómo se mide?
6. ¿Por qué no hay respaldo telefónico? ¿Qué ve un paciente sin datos?
7. ¿Qué hacés si mediasoup no reconoce los cuadros clave con SFrame?
8. ¿Por qué un flujo por emisor y no simulcast?
9. ¿Cuál es la diferencia entre recuperar el WSS, perder un host de medios
   y perder un núcleo completo? ¿Qué se mide en cada caso?
