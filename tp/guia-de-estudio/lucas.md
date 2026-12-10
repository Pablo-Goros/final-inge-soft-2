# Guía de estudio: Lucas (datos clínicos, integraciones, supuestos y riesgos)

Esta guía lista **qué tenés que saber** para defender tu bloque. No resume el
informe: te dice dónde mirar (`tp/latex/secciones/…`) y qué preguntas tenés que
poder contestar sin leer. Cada ítem es una casilla: marcala cuando puedas
explicarlo en voz alta, con las alternativas descartadas y el motivo.

Las otras tres guías están en esta carpeta: [pablo.md](pablo.md),
[mateo.md](mateo.md) y [manuel.md](manuel.md).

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
| Núcleo clínico: admisión y atención bajo demanda | `arquitectura.tex` |
| Núcleo clínico: historia clínica | `arquitectura.tex` |
| Núcleo clínico: registro de recetas (modelo de datos, estados, publicación) | `arquitectura.tex` §Registro y validación de recetas |
| Núcleo clínico: acceso y visualización de estudios | `arquitectura.tex` |
| Punto crítico: atención bajo demanda y reconexión | `puntos-criticos.tex` |
| Punto crítico: escrituras clínicas durante la caída de un sitio (cliente, idempotencia, modelo HC) | `puntos-criticos.tex` |
| Punto crítico: estudios durante la consulta | `puntos-criticos.tex` |
| Supuestos (todas las subsecciones, edición) | `supuestos.tex` |
| Riesgos, no riesgos y trade-offs (edición) | `riesgos-no-riesgos-y-trade-offs.tex` |
| Vista física: volúmenes de almacenamiento | `vista-fisica.tex` |

## 2. Admisión y atención bajo demanda

- [ ] **Modelo:** reservar, preparar y confirmar. Descartado: confirmar al médico
      y crear la sala después (médico asignado a una consulta que no puede
      empezar, paciente pierde el lugar). Descartado también asignar medios por
      pedido (consume capacidad antes de tener médico).
- [ ] Reserva temporal de 30 s: por qué no sin vencimiento y por qué no más
      corta (relays TURN tardan más). Confirma el evento *establecida* con
      intercambio cifrado en los dos sentidos.
- [ ] Identificadores de consulta, intento y sala; consultar el estado del
      intento antes de reintentar; respuesta tardía no confirma nada.
- [ ] **Cola:** PostgreSQL con `FOR UPDATE SKIP LOCKED` + `UPDATE` condicional
      (elegida) frente a Redis y JetStream como cola de trabajo; carga ≈ 0,3
      admisiones/s; índice parcial por antigüedad.
- [ ] **Avisos:** SSE desde `api-clinica` (`SseEmitter` / `EventSource`),
      reenvío por NATS entre instancias. Descartados: *polling*, WebSocket de la
      señalización. Latido cada ~20 s con token + DPoP que renueva una *cookie*
      de vida corta (`HttpOnly`, `Secure`, `SameSite=Strict`, ruta de avisos,
      1 min) porque `EventSource` no manda DPoP.
- [ ] **Vencimientos:** columna `vence_en` + barrido con `SKIP LOCKED`; reloj del
      primario con NTP. Descartados: temporizadores en memoria, Redis, KV de
      JetStream. Confirmar y vencer compiten sobre la misma fila.
- [ ] Estados: pedido (*En espera*, *Desconectado*, *Reservada*, *Cerrada* con
      causa) y consulta (*Confirmada*, *En pausa*, *Cerrada*, *Cerrada por falta
      de conexión*).
- [ ] Reconexión: 30 s sin medios → pausa; 5 min desde la hora de interrupción
      que informa el evento de medios; evento *reconectada*.
- [ ] Saturación: 15 min sin capacidad → cierre con causa y aviso. Margen
      agotado: el pedido espera y no se reofrece.
- [ ] Distinguir el 99,95 % desde la reserva y el 99 % propuesto desde el
      primer intento. El segundo incluye a quienes nunca llegan a una
      reserva y las sondas externas detectan cortes completos del ingreso.
