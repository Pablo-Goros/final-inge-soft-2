# Guía de estudio: Pablo (infraestructura, estructura y comunicación)

Esta guía lista **qué tenés que saber** para defender tu bloque. No resume el
informe: te dice dónde mirar (`tp/latex/secciones/…`) y qué preguntas tenés que
poder contestar sin leer. Cada ítem es una casilla: marcala cuando puedas
explicarlo en voz alta, con las alternativas descartadas y el motivo.

Las otras tres guías están en esta carpeta: [mateo.md](mateo.md),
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
| Visión general y estilo arquitectónico | `arquitectura.tex` §Visión general |
| Vista de desarrollo (4+1), en coordinación con Manuel | `arquitectura.tex` §Vista de desarrollo |
| Balanceo de la señalización | `arquitectura.tex` §Plano de medios |
| Comunicación, persistencia e infraestructura | `arquitectura.tex` |
| Tecnologías, metodología y proceso de desarrollo | `arquitectura.tex` |
| Vista física (casi toda) | `vista-fisica.tex` |
| Punto crítico: escrituras clínicas durante la caída de un sitio (mecanismo de réplica y recuperación) | `puntos-criticos.tex` |
| Punto crítico: despliegue con consultas activas | `vista-fisica.tex` §Plataforma de ejecución |

## 2. Decisiones y alternativas

### 2.1 Estilo arquitectónico
- [ ] **Elegida:** núcleo modular (monolito modular con Spring Modulith) con roles
      de ejecución aislados (`api-clinica`, `validacion`, `firma`,
      `relay-outbox`, conector FHIR, ingesta y frente de estudios).
- [ ] Descartadas: una sola aplicación que incluya la señalización (comparte
      ciclo de vida con la API); un microservicio por módulo (coordinar fallas y
      estados entre servicios); una base por módulo (coordinar escrituras y
      respaldos).
- [ ] Qué se gana (auditoría, idempotencia y outbox en una transacción local) y
      qué se paga (configuración de red, permisos y capacidad por zona;
      conexiones de integraciones lentas).
- [ ] Cómo se verifican las dependencias entre módulos (CI) y los esquemas y
      roles de PostgreSQL por módulo, y los pools separados.
- [ ] Prueba de preproducción: reinicio de la API con 200 consultas activas y
      saturación del portal de farmacias.

### 2.2 Plataforma de infraestructura
- [ ] **Elegida:** hardware propio en colocation, AMBA y Córdoba, operadores
      distintos.
- [ ] Descartadas: centro de datos propio (carga operativa); todo en IaaS
      (demostrar independencia de sitios y custodia de claves); IaaS nacional
      solo como desborde de medios.
- [ ] La restricción «solo IaaS» viene de la consigna.
- [ ] Reserva: un núcleo solo sostiene las 200 del pico, incluidas las que
      ya atendía. Las 400 plazas combinadas quedan ocupadas cerca del 3,3 %
      en promedio calendario y al 50 % en el pico. Es capacidad con un host
      retirado por núcleo.
- [ ] Qué se verifica antes de contratar: rutas de fibra, dependencia entre
      operadores, energía, intervención local, RTT entre núcleos, SLA.
- [ ] Operar ambos sitios activos vs reserva pasiva y por qué.

### 2.3 Ejecución y operación
- [ ] **Elegida:** contenedores OCI con Podman y unidades Quadlet de systemd; VMs
      KVM para aplicaciones, hosts dedicados para medios; imagen inmutable con
      `mkosi`; OpenTofu para infraestructura; Ansible por tipo de host.
- [ ] Descartada: Kubernetes autooperado (su planificador aporta poco con
      hardware fijo y SFU ligado a IP pública); qué obliga la elegida (ensayar
      reposición, drenaje y reversión).
- [ ] Imágenes firmadas, registro propio, versión por *digest*, promoción del
      mismo artefacto de preproducción a producción.
- [ ] Prueba: imagen sin firma válida rechazada, reversión a la última aprobada.

### 2.4 Despliegue y reversión sin cortar llamadas
- [ ] Medios: drenar el host (el orquestador lo excluye de nuevas asignaciones),
      nodo canario con llamada sintética, alertas a 30 min y suspensión a 60 min
      del lote, verificación de que cada núcleo sostiene 200 sin ese lote.
