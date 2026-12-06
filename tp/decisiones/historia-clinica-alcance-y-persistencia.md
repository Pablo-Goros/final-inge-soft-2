# Historia clínica: alcance y persistencia

**Estado:** propuesta

## Contexto

La consigna pide que, durante la videollamada, el médico acceda a la
historia clínica (HC) y registre observaciones "sin interrumpir la
transmisión". También exige "operación continua ininterrumpida ante
cualquier eventualidad" (PR-001, p. 2). Corresponde a la funcionalidad 2
definida por el equipo. Esta decisión fija qué HC custodia la plataforma, en
qué motor y cómo se comporta ante fallas.

### Requisitos y restricciones

- **Ley 26.529 (conocimiento general, a verificar):**
  - Art. 13: la HC informatizada debe asegurar "integridad, autenticidad,
    inalterabilidad, perdurabilidad y recuperabilidad".
  - Art. 18: el depositario la conserva 10 años como mínimo.
  - Arts. 2 y 19: confidencialidad y acceso del paciente.
  - La Ley 27.706 crea el programa federal de HC interoperable. La Red
    Nacional de Salud Digital usa HL7 FHIR (a verificar).
- **Ley 25.326:** los datos de salud son sensibles y rige la minimización
  (art. 4). No salen del país
  ([plataforma](plataforma-de-infraestructura.md)).
- **Solo IaaS (PR-001, p. 1):** todo es open source sobre VMs propias.
- **PR-005:** la cátedra criticó: "El informe no describe el por qué debe
  usar una base de datos de documentos como MongoDb". Por eso el motor se
  elige a partir de las operaciones reales del caso (EXT-001, «Bases No
  Relacionales»; wiki
  [selección de persistencia](../../wiki/temas/seleccion-de-persistencia.md)).

### Decisiones de las que depende (no se re-debaten)

- [Descomposición](descomposicion-del-sistema.md): núcleo Spring Modulith y
  un clúster PostgreSQL con esquemas y roles por módulo. NATS con
  *claim-check* y outbox.
- [Despliegue geográfico](despliegue-geografico-y-continuidad.md): Patroni
  con quórum `ANY 2` y RPO 0. Sin quórum, la base pasa a solo lectura con
  "lectura continua". Delegó en esta decisión el comportamiento en solo
  lectura.
- [Identidad](identidad-y-control-de-acceso.md): token de consulta con DPoP
  y OPA en proceso. La auditoría va en la misma transacción que la
  operación, con sellado Merkle cada 60 s y fallo cerrado. Descartó el
  *event sourcing* como auditoría (U5).
- [Conectividad limitada](adaptacion-a-conectividad-limitada.md): bandeja de
  salida cifrada e idempotente, `UNIQUE (consulta_id, idempotency_key)` y
  marca "registrada en forma diferida".
- [Custodia de claves](custodia-de-claves-y-firma-de-recetas.md): puerto
  `signDigest` hacia los certificadores de la firma del médico.

### Carga (supuestos derivados de 10.000 consultas simultáneas)

| Operación | Tasa en pico | Forma |
|---|---|---|
| Resumen de la HC al admitir (consulta de ~15 min) | ~11/s | Lectura por `paciente_id`: últimas N entradas y problemas activos |
| Relectura durante la consulta (~20 por consulta) | ~250/s, cada una con su `INSERT` de auditoría | Lectura por índice |
| Observación confirmada (5 por consulta en promedio; ≤ 1/min) | 60/s en promedio, ≤ ~170/s en el peor caso | Solo `INSERT` |
| Exportación FHIR | ~11/s, asíncrona | Un documento por consulta |
| Volumen | ~1,5 GB/día; ~5 TB en 10 años | Adjuntos fuera de la base (MinIO) |

Son ~300 transacciones cortas por segundo, un orden de magnitud por debajo
de lo que sostiene un primario PostgreSQL (conocimiento general). La carga
**no** justifica otro motor ni escalar las escrituras (EXT-001,
«Escalamiento de Bases Relacionales»). Lo que domina es la integridad, la
transacción conjunta con la auditoría y el RPO 0. Como cada lectura inserta
su auditoría, en operación normal las lecturas van al primario.