- [ ] **Punto crítico:** repasar los ensayos (50 médicos
      sobre 250 pedidos; evento tardío; orquestador muerto; cortes a 1:50/2:10 y
      4:50/5:10; sala movida durante pausa; base sin quórum 2 min; primario
      muerto; saturación 16 min; *cookie* rechazada por las API clínicas).
- [ ] Admisión con sitio caído: `synchronous_commit = local`, posible
      pérdida de transiciones sin replicar y promoción ≤ 60 s como supuesto.
      El evento `establecida` solo confirma con reserva vigente y mismo
      intento. Si falta la reserva y la confirmación, se cierra la sala
      huérfana, se revocan sus permisos y se libera al médico. Se conserva
      el pedido si sobrevivió. Si se perdió, el paciente pide otra vez.

## 3. Historia clínica

- [ ] **Alcance:** A0, A1, A2 y **A3 híbrida (elegida)**: lo propio nunca
      depende de nadie, el bus llega por una integración estándar y nunca
      bloquea, el paciente completa lo que falta.
- [ ] **Motor:** M1 PostgreSQL solo inserción con FHIR en `jsonb` (elegida) vs M2
      HAPI FHIR JPA, M3 MongoDB (SSPL), M4 *event sourcing*.
- [ ] **Firma de cierre:** digital (no electrónica), en el mismo lote que las
      recetas; si el certificador falla, «pendiente de firma» y alerta a 24 h.
- [ ] Requisitos de custodia: integridad, autenticidad e inalterabilidad,
      guarda mínima de 10 años desde la última actuación y entrega de copia
      autenticada a pedido del paciente. Separar el consentimiento
      asistencial de la autorización para el intercambio con la Red Nacional.
- [ ] Carga: ≈ 0,3/s resumen, ≈ 7/s relecturas, ≈ 2/s (≤ 3,5/s) observaciones;
      3,5 GB/año; p95 < 150 ms y < 100 ms (objetivos a medir).
- [ ] Orden de carga mientras espera: lo guardado → bus (IPS, asíncrono, con
      consentimiento) → lo que sube el paciente. Procedencia visible.
- [ ] Caché `hc_externa` (24 h, no se copia lo del bus), aportes del paciente
      («no verificado», rechazables con motivo), perfil declarado versionado.
- [ ] Modelo: `hc.entrada` (UUIDv7, FHIR R4, hash, clave de idempotencia,
      `reemplaza_a`, diferida), `hc.aporte_paciente`, `hc.perfil_declarado`.
- [ ] Confirmación: COMMIT en primario + réplica síncrona del otro sitio;
      lecturas al primario; inmutabilidad con rol `INSERT/SELECT` + *trigger*;
      retención con particionado mensual y purga con doble control; `pgaudit`,
      LUKS, pgBackRest; descartado cifrar por columna con OpenBao; RLS por
      paciente como segunda barrera.
- [ ] Observación en edición: cifrada en el dispositivo; sin autoguardado en
      servidor. Observación diferida: 24 h con permiso limitado.
- [ ] **Aporte a la red como dominio:** federar al paciente (buscar antes de
      crear), exponer IPS como `DocumentReference` y `Binary`, solo lo
      registrado por el médico y autorizado, auditoría de cada entrega.
- [ ] **Conector FHIR aislado:** rol que solo lee la vista de exportación y
      escribe la caché; HAPI FHIR + `hapi-fhir-validation` + AR Core 0.5.0;
      OAuth2 *client credentials* con JWT; autenticación del bus aún sin
      documentar (JWKS, introspección o mTLS).
- [ ] Repasar caída del bus, acuse perdido en la federación y acceso
      ante una réplica en solo lectura.
- [ ] Riesgos asociados: cobertura de la Red Nacional (c entre 15 y 40 %),
      inscripción pendiente y alteración antes del sellado de auditoría.

## 4. Registro de recetas (la parte de datos)

- [ ] Carga: escenario de diseño con 60 % de consultas con receta
      (≈ 12/min, ≈ 0,2/s en el pico) y sensibilidad con 12 %. Son supuestos
      de dimensionamiento.
- [ ] Tablas `recetas` y `receta_documentos` (CUIR única, estado, CUIL, hash del
      DNI, jurisdicción, versión de política, tipo de firma, vencimiento; varios
      hashes por receta por ampliación B-LT → B-LTA). No hay tabla de dispensas.
