# Guía de estudio: Mateo (videollamadas y plano de medios)

Esta guía lista **qué tenés que saber** para defender tu bloque. No resume el
informe: te dice dónde mirar (`tp/latex/secciones/…`) y qué preguntas tenés que
poder contestar sin leer. Cada ítem es una casilla: marcala cuando puedas
explicarlo en voz alta, con las alternativas descartadas y el motivo.

Las otras tres guías están en esta carpeta: [pablo.md](pablo.md),
[manuel.md](manuel.md) y [lucas.md](lucas.md).

## 0. Base común (la sabe todo el equipo)

- [ ] Sistema: teleconsulta bajo demanda en Argentina, 1 paciente y 1 médico por
      consulta, sin grabación, datos clínicos en el país, nube pública solo IaaS.
- [ ] Carga: 700.000 consultas/año, 10 min de media, pico de **200 activas**
      (≈13,3 de promedio calendario). Cola: 1.000 pedidos/h con esperas de
      5/10/15 min dan 83/167/250 personas (ley de Little).
- [ ] Dos núcleos (AMBA y Córdoba), cada uno sostiene las 200 solo; testigo de
      quórum en Gran Mendoza.
- [ ] Núcleo clínico separado del plano de medios. El cliente usa tres
      conexiones: HTTPS con DPoP (clínica), WSS (señalización) y WebRTC (medios).
- [ ] Plazos: reserva 30 s · pedido desconectado 2 min · consulta en pausa 5 min ·
      saturación de medios 15 min · firma y observación diferida 24 h.
- [ ] Objetivos: boca a oído p95 ≤ 150 ms, jitter < 30 ms, sin congelamiento
      > 500 ms; recuperación de medios p95 ≤ 10 s y máximo 30 s ante la caída de
      un núcleo; RPO clínico 0.
- [ ] Orden de las 6 funciones y de los 10 atributos de calidad (ver
      `funcionalidad.tex` y `atributos-de-calidad.tex`).
- [ ] Qué dicen la introducción y la conclusión (qué se traduce de «cero
      fluctuación» y «protección absoluta», qué queda por medir).
- [ ] Colores C4: azul núcleo, verde medios, violeta zonas restringidas, gris
      punteado externos, línea gruesa = audio/video.
- [ ] Alcance: un acompañante presencial puede compartir el dispositivo del
      paciente; la farmacia dispensa y registra por fuera; no reemplaza la HC de
      otros efectores. Emergencias: el cliente muestra los contactos locales
      (cargados antes de la llamada) y el médico puede indicar derivación; el
      despacho es de los servicios locales; protocolo a validar por jurisdicción.
- [ ] Tareas de todo el equipo: carátula, índice, bibliografía, revisión final y
      PDF; cada persona le pasa a Lucas de 3 a 5 supuestos y riesgos de su
      bloque.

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
| Plantilla común de diagramas | `tp/recursos/plantilla-de-diagramas.md` |

## 2. Decisiones y alternativas

### 2.1 Topología de transmisión
- [ ] **Elegida D:** SFU con cifrado por cuadro (SFrame) sobre DTLS-SRTP por salto.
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
- [ ] **Condición de reapertura hacia B:** en la matriz de dispositivos,
      SFrame con VP8 y reconexión con MLS deben pasar los ensayos; el perfil que
      falle pasa a P2P con TURN.
- [ ] Riesgo abierto: que mediasoup reconozca cuadros clave VP8 cifrados con
      SFrame; plan B: prefijo del cuadro visible y autenticado.

### 2.2 Servidor de medios
- [ ] **Elegida:** mediasoup v3 (librería Node.js con *workers* C++, ISC).
- [ ] Descartadas: LiveKit OSS (segunda opción; su ruteo fijaría la asignación y
      el balanceo; solo autoalojado), Janus (GPLv3, sin *clustering*, fallas de
      memoria en C), Jitsi Videobridge (demasiados componentes).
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
- [ ] **Elegida E:** orquestador por sala, asignación al admitir según RTT
      medido y reserva preasignada.
- [ ] Descartadas: A IPVS (reparte por flujo, no por sala), B orquestador sin
      definir criterios, C hash por sala (ignora carga y RTT), D cascada siempre
      (duplica servidores en 1 a 1).
- [ ] Variantes de conmutación: elegir el destino al caer, transportes abiertos
      contra la reserva, **reserva preasignada sin transportes** (elegida);
      condición de reapertura: no lograr < 3 s ante caída de host.
- [ ] Los 9 pasos del proceso (alta del SFU con latido 500 ms y caída a 2 s;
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
- [ ] Presupuesto de latencia: 30 + red + 3 + red + 30 + 20 + 5 ≈ 128 ms con
      40 ms de RTT y ≈ 148 ms con 80 ms (por eso 200 ms en el desborde, G.114).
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
- [ ] Tabla de fallas (10 filas) y tabla de verificación con `tc netem`.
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
- [ ] Tabla de fallas (10 filas) y de verificación; límite de 2 migraciones por
      sala cada 5 min.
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
- [ ] Cómo el tráfico de estudios entra en el dimensionamiento.
- [ ] Presupuesto de descarga de estudios por nivel del video (tabla de
      `estudios durante la consulta`): lo defendés junto con Lucas.

## 5. Atributos, riesgos, supuestos y trade-offs
- [ ] Atributos que lideras: Rendimiento y Tolerancia a fallas.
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