- [ ] API clínica: despliegue azul-verde, esquema compatible con ambas versiones,
      peso gradual en HAProxy, contracción del esquema tras la ventana de
      reversión, reintentos con el mismo identificador de operación.
- [ ] Componentes con estado: de a una réplica sin perder quórum.
- [ ] Parche urgente: migración anticipada al SFU de reserva (autorizada, auditada
      y ensayada aparte).
- [ ] Atributo Mantenibilidad: reversión en ≤ 5 min con 200 llamadas, 0 llamadas
      cortadas y 0 respuestas 5xx.
- [ ] Decisión aceptada «plazos de drenaje de medios» (30 y 60 min).

### 2.5 Persistencia y quórum
- [ ] **Elegida:** PostgreSQL + Patroni, primario único; el *commit* clínico exige
      acuse durable de una réplica del otro núcleo (`synchronous_commit = on`,
      réplicas del mismo sitio con `nosync`, modo estricto).
- [ ] Por qué el acuse local no alcanza; costo: p95 < 20 ms adicionales
      (supuesto). Descartadas: confirmar solo en el sitio sobreviviente (réplica
      asíncrona), multimaestro (resolver conflictos clínicos).
- [ ] Excepción: la admisión usa `synchronous_commit = local` para seguir
      admitiendo con un sitio caído. Las transiciones sin replicar pueden
      perderse. La conciliación requiere reserva vigente y evidencia del
      mismo intento, salvo consultas confirmadas que conserva el primario.
- [ ] Dos clústeres etcd separados (Patroni y medios), cada uno con un voto en
      AMBA, uno en Córdoba y uno en el testigo; por qué un voto por núcleo exige
      testigo y por qué no dos votos en un núcleo.
- [ ] Testigo en Gran Mendoza: dos VMs con redes y credenciales separadas.
      El establecimiento se elige tras verificar que las rutas, operadores,
      tránsito, energía y acceso operativo sean independientes.
- [ ] Promoción: ≤ 60 s (supuesto), con réplica elegible y evidencia de que el
      primario anterior quedó aislado; si el sobreviviente pierde el testigo se
      bloquea la promoción automática.
- [ ] Respaldos: pgBackRest, WAL archivado cada 60 s a un *bucket* Ceph RGW con
      Object Lock en el otro sitio, credenciales distintas del administrador,
      copia cifrada aislada.
- [ ] PITR: RPO ≤ 1 min con respecto al incidente, RTO ≤ 4 h desde que se
      declara la restauración. La conciliación puede abarcar hasta 24 h de
      actividad posterior al incidente. Se avisa al médico para que registre
      de nuevo las entradas ausentes; los identificadores de
      `entrada.confirmada` se conservan 7 días en JetStream.
- [ ] Punto crítico de escrituras (tu parte): respuesta perdida antes y después
      del COMMIT, `pg_stat_replication` para no informar confirmada sin copia
      remota, 503 con `Retry-After`, caída de cada sitio, caída prolongada
      (24 h), lectura degradada, corrupción lógica. La idempotencia en el
      cliente y el modelo de la HC los defiende Lucas.
- [ ] Pregunta abierta: restablecer la copia remota en menos de 24 h.

### 2.6 Comunicación y mensajería
- [ ] **Elegida:** NATS Core (efímero) + JetStream (durable), cuentas separadas
      para medios y clínica.
- [ ] Descartadas: solo NATS Core (consumidor desconectado sin recuperación);
      RabbitMQ con colas de quórum (cubre lo durable pero son dos modalidades).
- [ ] Cálculo: 200 consultas × 10 eventos ≈ 200 eventos/min.
- [ ] Patrón *outbox*: dato clínico y entrada de outbox en la misma transacción;
      `relay-outbox` publica en JetStream; consumidores deduplican por
      identificador; mensajes con referencias opacas.
- [ ] Espejo asíncrono y republicación desde el outbox. Corte de hasta 5 min
      a 200 eventos/min: 1.000 pendientes. Aplicar 20 eventos/s con unos
      3,3 nuevos/s deja unos 16,7/s para el atraso. Meta de hasta 2 min desde
      que vuelven el destino y el outbox, con un solo efecto por evento.