## Alternativas

### Alcance

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **A1. HC propia completa** (la plataforma como única HC del paciente) | No depende de terceros | La plataforma sería depositaria de toda la HC aunque solo atiende teleconsultas. Duplica la HC de los efectores, va contra la interoperabilidad de la Ley 27.706 y concentra datos sensibles sin necesidad (Ley 25.326, art. 4). Además, el médico no ve antecedentes ajenos |
| **A2. Federada pura por FHIR** (leer y escribir en la HC del efector) | Mínima custodia | Lectura y escritura atadas a cientos de sistemas externos de disponibilidad desconocida, en el camino de la consulta: viola la continuidad, sobre todo en zonas remotas. Nadie es depositario de lo producido si el efector lo rechaza. Hay que guardar credenciales de cada efector |
| **A3. Híbrida** | Lo producido tiene RPO 0 y no depende de nadie, y lo externo nunca bloquea | Hay que mantener un conector y un mapeo FHIR |

### Motor

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **M1. PostgreSQL (esquema `hc` del clúster existente), *append-only*, cuerpo FHIR en `jsonb`** | La entrada, la auditoría y la idempotencia van en una sola transacción. Hereda el RPO 0, pgBackRest, el Merkle y los roles. `jsonb` da la flexibilidad de documento. Admite restricciones, `UNIQUE`, RLS y *triggers* | El mapeo a FHIR es propio. El *append-only* depende de roles y *triggers*: un superusuario podría saltearlo (lo detecta el Merkle) |
| **M2. HAPI FHIR JPA Server sobre PostgreSQL** | FHIR nativo, `_history`, búsqueda estándar y validación. Apache 2.0 | Es otro proceso JVM con sus propias transacciones: la auditoría deja de ir en la misma transacción (rompe identidad). Escribe muchas filas de índice por recurso (amplificación de escritura, conocimiento general). Expone `DELETE` y `$expunge`, que hay que deshabilitar y probar. Mucha superficie para los pocos recursos que se usan |
| **M3. MongoDB** | Esquema flexible por documento; `w:majority` | Ver más abajo |
| **M4. *Event sourcing* puro con proyecciones** | Inmutabilidad e historia inherentes | Proyecciones eventualmente consistentes: el médico podría no ver lo que acaba de escribir. Hay que versionar eventos durante 10 años o más. Desproporcionado: el beneficio legal (corregir agregando) se logra con M1 |

**Por qué no MongoDB (respuesta a PR-005).** Ninguna operación del caso
necesita una base de documentos. Las operaciones son lecturas por
`paciente_id` e inserciones, y la flexibilidad del cuerpo ya la da `jsonb`.
En cambio, MongoDB:

- es un segundo motor replicado entre sitios, con su propio quórum,
  *failover*, respaldo, cifrado y simulacro;
- no puede compartir transacción con la auditoría ni con la idempotencia.
  Eso obliga a tener otro almacén de auditoría y otro sellador, o un outbox
  con una ventana de inconsistencia;
- en la edición Community, se publica bajo SSPL, que no es una licencia OSI,
  y no trae cifrado en reposo nativo, que es de Enterprise (conocimiento
  general, a verificar).

## Elección

**Recomendada por el debate: A3 + M1.** El arquitecto R priorizó el
rendimiento y la operación; el arquitecto S, la seguridad y el cumplimiento.
Los dos llegaron a A3 + M1 de forma independiente, con HAPI FHIR solo como
biblioteca. El moderador resolvió las diferencias así:

1. **Lecturas sin quórum (ganó R).** Se lee de la réplica local. La
   auditoría se escribe en JetStream R=3 del sitio sobreviviente y se
   confirma **antes** de devolver el dato. Al recuperar el quórum, se vuelca
   a la tabla y entra en el siguiente sello Merkle. Esto cumple la regla de
   identidad, "si no se puede auditar una lectura, se niega", porque la
   auditoría existe y es durable. Negar la lectura dejaría al médico sin HC
   justo en la eventualidad que la consigna pide cubrir. S aportó el aviso
   al médico: "posible atraso de segundos".