- [ ] El registro empieza con la emisión: *emitida*, *anulada* y *vencida*.
      *Vencida sin emitir* y *Firma en verificación* pertenecen al trámite
      de firma, antes de incorporar la receta al registro de emitidas.
- [ ] Publicación al repositorio y datos para el índice nacional vía outbox,
      reintentos con la misma CUIR e identificador de transacción.
- [ ] Qué guarda `api-clinica` y qué hace el portal (lo defiende Manuel).
- [ ] Riesgo «integración de receta no permite completar el registro» (Alta/Alto).

## 5. Acceso y visualización de estudios

- [ ] Alcance: **no es un PACS**; custodia 10 años solo lo aportado y no
      rechazado; lo del bus no se copia; aportes del paciente no se comparten
      por el bus.
- [ ] Carga: ≈ 60 visores, 150 MB promedio, ≈ 0,6 Gbps sin precarga, 31,5 TB/año
      (630 TB a 10 años con dos copias, escenario conservador), 75 subidas a la
      vez de hasta 1 GB, f ≈ 100 % imágenes y ≈ 88 % informes.
- [ ] **Origen:** O1 PACS propio, O2 federación en vivo, O3 federación con
      copia (queda como evolución), **O4 bus primero y subida del paciente**.
- [ ] **Entrega:** E1 OHIF + DICOMweb estático (HTJ2K) con precarga (elegida) vs
      E2 *render* en servidor vs E3 visor como pista de video por el SFU.
- [ ] **Almacenamiento:** Ceph RGW (S3 + Object Lock) compartido con auditoría
      y respaldos. MinIO comunitario está archivado, Garage no cubre las
      operaciones requeridas y SeaweedFS queda como alternativa con modo
      de retención *compliance*. La copia en dos
      sitios la hace la plataforma porque la replicación de Ceph es asíncrona.
- [ ] **Espera de subidas:** *bucket* de tránsito en Ceph (sin réplica, borrado
      automático) vs Redis (memoria, tope 512 MB). Subida reanudable con **tus**.
- [ ] **Ingesta:** Orthanc (índice en PostgreSQL propio, solo puerta de entrada)
      vs dcm4chee-arc (PACS completo con perfiles IHE y auditoría ATNA, sobre
      WildFly + LDAP; su auditoría duplicaría la del núcleo). Licencias:
      Orthanc GPLv3, plugin PostgreSQL AGPLv3.
- [ ] Visor: OHIF (MIT) con Cornerstone3D (MIT), CSP estricta, caché solo en
      memoria con `no-store`, sin botón de exportar (control de interfaz, no de
      seguridad), solo recibe lo que produjo el codificador propio.
- [ ] Cifrado en reposo de los objetos aceptados y claves en OpenBao.
      Queda por definir el mecanismo de cifrado de los *buckets* de Ceph.
- [ ] **Autorización de cada lectura:** firma HMAC por serie (5 min) verificada
      por nginx + njs sin llamar a nadie, lista de consultas cerradas por NATS,
      mTLS a Ceph. Descartadas: URL prefirmadas de Ceph (exponen el
      almacenamiento y no se revocan).
- [ ] Cuarentena en *sandbox* sin red (bubblewrap, seccomp), DCMTK, preámbulo
      en cero, listas blancas, rasterizado de PDF/imagen,
      ClamAV, OpenJPH; DNI que no coincide → aviso y decide el médico.
- [ ] Zonas: arquitectura e inventario ubican `ingesta-estudios` y
      `frente-estudios` en aplicaciones, detrás del ingreso. Orthanc y
      Ceph quedan sin ruta desde Internet, en datos.
- [ ] Prioridad del video: presupuesto cada 2 s atado a la escalera,
      *token bucket* en el visor, `limit_rate` de respaldo; subida del paciente
      pausada si baja el video. Tabla de presupuesto por nivel (la defendés con
      Mateo).
- [ ] **Punto crítico (estudios durante la consulta):** el servidor prepara
      los derivados durante la espera y la reserva. El visor carga solo
      recursos estáticos antes de confirmar. Después, la API autoriza con
      OPA y audita la apertura por serie. Al cerrar, 403 en ≤ 1 s y caché borrada.