- [ ] Ensayos: cortar JetStream tras confirmar, perder el acuse, detener un
      consumidor.
- [ ] Sujetos NATS que conocés: `orq.asignar`, `sfu-estado`, `sfu.<id>.ctl`,
      `ds.<sala>`, `senal.sala.<sala_id>`.

### 2.7 Balanceo de la señalización y del ingreso
- [ ] Tabla de balanceo por plano: sitio (PowerDNS + DNSSEC), API (HAProxy
      TLS 1.3), WSS (HAProxy `leastconn` + NATS/JetStream), medios (orquestador y
      etcd), relay (credenciales efímeras). Ninguno usa balanceadores
      gestionados por un proveedor.
- [ ] **Elección:** cualquier nodo + JetStream como secuenciador por sala.
      Si un sitio pierde un *commit* MLS y los clientes no concuerdan sobre
      la época, deben volver a acordar claves.
- [ ] Descartadas: A (NATS núcleo no ordena ni guarda: dos *commits* MLS
      bifurcan el grupo); B hash por sala en HAProxy (sala en la URL antes de
      autenticar, estado muere con el nodo, remapeo en despliegues); señalización
      dentro del SFU/orquestador; Redis Pub/Sub o Streams (réplica asíncrona,
      otro clúster).
- [ ] Flujo: sitio ancla en el token; WSS sin token ni sala en la URL;
      *nonce* + DPoP en 5 s; una sesión por consulta, rol y clave DPoP;
      latidos (ping 5 s, caído a 10 s o 1 s con falta de RTP); revocación < 1 s.
- [ ] Caída del ingreso del sitio ancla: lista autenticada de los dos ingresos,
      límites de 20 conexiones sin autenticar por IP, DPoP por clave tras CGNAT.
- [ ] Dimensionamiento pendiente: hasta 400 conexiones activas + espera + ráfagas.

### 2.8 Stack y proceso de desarrollo
- [ ] Temurin 25 (con Java 21 de alternativa y su condición), Spring Boot 4.0,
      Spring Modulith 2.0, EU DSS 6.4, `jnats`, Node.js 24 + TypeScript para
      medios.
- [ ] MVC encaja con JDBC, la firma remota y la validación de PDF. WebFlux
      exigiría aislar esas operaciones bloqueantes. Quarkus REST las admite,
      con otro conjunto de integraciones y controles de módulos en CI.
- [ ] Por qué dos lenguajes: Java concentra transacciones y PAdES; Node integra
      mediasoup. Alternativas: todo Java (puente a mediasoup) y todo Node
      (PAdES en otro proceso o sustituir EU DSS). Contratos por HTTP y NATS
      versionados; medios sin acceso a tablas clínicas.
- [ ] Licencias de las piezas (Apache-2.0, MIT, GPL, LGPL, ISC, MPL) y por qué
      importan.
- [ ] Metodología: iteraciones por escenarios, CI con contratos y dependencias,
      pruebas en preproducción con datos sintéticos.

### 2.9 Observación
- [ ] Prometheus, Alertmanager, sondas WebRTC fuera de ambos núcleos con cuentas
      sintéticas; por qué una prueba de puerto no alcanza (ICE).
- [ ] Estadísticas de clientes sin contenido ni identificadores clínicos.
- [ ] Ensayo: pérdida de medios y pérdida del acuse remoto con HTTPS arriba;
      aviso aunque el colector quede aislado.

## 3. Vista física (`vista-fisica.tex`)

- [ ] Sitios y reserva: 100 salas por sitio antes del corte, recuperar las otras
      100; ensayos con ocupaciones desiguales y bordes/IaaS indisponibles.
- [ ] Desborde nacional: candidata zona local de AWS Buenos Aires
      (EC2, EBS gp2, IPv4 pública por nodo), mapeo IP pública-privada para ICE,
      DNS y asignación siguen en los núcleos, alta supuesta de 5 min.
- [ ] Umbral 70 % del límite propio (140 de 200 → 60 plazas libres); por qué se
      cuenta cada sala activa y reserva temporal. Con 1.000 pedidos/h y
      5 min de arranque pueden demandarse unas 83 plazas, así que se pide
      antes si la previsión supera el margen. Cierre por saturación a los
      15 min de ingreso y protección de la reserva de reconexión.
