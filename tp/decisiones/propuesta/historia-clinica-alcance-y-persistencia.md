# Historia clínica: alcance y persistencia

## Contexto

La consigna pide que, durante la videollamada, el médico acceda a la
historia clínica (HC) y registre observaciones "sin interrumpir la
transmisión". También exige "operación continua ininterrumpida ante
cualquier eventualidad" (PR-001, p. 2). Corresponde a la funcionalidad 2
definida por el equipo. Esta decisión fija qué HC custodia la plataforma, de
dónde salen los antecedentes, en qué motor se guarda y cómo se comporta ante
fallas.

La atención es **bajo demanda**: el paciente espera en una cola por orden de
llegada y lo atiende el primer médico disponible
([requisitos de producto](../../requisitos-de-producto.md)). El médico no
conoce al paciente y no hay una "próxima consulta" asegurada: todo lo que
haya que revisar se revisa en la misma consulta. La espera típica es de 2 a
15 minutos ([referencias de carga](../../referencias-de-carga.md)), y esa
ventana es la que hay para reunir los antecedentes.

### Requisitos y restricciones

- **Ley 26.529 (conocimiento general, a verificar):**
  - Art. 13: la HC informatizada debe asegurar "integridad, autenticidad,
    inalterabilidad, perdurabilidad y recuperabilidad".
  - Art. 18: el depositario la conserva 10 años como mínimo.
  - Arts. 2 y 19: confidencialidad y acceso del paciente.