- [ ] Objetivos de imágenes: primera imagen útil de una serie preparada en el
      servidor p95 ≤ 2 s desde la apertura, con consulta confirmada y nivel 0,
      radiografía sin precarga p95 ≤ 5 s y serie de 150 MB en 20 Mbps
      p95 ≤ 60 s. Son objetivos a medir.

## 6. Escrituras clínicas (tu parte del punto crítico)

- [ ] Tres momentos: *pendiente* en bandeja cifrada con clave de idempotencia →
      inserción atómica con auditoría y outbox → *confirmada* con COMMIT en los
      dos sitios.
- [ ] Respuesta perdida antes y después del COMMIT (`UNIQUE` devuelve la entrada
      existente).
- [ ] Caída prolongada: 24 h desde el cierre para que el médico envíe la
      observación diferida. Si vence, la bandeja avisa, el borrador sigue
      cifrado hasta descartarlo y el seguimiento se registra en otra atención.
- [ ] Modelo HC (diagrama de clases), eventos `entrada.confirmada` sin datos
      clínicos (7 días).
- [ ] Recuperación (PITR): el punto restaurable está a ≤ 1 min del
      incidente como supuesto. La conciliación también alcanza las entradas
      que se confirmaron entre el incidente y la detección, hasta 24 h.
      JetStream conserva identificadores para avisar a los médicos.
- [ ] Mecanismo de réplica y promoción: lo defiende Pablo.

## 7. Supuestos, riesgos y trade-offs (los editás)

- [ ] Supuestos de carga (cola y recetas 60 %/12 %), integraciones
      ($f$, acceso a la red), operación (particionado mensual) y los
      parámetros pendientes de verificar por bloque.
- [ ] Riesgos: los cuatro bloques, qué cambia la probabilidad o el impacto y
      qué control corresponde. Los riesgos críticos condicionan el alta.
- [ ] No riesgos y condiciones: nodo de señalización, orquestador/etcd, confidencialidad,
      capacidad con un núcleo, escrituras confirmadas, reintento, Red Nacional,
      descarga de estudios, certificador, URL filtrada.
- [ ] Defender los trade-offs clínicos: disponibilidad de lectura frente a
      custodia, retención propia frente a dependencia del bus, descarga
      local frente a cómputo remoto y cierre con receta pendiente.

## 8. Atributos que liderás
- [ ] Confiabilidad, Interoperabilidad, Usabilidad.
- [ ] Cómo cada uno se comprueba (observación pendiente vs confirmada, 90 % de
      tareas sin ayuda, IPS conforme al perfil, un solo vínculo federado).

## 9. Volúmenes de almacenamiento (vista física)
- [ ] Estudios 31,5 TB/año y 315 TB por sitio en diez años (630 TB en dos copias);
      tránsito 75 GB; asientos HC 3,5 GB/año; recetas
      0,42–0,84 TB/año; auditoría 17,5 GB/año; medios 210 TB/año de tránsito.
- [ ] Qué falta sumar antes de contratar discos (derivados, índices, WAL,
      respaldos, redundancia de Ceph).

## 10. Preguntas que te van a hacer
1. ¿Cómo asegurás que dos médicos no tomen el mismo pedido?
2. ¿Qué pasa con el lugar en la cola si se corta el paciente? ¿Y con la consulta?
3. ¿Por qué PostgreSQL y no Redis para la cola? ¿Y SSE y no WebSocket?
4. ¿Qué pasa si el médico escribe una observación y se cae un sitio?
5. ¿Por qué historia híbrida y no federada pura o propia completa?
6. ¿Cómo se evita que abrir una tomografía degrade el video?
7. ¿Cómo evitás que un estudio malicioso llegue a la historia o al médico?
8. ¿Qué pasa si la Red Nacional no responde o no tiene nada?
9. ¿Qué hacés si después de promover se perdió tanto la reserva como el evento
   que acreditaba el inicio de la llamada?
10. ¿Qué puede preparar el servidor antes de que el médico tenga permiso de
    leer un estudio?