2. **Antecedentes externos (ganó S, con la precarga de R).** Se guardan en
   una caché efímera `hc_externa` que se borra al cierre de la consulta más
   24 h (supuesto). La auditoría guarda URL, `versionId` y SHA-256 de lo
   visto, no una copia (minimización, Ley 25.326). La precarga es asíncrona
   al admitir la consulta y nunca hay una llamada síncrona a terceros.
3. **Firma de cierre (S).** El médico firma por `signDigest` el *digest* de
   las entradas de la consulta. La firma es asíncrona y no bloquea; si falla,
   la consulta queda "pendiente de firma". Falta verificar si la norma exige
   firma digital o admite firma electrónica.
4. **RLS por `paciente_id` (S).** Es una segunda barrera después de OPA y
   cuesta poco.
5. **Hash del contenido en la auditoría (S).** Así, el Merkle existente sella
   también la HC.
6. **Exportación (S).** Un `Composition` FHIR sale por el outbox hacia un
   conector aislado con *egress* por lista de permitidos. HAPI se usa solo
   como biblioteca (ambos).
7. **Borrador (R).** Vive cifrado en el cliente, sin autoguardado en el
   servidor, igual que la bandeja de conectividad. El autoguardado
   multiplicaría las escrituras por diez sin valor clínico.
8. **Descartes.** MongoDB, por los argumentos de ambos. El cifrado por
   columna con claves en OpenBao, a propuesta de S: pondría a OpenBao (que
   puede faltar 30 min) en el camino de cada lectura. Contra el DBA ya
   cubren `pgaudit` y el Merkle.

### Modelo

- **`hc.entrada`:**
  - Columnas: `id` UUIDv7, `paciente_id`, `consulta_id`, `profesional_id`,
    `tipo` (recurso FHIR R4: `Observation`, `Condition`,
    `ClinicalImpression`…) y `cuerpo jsonb`, validado en proceso con
    `hapi-fhir-validation`.
  - Además: `hash_contenido`, `hora_autoria`, `hora_recepcion`, `diferida`,
    `canal` (`video` / `telefono_no_cifrado`), `idempotency_key` y
    `reemplaza_a`.
- **Inmutabilidad:** el rol del módulo solo tiene `INSERT` y `SELECT`, y un
  *trigger* rechaza `UPDATE` y `DELETE`. Una corrección es una fila nueva con
  `reemplaza_a` y un motivo obligatorio. La versión vigente es una vista.
- **Acceso:** índice `(paciente_id, hora_recepcion DESC)`, de modo que el
  resumen es un *range scan*. RLS con `paciente_id` tomado del token mediante
  `SET LOCAL`, con fallo cerrado. Las entradas solo se agregan, así que dos
  profesionales nunca se bloquean.
- **Retención:** particionado temporal (supuesto: mensual). Las particiones
  viejas no se reescriben. No se purga nada antes de 10 años. La purga es un
  procedimiento con doble control y queda auditada; ningún rol de la
  aplicación puede hacerla.
- **Adjuntos:** van a MinIO por *claim-check*; la fila guarda la clave y el
  SHA-256.
- **Defensa ante el DBA:** `pgaudit` de las sesiones humanas hacia WORM,
  LUKS en los volúmenes y pgBackRest con el repositorio cifrado.
- **Conector FHIR:** es un módulo aislado, como `validacion`:
  - rol con `SELECT` sobre la vista de exportación y escritura sobre
    `hc_externa`;
  - cuenta NATS propia y credenciales en OpenBao;
  - su única salida es el *egress* con lista de permitidos;
  - no tiene acceso a la HC completa ni al HSM.

## Justificación

- **Sin interrumpir la transmisión:** la HC viaja por HTTPS desde el cliente,
  con UI optimista y bandeja. El `COMMIT` síncrono entre sitios (p95 < 20 ms)
  no toca el video.
