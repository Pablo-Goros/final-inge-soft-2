# Registro y validación de recetas

**Estado:** propuesta

## Contexto

La consigna pide recetas con "firma digital validada al instante por
farmacias adheridas" y "operación continua ininterrumpida" (PR-001, p. 2),
con solo IaaS (PR-001, p. 1). Corresponde a la funcionalidad 4 del equipo.
El invariante del caso es **0 dispensas dobles**
([despliegue](despliegue-geografico-y-continuidad.md), SLO): la doble
dispensa de un psicotrópico es un daño sanitario y legal. Además, PR-005
marcó como omisión crítica no documentar un flujo crítico de punta a punta.

### Fijo (no se re-debate)

- **Mecanismo (equipo):** la farmacia sube el PDF que le presenta el
  paciente y `validacion` verifica la firma PAdES, el hash contra el
  registro de emitidas y la transición atómica emitida→dispensada.
- [Descomposición](descomposicion-del-sistema.md): `validacion` corre en la
  DMZ como rol del núcleo Java 21, con un rol de PostgreSQL restringido al
  esquema `recetas`.
- [Identidad](identidad-y-control-de-acceso.md): WebAuthn obligatorio para el
  farmacéutico, con su *Organization* habilitada en REFES.
- [Custodia](custodia-de-claves-y-firma-de-recetas.md): PAdES-B-LT al firmar
  (B-T en la cascada) y LTA en el archivo. `validacion` no sale a la red y
  usa los anclajes que llegan por despliegue. Rige la `SigningPolicy` por
  jurisdicción.
- [Despliegue](despliegue-geografico-y-continuidad.md): Patroni con primario
  único y quórum `ANY 2`. Sin primario, la dispensa se rechaza. La partición
  por jurisdicción (E) queda como evolución.
- [Adaptación a conectividad limitada](adaptacion-a-conectividad-limitada.md):
  `Idempotency-Key` ligada al hash del contenido.

### Carga (supuesto unificado)

Con 10.000 consultas simultáneas en el pico, resultan unas 5 recetas/s y
unas 10 llamadas de farmacia/s. Se diseña para 5–10× (50–100/s) y para que
**un solo sitio** absorba el pico. La base ve unas 10² transacciones cortas
por segundo, contra las 10⁴ de un PostgreSQL (conocimiento general). El
costo dominante es la CPU de la validación PAdES (≈ 300 ms por PDF,
supuesto a medir). **No decide la capacidad: deciden la corrección del
invariante y la superficie de ataque.** `validacion` es la única pieza que
parsea un binario enviado desde afuera.

## Alternativas

### Consistencia y motor

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **A1. Mismo Patroni, `UPDATE` condicional (CAS) en `READ COMMITTED`** | El *lock* de fila hace que el segundo `UPDATE` concurrente reevalúe el `WHERE` y afecte 0 filas (conocimiento general). La dispensa, la auditoría y el outbox van en una transacción. RPO 0. Sin motores nuevos. Es el patrón CAS de PR-003 (§4.3.2). | Sin primario no hay dispensa (≤ 60 s, ya aceptado). Cada `COMMIT` paga el RTT entre sitios (≈ 10 ms). |
| **A2. A1 en `SERIALIZABLE` o con *locks* explícitos** | — | Agrega reintentos y latencia sin garantías extra para una fila. |
| **A3. YugabyteDB** | Escritura en los dos sitios. | El consenso pide 3 sitios con datos, contra la [plataforma](plataforma-de-infraestructura.md). Es otro motor para 10 escrituras/s, paga el mismo RTT y separa la dispensa de la auditoría. |
| **A4. CockroachDB** | Igual que A3. | Pasó a licencia propietaria en 2024 (conocimiento general, a verificar). |
| **A5. Partición por jurisdicción** | Aísla fallas por provincia. | Dos primarios. La dispensa interprovincial los cruza. El volumen no lo justifica. |
| **A6. Reserva en NATS KV y escritura posterior en PG** | Baja latencia. | NATS replica entre sitios de forma asíncrona: dos sitios pueden reservar la misma receta. Habría dos fuentes de verdad. |
| **A7. Validar solo al emitir y comparar el hash al dispensar** | Cuesta milisegundos. | Contradice el mecanismo fijo. Si alguien altera el registro, nada lo detecta. |