- [ ] Persistencia, quórum y respaldo (ver 2.5).
- [ ] **Tabla RPO/RTO por plano** (medios, señalización, admisión, HC/recetas/
      auditoría, estudios, JetStream, OpenBao, PITR) y la política «consistencia
      sobre disponibilidad de escritura» con 24 h de máximo tolerable.
- [ ] Observación y alertas (2.9).
- [ ] Dimensionamiento inicial supuesto: 3 hosts SFU por núcleo (100 salas c/u),
      ≥ 2 coturn, 2 HAProxy, 2 nodos PostgreSQL, 3 JetStream, 2 HSM por sitio,
      OpenBao 3 votantes AMBA + 2 no votantes Córdoba. Se proponen 4 Gbps
      útiles simétricos aunque se pierda una ruta: 0,92 Gbps por sentido
      de medios más hasta 0,92 de relay con tramo público adicional y
      1 de estudios. Sumar la replicación si usa ese circuito.
- [ ] Inventario por zona (ingreso, aplicaciones, control de salas, medios,
      farmacia, firma, datos, coordinación, observación). El frente de
      estudios y la ingesta quedan en aplicaciones, detrás del ingreso.
- [ ] Explicar el diagrama de sitios y el detalle de un núcleo con Manuel.
      Distinguir WireGuard entre sitios, mTLS entre servicios y las rutas
      públicas para HTTPS, WSS, ICE y TURN.

## 4. Atributos de calidad que liderás
- [ ] Disponibilidad: 99,95 % desde la reserva en 30 s y 99 % propuesto desde
      el primer intento en 15 min, medidos sobre sus poblaciones elegibles.
- [ ] Escalabilidad (nodo de medios extra aumenta consultas nominales; desborde).
- [ ] Mantenibilidad (reversión ≤ 5 min).
- [ ] La tabla «Cómo la arquitectura resuelve cada atributo» completa.

## 5. Riesgos, supuestos y trade-offs
- [ ] Riesgos (bloque Infraestructura): desborde que no habilita; ruta u operador
      compartido con el testigo; drenaje largo que demora un parche; falta de
      cobertura operativa del stack (≈ 20 piezas).
- [ ] Supuestos: independencia de los sitios, alta del desborde (5 min), duración
      del drenaje.
- [ ] Trade-offs: capacidad de reserva y costo fijo; costo de operar componentes
      propios (inventario de ~20 piezas); colocation sobre nube pública;
      durabilidad clínica sobre disponibilidad de escritura; continuidad de la
      admisión sobre durabilidad de la cola.
- [ ] Parámetros pendientes: capacidad por servidor, RPO recuperable de
      respaldos, promoción de Patroni, COMMIT síncrono, PITR, runtime Java,
      certificados y túneles.

## 6. Marco regulatorio y amenazas (nivel mínimo)
- [ ] Qué obligaciones condicionan el despliegue: confidencialidad, guarda
      clínica, firma digital, auditoría y acceso de farmacias habilitadas.
      El detalle lo defiende Manuel.
- [ ] Qué activos cruzan qué zonas del modelo de amenazas.

## 7. Preguntas que te van a hacer
1. ¿Por qué no Kubernetes? ¿Y por qué no todo en la nube?
2. ¿Qué pasa con las admisiones si cae AMBA? ¿Y con las escrituras clínicas?
3. ¿Por qué tres votos y por qué el testigo no puede estar en AMBA ni en Córdoba?
4. ¿Cómo se actualiza el SFU sin cortar una llamada? ¿Y la API?
5. ¿Qué RPO/RTO tiene cada plano y de dónde salen?
6. ¿Por qué JetStream secuencia la señalización y no basta NATS Core?
7. ¿Cuál es el costo real de la reserva y cómo se justifica?
8. ¿Qué hacés si Patroni no promueve? ¿Y si la copia remota tarda más de 24 h?
9. ¿Qué tráfico falta sumar para comprobar que el enlace de cada sitio
   alcanza con 200 llamadas, relays TURN y estudios concurrentes?
10. ¿Qué parte del atraso podría recuperar JetStream y cuál depende de
    republicar desde el outbox?