- **Continuidad:** lo que se escribe no depende de terceros. Lo externo
  degrada a "antecedentes no disponibles". Sin quórum, se sigue leyendo con
  la auditoría diferida.
- **Integridad y autenticidad (art. 13):** solo `INSERT`, el hash sellado por
  Merkle, el autor identificado por token y DPoP, y la firma de cierre.
- **Simplicidad operativa:** cero motores nuevos. Un solo régimen de
  respaldo, conmutación y simulacro.
- **Minimización:** la plataforma solo es depositaria de lo que produce en la
  teleconsulta.

## Consecuencias

- El mapeo FHIR y los perfiles son código propio que hay que mantener.
- El sello Merkle tiene que aceptar las auditorías diferidas que llegan desde
  JetStream y el volcado tiene que ser idempotente (la clave es el `id` del
  evento).
- La firma de cierre agrega un estado "pendiente de firma", con reintentos y
  alerta.
- Si la norma exige consentimiento para publicar en la Red Nacional, se
  registra junto al de la consulta (a verificar).
- **Riesgos aceptados:**
  - Un superusuario puede alterar la HC dentro de una ventana de ~60 s
    antes del sello, igual que en identidad.
  - En solo lectura, el médico puede ver datos con segundos de atraso; se le
    avisa.

### Fallas y respuesta

| Falla | Respuesta |
|---|---|
| Primario caído (< 30 s) o sitio caído (≤ 60 s de escritura) | Las escrituras quedan en la bandeja y se reenvían con la misma `Idempotency-Key`. Las lecturas siguen como en solo lectura. Sin efecto en el video |
| Base en solo lectura (sin quórum) | Escritura: `503` con `Retry-After`; queda en la bandeja y entra luego con la marca de diferida. Lectura: réplica local + auditoría en JetStream + aviso de posible atraso |
| JetStream tampoco puede confirmar la auditoría | Se niega la lectura (fallo cerrado) |
| Lectura propia tras escribir | Va al primario, porque `synchronous_commit=on` no garantiza el *replay* en la réplica. La UI muestra fusionado lo pendiente de la bandeja |
| Red Nacional o efector caídos | Se muestra el aviso "antecedentes no disponibles". La publicación espera en el outbox |
| Conector FHIR comprometido | Solo ve la vista de exportación y la caché |
| Alteración por un superusuario | La detecta la verificación contra la raíz Merkle en WORM |

## Verificación

| Qué | Umbral | Origen |
|---|---|---|
| Resumen de la HC al admitir (incluye OPA + auditoría), a 3× el pico | p95 < 150 ms, p99 < 200 ms | supuesto |
| Confirmación de una entrada (`INSERT` + auditoría + `COMMIT ANY 2`) | p95 < 100 ms en el extremo a extremo del servidor; p99 < 50 ms de base | supuesto, sobre el p95 < 20 ms del `COMMIT` |
| CPU del primario en pico | < 50 % | supuesto: margen para conmutar |
| Failover de sitio con 1.000 observaciones en vuelo | 0 perdidas, 0 duplicadas, marca "diferida" exacta | PR-001, p. 2; bandeja |
| Solo lectura: lecturas con auditoría diferida | 100 % volcadas y selladas tras recuperar el quórum; 0 lecturas sin auditoría | regla de identidad |
| `UPDATE` o `DELETE` sobre `hc.entrada` con el rol de la aplicación | 0 éxitos | Ley 26.529, art. 13 |
| Token válido de otra consulta pidiendo otro `paciente_id` | 0 filas, tanto por OPA como por RLS, probados por separado | identidad |
| Alterar una entrada ya sellada | Detectada en la verificación diaria, con 0 falsos negativos | art. 13 |
| Llamadas síncronas a FHIR externo durante la consulta | 0 | diseño |
| Red Nacional caída 24 h | 0 consultas afectadas, 0 publicaciones perdidas | supuesto |
| `hc_externa` después del cierre más 24 h | 0 filas | Ley 25.326, art. 4 |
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