### Librería PAdES

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **L1. EU DSS (Java, LGPL-2.1)** | Valida según ETSI EN 319 102-1 de B-B a B-LTA. Admite una política de validación declarativa en XML, una por jurisdicción. Funciona sin red y con anclajes propios. Genera reportes como evidencia. Ensambla con firma externa (`getDataToSign` → `signDigest` → `signDocument`), así que la misma librería sirve en `firma`. Usa Java, como el núcleo. | Es pesada. Está orientada a las listas de confianza de la UE, así que los anclajes de la AC Raíz de la República Argentina se configuran a mano. Hereda la superficie de PDFBox. |
| **L2. pyHanko (Python, MIT)** | Buen soporte de PAdES y LTV, y buen análisis de revisiones. | Suma un segundo *runtime* al artefacto único. Depende de un mantenedor principal (conocimiento general). |
| **L3. PDFBox + BouncyCastle a mano** | Liviana y con control total. | Obliga a implementar la cobertura del `ByteRange`, las revisiones, la cadena y LTV. Los *incremental saving*, *signature wrapping* y *shadow attacks* rompieron a la mayoría de los validadores publicados (Mladenov et al., 2019; Mainka et al., 2021; conocimiento general). |
| **L4. iText** | Completa. | Licencia AGPL o comercial. |

### Reglas por jurisdicción

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **J1. En código** | Simple al principio. | Cada cambio normativo obliga a un release de la DMZ. No queda auditable qué regla se aplicó. |
| **J2. Datos versionados en un *bundle* firmado** | "Nueva jurisdicción = fila de policy (cero código)" (PR-003, §7.2.2). Se evalúa en microsegundos. Se registra `policy_version`. | Necesita un proceso de *compliance* para editarlo. |
| **J3. Motor de reglas (Drools, OPA)** | Expresivo. | Es otra pieza para unos 8 atributos tabulares. Mezcla autorización con normativa. |

### Aislamiento del parseo

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **P1. En el proceso, con *bulkhead*** | Es el más simple. | Un RCE del parser hereda las credenciales del proceso. |
| **P2. Proceso o *sandbox* por pedido** | Aísla al máximo. | Arrancar la JVM suma cientos de ms. |
| **P3. *Pool* de trabajadores precreados, sin credenciales ni red** | Aísla con un costo de ms (*socket* Unix). | Es una pieza más dentro de la VM. |

## Elección

**Recomendada por el debate: A1 + L1 + J2 + P3, con el hash calculado antes
de parsear y el flujo en dos pasos.**

> - **Registro** en el Patroni existente: `recetas` (`cuir` único, estado,
>   `prescriptor_cuil`, `paciente_dni_hash`, jurisdicción, `policy_version`,
>   `tipo_firma`, emitida y vence); `receta_documentos` (`sha256` PK,
>   `receta_id`, perfil), con **varios hashes por receta y el estado a
>   nivel de receta**; y `dispensas` con `UNIQUE (receta_id, renglon)`
>   como segunda barrera del invariante.
> - **El rol `validacion` no tiene privilegios sobre tablas.** Solo tiene
>   `EXECUTE` sobre funciones `SECURITY DEFINER` con `search_path` fijo:
>   `consultar_por_hash`, `validar` y `dispensar`. Las funciones escriben la
>   auditoría y el outbox en la misma transacción. No existe la transición
>   dispensada→emitida: la reversión la hace `api-clinica`, con motivo y
>   doble aprobación.
> - **Hash antes de parsear:** si el SHA-256 de los bytes crudos no está
>   registrado, se rechaza sin abrir el PDF.
> - **EU DSS** en `validacion` y en `firma`, sin red, con una política DSS
>   por jurisdicción y sin comparación visual; **pyHanko** solo en CI.
> - **`DispensePolicy` y `SigningPolicy`** en un *bundle* firmado con un
>   *slot* del HSM; `policy_version` en cada dispensa; regla desconocida →
>   rechazo. **Parseo** en un *pool* precalentado, con *bulkhead* (503).

