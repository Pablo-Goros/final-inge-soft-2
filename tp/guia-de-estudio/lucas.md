# Guía de estudio: Lucas (datos clínicos, integraciones, supuestos y riesgos)

Esta guía lista **qué tenés que saber** para defender tu bloque. No resume el
informe: te dice dónde mirar (`tp/latex/secciones/…`) y qué preguntas tenés que
poder contestar sin leer. Cada ítem es una casilla: marcala cuando puedas
explicarlo en voz alta, con las alternativas descartadas y el motivo.

Las otras tres guías están en esta carpeta: [pablo.md](pablo.md),
[mateo.md](mateo.md) y [manuel.md](manuel.md).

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
| Núcleo clínico: admisión y atención bajo demanda | `arquitectura.tex` |
| Núcleo clínico: historia clínica | `arquitectura.tex` |
| Núcleo clínico: registro de recetas (modelo de datos, estados, publicación) | `arquitectura.tex` §Recetas |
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
- [ ] Debilidades (9) y atributos (Disponibilidad, Tolerancia a fallas,
      Escalabilidad).
- [ ] **Punto crítico:** las 11 filas de fallas y las 12 pruebas (50 médicos
      sobre 250 pedidos; evento tardío; orquestador muerto; cortes a 1:50/2:10 y
      4:50/5:10; sala movida durante pausa; base sin quórum 2 min; primario
      muerto; saturación 16 min; *cookie* rechazada por las API clínicas).
- [ ] Admisión con sitio caído: `synchronous_commit = local`, RPO de segundos de
      cola, promoción ≤ 60 s. Justificación de por qué no exigir copia remota.

## 3. Historia clínica

- [ ] **Alcance:** A0, A1, A2 y **A3 híbrida (elegida)**: lo propio nunca
      depende de nadie, el bus llega por una integración estándar y nunca
      bloquea, el paciente completa lo que falta.
- [ ] **Motor:** M1 PostgreSQL solo inserción con FHIR en `jsonb` (elegida) vs M2
      HAPI FHIR JPA, M3 MongoDB (SSPL), M4 *event sourcing*.
- [ ] **Firma de cierre:** digital (no electrónica), en el mismo lote que las
      recetas; si el certificador falla, «pendiente de firma» y alerta a 24 h.
- [ ] Requisitos: Ley 26.529 (integridad, autenticidad, inalterabilidad, 10 años
      desde la última actuación), Ley 25.326, Ley 27.706 y Dto. 393/2023.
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
- [ ] Tabla de 9 fallas, 9 pruebas de verificación y los atributos.
- [ ] Riesgos asociados: cobertura de la Red Nacional (c entre 15 y 40 %),
      superusuario en la ventana de 60 s, inscripción pendiente.

## 4. Registro de recetas (la parte de datos)

- [ ] Carga: 60 % de consultas con receta ≈ 12/min ≈ 0,2/s (escenario de 12 %).
- [ ] Tablas `recetas` y `receta_documentos` (CUIR única, estado, CUIL, hash del
      DNI, jurisdicción, versión de política, tipo de firma, vencimiento; varios
      hashes por receta por ampliación B-T → B-LT). No hay tabla de dispensas.
- [ ] Estados *emitida*, *anulada*, *vencida* (y *Vencida sin emitir*/*Firma en
      verificación* de la contingencia).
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
- [ ] **Almacenamiento:** Ceph RGW (S3 + Object Lock). Descartados: MinIO
      (comunitaria archivada el 25/4/2026), SeaweedFS, Garage. La copia en dos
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
- [ ] Cifrado en reposo de los *buckets* de Ceph con claves en OpenBao
      (pendiente de definir; lo coordinás con Manuel).
- [ ] **Autorización de cada lectura:** firma HMAC por serie (5 min) verificada
      por nginx + njs sin llamar a nadie, lista de consultas cerradas por NATS,
      mTLS a Ceph. Descartadas: URL prefirmadas de Ceph (exponen el
      almacenamiento y no se revocan).
- [ ] Cuarentena en *sandbox* sin red (bubblewrap, seccomp), DCMTK, preámbulo
      en cero (CVE-2019-11687), listas blancas, rasterizado de PDF/imagen,
      ClamAV, OpenJPH; DNI que no coincide → aviso y decide el médico.
- [ ] Zonas: `ingesta-estudios` y `frente-estudios` en la DMZ; Orthanc y Ceph
      sin ruta desde Internet; *buckets* `transito` y `estudios`.
- [ ] Prioridad del video: presupuesto cada 2 s atado a la escalera,
      *token bucket* en el visor, `limit_rate` de respaldo; subida del paciente
      pausada si baja el video. Tabla de presupuesto por nivel (la defendés con
      Mateo).
- [ ] **Punto crítico (estudios durante la consulta):** precarga desde la
      reserva, cierre (403 en ≤ 1 s, caché borrada), 12 fallas y 10 pruebas.
- [ ] Debilidades (7) y verificación (10), atributos.

## 6. Escrituras clínicas (tu parte del punto crítico)

- [ ] Tres momentos: *pendiente* en bandeja cifrada con clave de idempotencia →
      inserción atómica con auditoría y outbox → *confirmada* con COMMIT en los
      dos sitios.
- [ ] Respuesta perdida antes y después del COMMIT (`UNIQUE` devuelve la entrada
      existente).
- [ ] Caída prolongada: 24 h de máximo tolerable, observación diferida, qué
      ocurre después del plazo.
- [ ] Modelo HC (diagrama de clases), eventos `entrada.confirmada` sin datos
      clínicos (7 días).
- [ ] Recuperación (PITR) y conciliación: cómo se informa al médico lo que falta.
- [ ] Mecanismo de réplica y promoción: lo defiende Pablo.

## 7. Supuestos, riesgos y trade-offs (los editás)

- [ ] Supuestos de carga (cola con Little, recetas 60 %/12 %), integraciones
      ($f$, acceso a la red), operación (particionado mensual) y la tabla de
      parámetros pendientes completa (≈ 25 filas) con a quién pertenece cada una.
- [ ] Riesgos: los 4 bloques y la matriz probabilidad × impacto (baja/media/alta
      → baja/media/alta/crítica); los de datos clínicos son 8.
- [ ] No riesgos (10): nodo de señalización, orquestador/etcd, confidencialidad,
      capacidad con un núcleo, escrituras confirmadas, reintento, Red Nacional,
      descarga de estudios, certificador, URL filtrada.
- [ ] Trade-offs (12): conocelos todos y quién es dueño de cada uno.
- [ ] Recibir de los otros 3 a 5 supuestos y riesgos por bloque y unificarlos.

## 8. Atributos que lideras
- [ ] Confiabilidad, Interoperabilidad, Usabilidad.
- [ ] Cómo cada uno se comprueba (observación pendiente vs confirmada, 90 % de
      tareas sin ayuda, IPS conforme al perfil, un solo vínculo federado).

## 9. Volúmenes de almacenamiento (vista física)
- [ ] Estudios 31,5 TB/año; tránsito 75 GB; asientos HC 3,5 GB/año; recetas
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