- **Ley 27.706:** crea el programa federal de HC interoperable. Su
  reglamentación, el Dto. 393/2023, obliga a inscribir los sistemas de HC
  electrónica en el Registro de Dominios de Interoperabilidad en Salud
  ([Dto. 393/2023](https://www.argentina.gob.ar/normativa/nacional/decreto-393-2023-387475/texto)).
- **Red Nacional de Salud Digital:** la Res. SGS 115/2019 crea la red, el
  bus de interoperabilidad, la federación de pacientes y el Registro de
  Dominios ([Res. 115/2019](https://www.argentina.gob.ar/normativa/nacional/319286/texto)).
  La Res. 680/2018 aprueba los estándares (HL7 FHIR, SNOMED CT). El
  federador vincula el identificador local de cada dominio con el
  paciente, usando el DNI de RENAPER. El bus indexa y localiza documentos,
  pero no los almacena: cada dominio los conserva y los entrega a pedido
  ([etapas de la red](https://www.argentina.gob.ar/salud/digital/red/etapas)).
  La guía nacional AR Core (0.5.0, una versión de integración continua de
  2021) perfila el resumen del paciente (IPS), pero no informes de estudios
  ni imágenes ([guía AR Core](https://guias.hl7.org.ar/site/index.html)).
  Existe un entorno de pruebas del Ministerio
  ([sandbox](https://guias.hl7.org.ar/site/sandbox.html)).
- **Ley 25.326:** los datos de salud son sensibles y rige la minimización
  (art. 4). Los establecimientos y profesionales de salud pueden tratar los
  datos de sus pacientes (arts. 5.2.d y 8), así que el consentimiento para
  consultar el bus es una decisión de diseño, no una exigencia legal. Los
  datos no salen del país ([plataforma](plataforma-de-infraestructura.md)).
- **Solo IaaS (PR-001, p. 1):** todo es open source sobre VMs propias.
- **PR-005:** la cátedra criticó: "El informe no describe el por qué debe
  usar una base de datos de documentos como MongoDb". Por eso el motor se
  elige a partir de las operaciones reales del caso (EXT-001, «Bases No
  Relacionales»; wiki
  [selección de persistencia](../../../wiki/temas/seleccion-de-persistencia.md)).

### Decisiones de las que depende (no se re-debaten)

- [Descomposición](descomposicion-del-sistema.md): núcleo Spring Modulith y
  un clúster PostgreSQL con esquemas y roles por módulo. NATS con
  *claim-check* y outbox.
- [Despliegue geográfico](despliegue-geografico-y-continuidad.md): la
  confirmación clínica exige persistencia en ambos sitios. Sin copia
  remota, las escrituras quedan pendientes. La política de lecturas
  degradadas y su auditoría se desarrolla en esta propuesta.
- [Identidad](identidad-y-control-de-acceso.md): token de consulta con DPoP
  y OPA en proceso. La auditoría va en la misma transacción que la
  operación, con sellado Merkle cada 60 s y fallo cerrado. Descartó el
  *event sourcing* como auditoría (U5).
- [Conectividad limitada](adaptacion-a-conectividad-limitada.md): bandeja de
  salida cifrada e idempotente, `UNIQUE (consulta_id, idempotency_key)` y
  marca "registrada en forma diferida".
- [Custodia de claves](custodia-de-claves-y-firma-de-recetas.md): puerto
  `signDigest` hacia los certificadores de la firma del médico y lote
  visible de firma de recetas.
- [Acceso y visualización de estudios](acceso-y-visualizacion-de-estudios.md):
  comparte con esta decisión la subida del paciente en dos etapas y el
  rechazo por parte del médico.

### Carga (200 salas simultáneas en el pico)

Se usa la carga acordada: 700.000 consultas por año, 10 minutos de duración
media y un pico de 200 salas
([requisitos de producto](../../requisitos-de-producto.md)).

| Operación | Tasa en pico | Forma |
|---|---|---|
| Resumen de la HC al admitir | 200 / 600 s ≈ 0,3/s | Lectura por `paciente_id`: últimas N entradas, perfil declarado y aportes aceptados |
| Relectura durante la consulta (~20 por consulta, supuesto) | ≈ 7/s, cada una con su `INSERT` de auditoría | Lectura por índice |
| Observación confirmada (5 por consulta en promedio, supuesto; ≤ 1/min) | ≈ 2/s en promedio, ≤ ~3,5/s en el peor caso | Solo `INSERT` |
| Consulta al bus y federación del paciente | ≈ 0,3/s, asíncronas | Una consulta al admitir |
| Pedidos de IPS del bus a la plataforma | Sin estimar | El IPS se genera a pedido |
| Volumen de la base | 700.000 × 5 entradas × ~1 KB ≈ 3,5 GB/año; ~35 GB en 10 años (supuesto) | Los archivos van fuera de la base (Ceph RGW) |

Son unas 10 transacciones cortas por segundo, tres órdenes de magnitud por
debajo de lo que sostiene un primario PostgreSQL (conocimiento general). La
carga **no** justifica otro motor ni escalar las escrituras (EXT-001,
«Escalamiento de Bases Relacionales»). Lo que domina es la integridad, la
transacción conjunta con la auditoría y el RPO 0. Como cada lectura inserta
su auditoría, en operación normal las lecturas van al primario.

## Alternativas

### Alcance

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **A0. Solo lo producido en la plataforma** | No depende de nadie | En la atención bajo demanda el médico no conoce al paciente: sin antecedentes externos ve solo lo que pasó en la plataforma, que en la primera consulta es nada |
| **A1. HC propia completa** (la plataforma como única HC del paciente) | No depende de terceros | La plataforma sería depositaria de toda la HC aunque solo atiende teleconsultas. Duplica la HC de los efectores, va contra la interoperabilidad de la Ley 27.706 y concentra datos sensibles sin necesidad (Ley 25.326, art. 4) |
| **A2. Federada pura por FHIR** (leer y escribir en la HC del efector) | Mínima custodia | Lectura y escritura atadas a sistemas externos de disponibilidad desconocida, en el camino de la consulta: viola la continuidad. Nadie es depositario de lo producido si el efector lo rechaza |
| **A3. Híbrida: lo propio, más el bus nacional, más lo que aporta el paciente** | Lo producido tiene RPO 0 y no depende de nadie; lo externo llega por **una sola integración** con un estándar nacional y nunca bloquea; la carga del paciente cubre lo que el bus no tiene | Hay que mantener un conector y un mapeo FHIR, y tratar lo aportado por el paciente como no verificado |

### Motor

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **M1. PostgreSQL (esquema `hc` del clúster existente), *append-only*, cuerpo FHIR en `jsonb`** | La entrada, la auditoría y la idempotencia van en una sola transacción. Hereda el RPO 0, pgBackRest, el Merkle y los roles. `jsonb` da la flexibilidad de documento. Admite restricciones, `UNIQUE`, RLS y *triggers* | El mapeo a FHIR es propio. El *append-only* depende de roles y *triggers*: un superusuario podría saltearlo (lo detecta el Merkle) |
| **M2. HAPI FHIR JPA Server sobre PostgreSQL** | FHIR nativo, `_history`, búsqueda estándar y validación. Apache 2.0 | Es otro proceso JVM con sus propias transacciones: la auditoría deja de ir en la misma transacción (rompe identidad). Expone `DELETE` y `$expunge`, que hay que deshabilitar y probar. Mucha superficie para los pocos recursos que se usan |
| **M3. MongoDB** | Esquema flexible por documento; `w:majority` | Ver más abajo |
| **M4. *Event sourcing* puro con proyecciones** | Inmutabilidad e historia inherentes | Proyecciones eventualmente consistentes: el médico podría no ver lo que acaba de escribir. Hay que versionar eventos durante 10 años o más. Desproporcionado: el beneficio legal (corregir agregando) se logra con M1 |

**Por qué no MongoDB (respuesta a PR-005).** Ninguna operación del caso
necesita una base de documentos. Las operaciones son lecturas por
`paciente_id` e inserciones, y la flexibilidad del cuerpo ya la da `jsonb`.
En cambio, MongoDB:

- es un segundo motor replicado entre sitios, con su propio quórum,
  *failover*, respaldo, cifrado y simulacro;
- no puede compartir transacción con la auditoría ni con la idempotencia;
- en la edición Community, se publica bajo SSPL, que no es una licencia OSI
  (conocimiento general, a verificar).

### Firma de cierre

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **F1. Firma digital (Ley 25.506)** | Presunción de autoría e integridad (arts. 7 y 8). El médico ya tiene certificado por las recetas | Depende del certificador |
| **F2. Firma electrónica** | No depende de un certificador | Ante un conflicto hay que probar su validez (art. 5). Para un registro que se conserva 10 años y puede llegar a un juicio, pesa |

## Elección

**A3 + M1, con firma digital de cierre (F1).** El debate llegó a A3 + M1 (R
priorizó el rendimiento y la operación; S, la seguridad y el cumplimiento),
y el responsable del bloque precisó el origen de los antecedentes, la carga
del paciente y la firma.

1. **Orden de carga de los antecedentes, mientras el paciente espera en la
   cola:**
   1. **Lo guardado:** las entradas de consultas anteriores, el perfil
      declarado y lo que el paciente subió y no fue rechazado.
   2. **El bus:** la plataforma federa al paciente con su DNI y su
      identificador local, consulta en qué dominios tiene documentos y pide
      a cada uno su resumen (IPS: alergias, medicación, problemas e
      inmunizaciones). Es asíncrono y nunca hay una llamada síncrona a
      terceros durante la consulta
      ([consulta de IPS](https://guias.hl7.org.ar/site/consultaips.html)).
   3. **La carga del paciente, como respaldo:** se le muestra lo encontrado
      y sube solo lo que falta (o todo, si el bus no respondió).
2. **Antecedentes del bus (ganó S, con la precarga de R).** Se guardan en una
   caché efímera `hc_externa` que se borra al vencer un pedido sin atender
   o al cumplirse 24 h desde el cierre de la consulta.
   La auditoría guarda URL, `versionId` y SHA-256 de lo visto, no una copia:
   el depositario es la institución de origen y guardar la copia iría contra
   la minimización (Ley 25.326). Las 24 h alcanzan para completar el cierre,
   incluida una firma pendiente.
3. **Lo que aporta el paciente:**
   - **Documentos** (epicrisis, informes, resúmenes de alta, recetas
     anteriores) en PDF o imagen, con la misma cuarentena y la misma subida
     en dos etapas que los estudios.
   - **Perfil declarado** (alergias, medicación actual, enfermedades
     crónicas, cirugías previas) como campos estructurados, versionado. Se le
     pide confirmarlo en cada consulta.
   - Todo queda marcado **"aportado por el paciente, no verificado"**. El
     médico ve la procedencia de cada antecedente: "Red Nacional",
     "aportado por el paciente" o "registrado en la plataforma".
   - **El médico puede rechazar** un aporte, con motivo obligatorio. Lo
     rechazado no entra en la HC: se descarta y solo queda la auditoría
     (quién, cuándo, motivo y hash). No contradice el *append-only*, porque
     nunca fue parte del acto médico.
   - **Se guarda lo que llegó a la consulta y el médico pudo revisar,** 10
     años. Lo que no terminó de subir al cierre no se guarda. Si la consulta
     no ocurrió (abandono de la cola), lo subido se borra a las 24 h.
4. **Consentimiento.** El paciente autoriza expresamente la consulta al bus.
   La Ley 25.326 no lo exige a un efector de salud, pero se pide por
   minimización y transparencia. Sin autorización no se consulta: se usa
   solo lo guardado y lo que suba a mano. Además, la red aplica la
   denegación que el paciente haya registrado en Mi Argentina
   ([consentimiento](https://guias.hl7.org.ar/site/consent.html)).
5. **Firma digital de cierre en el lote de las recetas.** El médico firma
   por `signDigest` el *digest* de las entradas de la consulta. El *digest*
   entra en el mismo lote visible que las recetas, así que en el ~60 % de las
   consultas con receta no hay aprobación extra; sin receta, es una sola
   aprobación al cerrar. La firma es asíncrona y no bloquea: si el
   certificador falla, la consulta queda "pendiente de firma".
6. **Aporte a la red.** El bus no recibe documentos: los pide. La
   plataforma, inscrita como dominio, genera a pedido el IPS del paciente
   con el contenido registrado por el médico y autorizado para el
   intercambio, según el [aporte como dominio](#aporte-a-la-red-como-dominio).
7. **Lecturas sin quórum (ganó R).** Se lee de la réplica local. La
   auditoría se escribe en JetStream R=3 del sitio sobreviviente y se
   confirma por quórum local **antes** de devolver el dato. Al recuperar
   la escritura de la base clínica, se vuelca a la tabla y entra en el
   siguiente sello Merkle. La interfaz muestra hasta cuándo está actualizada
   la copia. [Regla de lectura degradada](identidad-y-control-de-acceso.md#lectura-degradada-del-historial).
8. **RLS por `paciente_id` (S)** como segunda barrera después de OPA, y
   **hash del contenido en la auditoría (S)**, para que el Merkle selle
   también la HC.
9. **Borrador (R).** Vive cifrado en el cliente, sin autoguardado en el
   servidor, igual que la bandeja de conectividad. El autoguardado
   multiplicaría las escrituras sin valor clínico.
10. **Descartes.** MongoDB, por los argumentos de ambos. El cifrado por
    columna con claves en OpenBao: pondría a OpenBao (que puede faltar 30
    min) en el camino de cada lectura. Contra el DBA ya cubren `pgaudit` y el
    Merkle.

### Seguimiento de observaciones vencidas

Al cumplirse las 24 h desde el cierre, la bandeja muestra como vencida la
observación que consta como no incorporada al historial.
El borrador permanece cifrado en su dispositivo hasta el descarte
explícito. Si corresponde dar seguimiento, se usa el flujo habitual de
atención. Durante una nueva consulta confirmada, el profesional registra
lo que corresponda como una entrada nueva, con su autor y fecha reales.
El registro de la consulta original permanece cerrado.
[Permisos posteriores al cierre](identidad-y-control-de-acceso.md#permisos-posteriores-al-cierre).

Cerrar el pendiente con el aviso basta si el médico decide que no hace
falta seguimiento. Una entrada tardía en la consulta original conservaría
el contexto en el mismo episodio y exigiría un permiso de escritura fuera
del plazo. Se elige el seguimiento mediante una nueva consulta para
mantener la autorización clínica en el flujo habitual.

### Aporte a la red como dominio

La red no almacena documentos clínicos. Cada dominio conserva los suyos y
los entrega cuando el bus los pide; el bus solo indexa y localiza
([etapas de la red](https://www.argentina.gob.ar/salud/digital/red/etapas) ·
[operaciones del dominio](https://guias.hl7.org.ar/site/consultaipsdom.html)).

1. **Inscripción.** La plataforma se inscribe en el Registro de Dominios
   (Res. 115/2019, Dto. 393/2023) y designa responsables de seguridad y
   privacidad. Los administradores del federador registran la aplicación,
   que se autentica con OAuth2 *client credentials* y un JWT firmado con su
   clave, con *scopes* de lectura y tokens de corta duración.
2. **Federación.** Al confirmarse una consulta, el conector federa al
   paciente con su identificador local y el DNI. Es una operación
   idempotente: si el paciente ya estaba federado, se conserva el vínculo.
   El trabajo pendiente se guarda en el outbox de PostgreSQL para
   reintentarlo si el bus no responde.
3. **Entrega a pedido.** El conector expone un servidor FHIR en la DMZ.
   Cuando el bus lo consulta con un token válido, genera el IPS del
   paciente a partir de la vista de exportación y lo devuelve como
   `DocumentReference` y `Binary`. Solo incluye lo que registró el médico y
   está autorizado para el intercambio, nunca los aportes del paciente.
4. **Pruebas.** Antes de habilitar el intercambio se prueba contra el
   [entorno de pruebas](https://guias.hl7.org.ar/site/sandbox.html) del
   Ministerio.

Como el bus pide los datos, el cierre de la consulta no depende de su
disponibilidad y no hay publicaciones que reintentar. Lo que sí se exige
es un servidor accesible desde la red con autenticación del bus, que suma
una entrada a la DMZ. Falta confirmar si un dominio puede leer IPS de
otros sin aportar los suyos y si existe una guía nacional más reciente
(IPS ar 0.1.0, 2026).

### Modelo

- **`hc.entrada`** (lo que registra el médico):
  - Columnas: `id` UUIDv7, `paciente_id`, `consulta_id`, `profesional_id`,
    `tipo` (recurso FHIR R4: `Observation`, `Condition`,
    `ClinicalImpression`…) y `cuerpo jsonb`, validado en proceso con
    `hapi-fhir-validation`.
  - Además: `hash_contenido`, `hora_autoria`, `hora_recepcion`, `diferida`,
    `canal` (`teleconsulta_ip`), `idempotency_key` y
    `reemplaza_a`.
- **`hc.aporte_paciente`:** `id`, `paciente_id`, `consulta_id`, tipo
  (documento o estudio), estado (`en_transito`, `aceptado`, `rechazado`),
  clave del objeto en Ceph RGW, SHA-256, y para el rechazo, `rechazado_por`,
  motivo y hora. El archivo rechazado se borra; la fila queda como
  auditoría.
- **`hc.perfil_declarado`:** una versión por cambio, con fecha. La vigente
  es la última.
- **Inmutabilidad:** el rol del módulo solo tiene `INSERT` y `SELECT` sobre
  `hc.entrada`, y un *trigger* rechaza `UPDATE` y `DELETE`. Una corrección es
  una fila nueva con `reemplaza_a` y un motivo obligatorio; la original queda
  visible como corregida. La versión vigente es una vista.
- **Acceso:** índice `(paciente_id, hora_recepcion DESC)`, de modo que el
  resumen es un *range scan*. RLS con `paciente_id` tomado del token mediante
  `SET LOCAL`, con fallo cerrado.
- **Conciliación ante restauración:** cada entrada publica por el outbox un
  evento `entrada.confirmada` con identificador, consulta, profesional y
  hash, sin datos clínicos, retenido 7 días en JetStream (supuesto). Tras
  una restauración a un punto en el tiempo (WAL archivado con
  `archive_timeout` de 60 s, RPO ≤ 1 min, supuesto), los identificadores
  que faltan se informan al médico que los registró.
- **Retención:** particionado temporal (supuesto: mensual). No se purga nada
  antes de 10 años. La purga es un procedimiento con doble control y queda
  auditada; ningún rol de la aplicación puede hacerla.
- **Archivos:** van a Ceph RGW por *claim-check*; la fila guarda la clave y el
  SHA-256.
- **Defensa ante el DBA:** `pgaudit` de las sesiones humanas hacia WORM,
  LUKS en los volúmenes y pgBackRest con el repositorio cifrado.
- **Conector FHIR:** es un módulo aislado, como `validacion`:
  - rol con `SELECT` sobre la vista de exportación y escritura sobre
    `hc_externa`;
  - cuenta NATS propia y credenciales en OpenBao;
  - salida restringida a los destinos de la red (lista de permitidos);
  - entrada propia en la DMZ, que acepta solo pedidos con token válido del
    bus;
  - no tiene acceso a la HC completa ni al HSM.
- **Registro en la red:** la plataforma se inscribe como dominio en el
  Registro de Dominios de Interoperabilidad en Salud (Dto. 393/2023).

## Justificación

- **Contexto para el médico:** en la atención bajo demanda, sin antecedentes
  externos el médico atendería a ciegas. El bus da los antecedentes con una
  sola integración, y la carga del paciente cubre lo que falta.
- **La carga del paciente es el caso normal, no la excepción:** la red cubre
  sobre todo al sector público de algunas jurisdicciones, y el 61 % de la
  población tiene obra social o prepaga (Censo 2022). La estimación del
  bloque es que el bus no tiene el antecedente en ~88 % de las consultas
  (ver la carga en [estudios](acceso-y-visualizacion-de-estudios.md)).
- **Sin interrumpir la transmisión:** la HC viaja por HTTPS desde el cliente,
  con UI optimista y bandeja. El `COMMIT` síncrono entre sitios (p95 < 20 ms)
  no toca el video.
- **Continuidad:** lo que se escribe no depende de terceros. Lo externo
  degrada a "antecedentes externos no disponibles". Sin quórum, el médico
  puede leer el historial de teleconsultas propias según la
  [regla de lectura degradada](identidad-y-control-de-acceso.md#lectura-degradada-del-historial).
- **Integridad y autenticidad (art. 13):** solo `INSERT`, el hash sellado por
  Merkle, el autor identificado por token y DPoP, y la firma digital de
  cierre.
- **Simplicidad operativa:** cero motores nuevos. Un solo régimen de
  respaldo, conmutación y simulacro.
- **Minimización:** la plataforma es depositaria de lo que produce en la
  teleconsulta y de lo que el paciente aporta voluntariamente con finalidad
  asistencial, con consentimiento al subir. Lo del bus no se copia.
- **Interoperabilidad (Ley 27.706):** se lee del bus y, cuando el bus lo pide, se
  entrega el IPS con lo que registró el médico, con reciprocidad.

## Consecuencias

- El mapeo FHIR y los perfiles son código propio que hay que mantener.
- El sello Merkle tiene que aceptar las auditorías diferidas que llegan desde
  JetStream y el volcado tiene que ser idempotente (la clave es el `id` del
  evento).
- La firma de cierre agrega un estado "pendiente de firma", con reintentos y
  alerta. Seguridad integra el *digest* en el lote de `signDigest`.
- La subida del paciente agrega estados de tránsito y rechazo, compartidos
  con [estudios](acceso-y-visualizacion-de-estudios.md).
- **Riesgos aceptados:**
  - Un superusuario puede alterar la HC dentro de una ventana de ~60 s
    antes del sello, igual que en identidad.
  - En solo lectura, el médico puede ver datos con segundos de atraso; se le
    avisa.
  - Lo aportado por el paciente puede estar adulterado: se marca como no
    verificado y el médico puede rechazarlo.
  - Se guarda todo lo que aporta el paciente por sobre la minimización; se
    justifica por la finalidad asistencial y el consentimiento al subir.
- **Habilitación de la integración.** Falta completar la inscripción como
  dominio y confirmar la cobertura, los perfiles FHIR autorizados y si un
  dominio puede leer IPS de otros sin aportar los suyos. La plataforma conserva la historia de sus
  teleconsultas y consulta antecedentes externos con autorización del
  paciente para esa consulta.
  [Requisitos de producto](../../requisitos-de-producto.md#alcance-acordado).

### Fallas y respuesta

| Falla | Respuesta |
|---|---|
| Primario caído o copia remota indisponible | Las escrituras quedan en la bandeja y se reenvían con la misma `Idempotency-Key`. Las lecturas siguen como en solo lectura. Sin efecto en el video |
| Base en solo lectura (sin quórum) | Las escrituras esperan en la bandeja tras recibir `503` con `Retry-After`. El historial de teleconsultas propias se sirve desde la réplica al médico asignado, con permiso vigente, auditoría en JetStream antes de devolver los datos y aviso de hasta cuándo está actualizada la copia |
| JetStream tampoco puede confirmar la auditoría | Se niega la lectura (fallo cerrado) |
| Lectura propia tras escribir | Va al primario, porque `synchronous_commit=on` no garantiza el *replay* en la réplica. La UI muestra fusionado lo pendiente de la bandeja |
| No se encuentra un antecedente en la Red Nacional | Se indica qué antecedentes están disponibles y se ofrece la carga manual para completar lo faltante |
| Red Nacional caída | Se muestra el aviso "antecedentes externos no disponibles" y se ofrece la carga manual. La federación pendiente permanece en el outbox y se reintenta. Mientras tanto, el bus no puede pedir el IPS y no se pierde nada |
| Sitio caído con un aporte del paciente en tránsito | Se pierde (no era HC todavía) y se le pide volver a subirlo |
| Certificador caído al cerrar | La consulta queda "pendiente de firma" y se reintenta |
| Conector FHIR comprometido | Solo ve la vista de exportación y la caché |
| Alteración por un superusuario | La detecta la verificación contra la raíz Merkle en WORM |

## Verificación

| Qué | Umbral | Origen |
|---|---|---|
| Resumen de la HC al admitir (incluye OPA + auditoría), a 3× el pico | p95 < 150 ms, p99 < 200 ms | supuesto |
| Confirmación de una entrada (`INSERT` + auditoría + confirmación remota) | p95 < 100 ms en el extremo a extremo del servidor | supuesto, sobre el p95 < 20 ms del `COMMIT` |
| Failover de sitio con todas las observaciones en vuelo del pico | 0 perdidas, 0 duplicadas, marca "diferida" exacta | PR-001, p. 2; bandeja |
| Reintento de una observación ya confirmada | Queda registrada una sola vez | criterio cualitativo |
| Solo lectura: lecturas con auditoría diferida | 100 % volcadas y selladas tras recuperar el quórum; 0 lecturas sin auditoría | regla de identidad |
| `UPDATE` o `DELETE` sobre `hc.entrada` con el rol de la aplicación | 0 éxitos | Ley 26.529, art. 13 |
| Token válido de otra consulta pidiendo otro `paciente_id` | 0 filas, tanto por OPA como por RLS, probados por separado | identidad |
| Alterar una entrada ya sellada | Detectada en la verificación diaria, con 0 falsos negativos | art. 13 |
| Llamadas síncronas a FHIR externo durante la consulta | 0 | diseño |
| Red Nacional caída 24 h | 0 consultas afectadas, 0 federaciones perdidas | supuesto |
| Se pierde la respuesta al federar un paciente | El reintento conserva un solo vínculo del paciente en el federador | Elección |
| El bus pide un IPS con un token inválido o vencido | Rechazo sin acceder a la vista de exportación | Elección |
| El IPS entregado al bus | Contiene solo lo registrado por el médico y autorizado; 0 aportes del paciente | Elección |
| El médico intenta enviar un borrador vencido o retomar el seguimiento | El borrador queda fuera de la consulta cerrada. El seguimiento autorizado se registra en una nueva consulta confirmada | Elección |
| Consulta al bus sin consentimiento del paciente | 0 | Decisión de diseño (minimización) |
| Aportes del paciente publicados en el bus | 0 | elección |
| Aporte rechazado | Archivo borrado, no se vuelve a cargar y queda la auditoría con el motivo | elección |
| Aporte sin terminar al cierre o de una consulta que no ocurrió | No queda en la HC; borrado en ≤ 24 h | elección |
| `hc_externa` después del cierre más 24 h | 0 filas | Ley 25.326, art. 4 |
| `hc_externa` al vencer un pedido sin atender | Se elimina la caché del pedido vencido | Elección |
| Consultas "pendiente de firma" con más de 24 h | 0 sin alerta | supuesto |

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

**Voto:**

**Justificación:**