R priorizó el rendimiento y la operación, y S, la seguridad y el
cumplimiento. Coincidieron desde la primera ronda en A1 con la `UNIQUE`, el
hash antes de parsear (menos superficie y menos CPU desperdiciada), EU DSS
sin red, las reglas como datos, los dos pasos, los varios hashes por receta
(la custodia admite B-T mejorado a B-LT) y el fallo cerrado sin primario.
Las diferencias las resolvió el moderador:

- **Permisos (gana S):** R proponía `SELECT` sobre tablas y `UPDATE
  (estado)`. Con `SELECT`, un RCE lee todas las recetas del país. Con las
  funciones, solo consulta las recetas cuyo PDF ya tiene (un hash de 256
  bits no se enumera), con el mismo rendimiento.
- **Aislamiento (gana S en forma liviana):** R quería parsear dentro del
  proceso y S, en un proceso separado. Se adoptó el *pool* precreado sin
  credenciales ni red, con seccomp, sistema de archivos de solo lectura y un
  cgroup de 512 MiB y 2 s. Como solo se parsean PDF propios, el costo es
  bajo. Se mantiene el *bulkhead* de R.
- **Límites:** se tomaron los más estrictos de R.
- **Validadores:** S pidió pyHanko en CI. R pidió desactivar la comparación
  visual de DSS y calentar la JVM antes de marcarla sana.
- **Flujo (aportes de S):** reintento contra el primario por atraso de
  réplica, vinculación cruzada de CUIL, CUIR y `tipo_firma`, DNI del
  portador si la política lo exige, aviso al paciente, bloqueo ante una
  firma inválida con hash registrado, `NO_DISPENSAR_REINTENTAR` y dispensa
  parcial por renglón.

## Justificación

- **Invariante:** dos barreras independientes, el `WHERE estado =
  'emitida'` y la `UNIQUE (receta_id, renglon)`, en un único primario con
  RPO 0. No hay sagas ni otro motor.
- **"Al instante":** la validación es local (anclajes, evidencia embebida y
  un registro por índice). Presupuesto p95 del servidor: hash < 5 ms,
  consulta ≤ 20 ms, DSS ≤ 300 ms, reglas < 5 ms y `COMMIT` síncrono
  ≤ 30 ms; en total, unos 400 ms contra 1 s (supuesto).
- **Superficie:** el parser solo ve bytes que generó `firma`, y aun así
  corre sin credenciales, sin red y con límites. Por mínimo privilegio (Ley
  25.326, arts. 2 y 9; conocimiento general, a verificar), las funciones
  devuelven lo justo y los logs nunca llevan el contenido.
- **Una sola implementación PAdES:** EU DSS evita la criptografía propia
  (L3) y otro *runtime* (L2); pyHanko en CI cubre usar una sola librería.
- **Responde a PR-005:** cada componente tiene sus alternativas y el flujo
  está documentado con sus fallas.

## Flujo crítico: dispensa

0. **Ingreso.** El farmacéutico entra con WebAuthn. El token dura 5 min y
   está ligado con DPoP. HAProxy de la DMZ aplica TLS 1.3, un tamaño de 1 MB
   como máximo, la cabecera `%PDF-`, un límite de tasa por farmacéutico y
   por farmacia, y *timeouts*.
1. **Validar** (`POST /dispensas/validar` con el PDF): calcula el SHA-256
   y llama a `consultar_por_hash` en la réplica local. Si no aparece,
   reintenta una vez contra el primario y, si sigue sin aparecer, responde
   `NO_EMITIDA` sin parsear. Si la receta no está `emitida`, responde
   `ANULADA`, `VENCIDA` o `YA_DISPENSADA` (con la fecha, sin la farmacia).
2. **Validación criptográfica** en un trabajador del *pool*, con DSS sin
   red: el `ByteRange` y las revisiones (deben coincidir con el perfil
   registrado), la cadena hasta la AC Raíz con anclajes locales, el
   certificado vigente al momento del sello y la revocación embebida (B-LT)
   o B-T, si la política lo admite. Además hace la **vinculación
   cruzada**: el CUIL del certificado debe ser
   igual a `prescriptor_cuil`, la CUIR del PDF a la del registro, y el
   `tipo_firma` debe coincidir.
3. **Reglas.** La `DispensePolicy` controla el `tipo_firma` admitido, la
   vigencia, los renglones disponibles y el caso interprovincial (rige la
   regla más restrictiva, supuesto). La función `validar` registra la
   validación (vence en 15 min) y la auditoría.
4. **Mostrador.** Se muestran los renglones y el estado. Si la política lo
   exige (controlados), se carga el DNI del portador y se compara su hash en
   el servidor: el PDF es un título al portador.
5. **Confirmar** (`POST /dispensas/confirmar`, con el `validacion_id`, los
   renglones y una `Idempotency-Key` ligada al hash). No se sube el PDF otra
   vez. `dispensar` corre en el primario y, en una transacción, hace el
   `UPDATE` condicional por renglón, el `INSERT` en `dispensas` con
   `policy_version`, la auditoría y el outbox, y el `COMMIT` con `ANY 2`.
6. **Después.** El relay publica el outbox hacia ReNaPDiS y avisa al
   paciente de la dispensa: es el detector de fraude más barato.

Los dos pasos existen porque la farmacia valida antes de saber si tiene
stock. Si dos farmacias validan la misma receta, gana la primera que
confirma; no hay reservas con TTL.

### Fallas

| Falla | Respuesta |
|---|---|
| Dispensas concurrentes | Una gana; la otra recibe `YA_DISPENSADA`. La `UNIQUE` es la segunda barrera. |
| Timeout del `COMMIT` | Se reintenta con la misma clave y se devuelve el resultado guardado. Si la clave llega con otro hash, 409. |
| Sin primario o sin quórum (≤ 60 s) | La lectura sigue en la réplica, pero la respuesta es `NO_DISPENSAR_REINTENTAR`, distinta de "inválida". Ninguna dispensa se registra fuera del primario. |
| Hash no registrado | `NO_EMITIDA` sin parsear: "usá el archivo original de la app". Hay una métrica por farmacia. |
| Hash registrado con firma inválida | La receta pasa a `suspendida` y se emite una alerta crítica (registro alterado o defecto de `firma`). |
| Un trabajador excede la memoria o los 2 s | Se mata y se recicla, y se responde 422 con alerta: un PDF propio nunca debería excederlos. |
| Pico por encima del *bulkhead* | 503 con `Retry-After`. La API del médico tiene otro *pool* y otra VM. |
| *Bundle* o anclajes vencidos o sin firma | `validacion` no arranca y el azul-verde conserva la versión previa. |
| Certificado del médico comprometido | La [custodia](custodia-de-claves-y-firma-de-recetas.md) anula las recetas y la respuesta es `ANULADA`. |
| CVE en DSS o PDFBox | Despliegue azul-verde de `validacion`, sin tocar el resto. |
| Cuenta de farmacéutico comprometida | Límite de tasa, alerta por volumen y baja en Keycloak (token de 5 min). |

## Consecuencias

- **Límites del trabajador:** 1 MB, 4 páginas, 4 revisiones y 3 firmas o
  sellos como máximo; sin JavaScript, XFA, adjuntos ni referencias
  externas; descompresión por *stream* y memoria de PDFBox acotadas, sin
  *rendering*; cgroup de 512 MiB y 2 s; reciclado cada N documentos.
- **PDF de unos 150 KB** (PDF/A, fuentes en subconjunto, cadena y OCSP;
  supuesto): subida corta aun en enlaces lentos. La mejora a B-LT agrega un
  hash; la copia LTA del archivo no se entrega.
- **Capacidad:** dos VM de 8 vCPU por sitio en la DMZ (supuesto, a medir).
- **Pipeline:** versión fijada, SBOM y CVE de DSS, PDFBox y BouncyCastle;
  Jazzer y comparación con pyHanko en cada release.
- **Política:** la edita *compliance* en `api-clinica` con dos
  aprobaciones; se firma en un *slot* nuevo del HSM (la custodia debe
  sumarlo) y llega por despliegue.
- **[Descomposición](descomposicion-del-sistema.md)** debe reemplazar los
  permisos de `validacion` (`SELECT` sobre `recetas`, `UPDATE (estado)` e
  `INSERT` en el outbox) por `EXECUTE` sobre las tres funciones, y quitar
  "farmacias autenticadas por mTLS", porque rige la
  [identidad](identidad-y-control-de-acceso.md) (F3). Lo hace el moderador.
- **Riesgos aceptados:** un PDF que un visor "guardó como" se rechaza; hay
  ≤ 60 s sin dispensa en la promoción; el titular puede reenviar el PDF (lo
  mitigan el DNI del portador en los controlados y el aviso al paciente).
- **Preguntas abiertas (legales, a verificar):** qué jurisdicción rige una
  dispensa interprovincial; la vigencia y la dispensa parcial en cada
  provincia; los requisitos para psicotrópicos (Ley 19.303) en la receta
  electrónica; si ReNaPDiS exige informar la dispensa y en qué plazo; la
  retención de las dispensas (la Ley 26.529 fija 10 años para la HC; a
  verificar si aplica).

## Verificación

| Atributo | Cómo se mide | Umbral | Origen |
|---|---|---|---|
| Invariante | 1.000 dispensas concurrentes de la misma receta desde los dos sitios, con *switchover* y partición inyectados | Exactamente 1 éxito; 0 dobles | [Despliegue](despliegue-geografico-y-continuidad.md) |
| Idempotencia | Cortar la respuesta del `COMMIT` y reintentar; misma clave con otro hash | 0 dobles; misma respuesta; 409 | [Adaptación](adaptacion-a-conectividad-limitada.md) |
| Hash primero | 10⁴ PDF no registrados (bombas, *shadow attacks*) | 0 parseos; 100 % rechazados | Regla de esta decisión |
| Robustez | Fuzzing con Jazzer del trabajador, 24 h por release, más un corpus de ataques PDF | 0 caídas fuera de los límites | Supuesto |
| Aislamiento | Desde el trabajador: red, base y disco. Desde el rol de PG: `SELECT` sobre tablas | 0 éxitos | [Descomposición](descomposicion-del-sistema.md) |
| "Al instante" | Validar y confirmar a 100/s con un solo sitio y la API del médico en paralelo | p95 ≤ 1 s por paso en el servidor; sin degradar la p95 del médico | Supuesto derivado de PR-001, p. 2 |
| Sin egreso | Inspección de red de la DMZ | 0 llamadas externas | [Custodia](custodia-de-claves-y-firma-de-recetas.md) |
| Trazabilidad | Dispensas con `policy_version`, reporte DSS y auditoría | 100 % | [Identidad](identidad-y-control-de-acceso.md) |
| Equivalencia | Corpus de preproducción validado con DSS y con pyHanko en CI | 0 discrepancias | Regla del debate |
| Manipulación | Hash registrado con firma inválida, inyectado en una prueba | Alerta en ≤ 5 min | Supuesto |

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
