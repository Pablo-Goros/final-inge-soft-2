# Registro y validación de recetas

## Contexto

La consigna pide recetas con "firma digital validada al instante por
farmacias adheridas" y "operación continua ininterrumpida" (PR-001, p. 2),
con solo IaaS (PR-001, p. 1). Corresponde a la funcionalidad 4 del equipo.
PR-005 marcó como omisión crítica no documentar un flujo crítico de punta a
punta.

La plataforma verifica la firma de la receta en el portal propio y audita
el resultado. La farmacia realiza y registra la dispensa. El mismo
documento puede presentarse en más de una farmacia, con el riesgo de
dispensa repetida descrito en Consecuencias.
[Requisitos de producto](../../requisitos-de-producto.md#3-validación-en-farmacias).

### Fijo (no se re-debate)

- [Descomposición](descomposicion-del-sistema.md): `validacion` corre en la
  DMZ como rol del núcleo clínico, con un rol de PostgreSQL restringido al
  esquema `recetas`.
- [Identidad](identidad-y-control-de-acceso.md): WebAuthn obligatorio para el
  farmacéutico, con su *Organization* habilitada en REFES.
- [Custodia](custodia-de-claves-y-firma-de-recetas.md): PAdES-B-LT al firmar
  (B-T en la cascada) y LTA en el archivo. `validacion` no sale a la red y
  usa los anclajes que llegan por despliegue. Rige la `SigningPolicy` por
  jurisdicción.
- [Despliegue](despliegue-geografico-y-continuidad.md): primario único propuesto. Emitir requiere persistencia en ambos sitios.
- [Adaptación a conectividad limitada](adaptacion-a-conectividad-limitada.md):
  `Idempotency-Key` ligada al hash del contenido.

**Presentación elegida para el borrador:** el paciente presenta un **QR**
que el personal autorizado lee desde el portal de farmacias. La subida del
PDF se conserva en las alternativas evaluadas.

### Carga (200 salas simultáneas en el pico)

Con 200 salas de 10 minutos cierran unas 20 consultas por minuto, y el 60 %
termina con receta (dos muestras de telemedicina: 56 % y 58,9 %;
[referencias de carga](../../referencias-de-carga.md)): **≈ 12 recetas por
minuto, ≈ 0,2/s** en régimen sostenido. La carga del portal depende de
cuándo se presentan las recetas, cuántas veces se validan y qué ráfagas y
reintentos llegan. Queda por estimar ese perfil y medir el costo de
validación PAdES, incluido su efecto sobre la latencia de respuesta.

## Alternativas

### Cómo presenta la receta el paciente

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **Q1. La farmacia sube el PDF** (mecanismo original) | La farmacia verifica exactamente el archivo que tiene el paciente | `validacion` parsea un binario que llega desde afuera, en la DMZ: es la mayor superficie de ataque del sistema. Un PDF "guardado como" por un visor no valida |
| **Q2. QR con la CUIR y el hash del PDF firmado. Elegida.** | El personal autorizado puede localizar el documento firmado que ya conserva la plataforma. | Si el QR no se lee hace falta un respaldo. |
| **Q3. Integrar el software de cada farmacia por API** | La validación queda dentro del sistema de la farmacia | Cada farmacia usa un sistema distinto: una integración por proveedor y la seguridad en manos de terceros |

### Qué hace la plataforma al validar

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **V1. Registrar la dispensa en la plataforma. Fuera de alcance** | Permitiría controlar transiciones dentro de un registro único si todas las farmacias lo usaran para dispensar | La responsabilidad de la dispensa y su registro corresponde a cada farmacia |
| **V2. Solo verificar** | `validacion` es de solo lectura (salvo la auditoría). Funciona con la base en solo lectura | La misma receta podría usarse en dos farmacias |

### Qué se verifica

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **A7. Solo el estado en el registro** | Cuesta milisegundos | Si alguien altera el registro, nada lo detecta |
| **Firma del PDF guardado y estado** | Una alteración del registro se detecta, porque la firma del médico no se puede rehacer | Cuesta la verificación PAdES (≈ 300 ms) |

### Respaldo si el QR no se lee

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **R1. CUIR a mano** | Lo más simple | Una CUIR adivinada o filtrada muestra la receta de otra persona |
| **R2. CUIR y DNI del paciente a mano** | Sin el DNI correcto no se ve nada: recorrer CUIR ajenas no sirve. Sin archivos | Hay que tipear dos datos |
| **R3. Subir el PDF** | Mantiene el mecanismo original | Vuelve a meter en la DMZ el parseo de archivos externos |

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
| **P1. En el proceso, con *bulkhead* y límites** | Es el más simple. | Un RCE del parser hereda las credenciales del proceso. |
| **P2. Proceso o *sandbox* por pedido** | Aísla al máximo. | Arrancar la JVM suma cientos de ms. |
| **P3. *Pool* de trabajadores precreados, sin credenciales ni red** | Aísla con un costo de ms (*socket* Unix). | Es una pieza más dentro de la VM. |

## Elección

**Q2 + V2 + verificación de la firma + R2 + L1 + J2 + P1.** El debate había
recomendado A1 + L1 + J2 + P3 con la dispensa registrada y la subida del
PDF; el responsable del bloque sacó la dispensa (postura de los requisitos
de producto) y cambió la subida por el QR.

> - **SPA propia para farmacias adheridas.** Solo farmacias habilitadas en
>   REFES. Cada farmacéutico tiene una cuenta propia con WebAuthn,
>   vinculada a su establecimiento. A la farmacia le alcanza un navegador y
>   el lector de códigos del mostrador; si no lo tiene, una cámara.
> - **Svelte 5 con TypeScript (MIT).** Compila a JavaScript plano sin un
>   framework que corra en el navegador: paquete más chico y menos
>   dependencias en el componente más expuesto. Escapa por defecto el
>   contenido y se sirve como archivos estáticos con una CSP estricta, sin
>   scripts en línea.
> - **QR del portal** con la CUIR y el SHA-256 del PDF firmado. Se
>   genera al finalizar la firma y se entrega junto al PDF. El código
>   de lectura incorporado al PDF antes de firmar identifica la CUIR. Se lee con un **lector
>   2D USB**, que casi todas las farmacias ya tienen para los códigos de los
>   productos, o con la cámara mediante `@zxing/browser` (Apache-2.0;
>   `BarcodeDetector` no está en Firefox ni en Safari de escritorio).
>   **Respaldo:** CUIR y DNI del paciente tipeados.
> - **Lector 2D USB.** Funciona como teclado: escribe el contenido del QR en
>   el campo con foco, así que la SPA solo necesita un campo de texto, sin
>   JavaScript de cámara ni permisos. Requiere un lector 2D (los láser 1D no
>   leen QR), modo teclado USB HID con Enter al final y la misma
>   distribución de teclado que la computadora. Por eso el QR usa solo
>   letras sin acento, dígitos y separadores neutros, y la SPA rechaza un
>   texto con formato inesperado con el aviso «revisar la configuración del
>   lector».
> - **Solo verificar:** `validacion` busca la receta, **verifica la firma del
>   PDF guardado** con EU DSS sin red y muestra el resultado. No registra la
>   entrega.
> - **Registro** en el Patroni existente: `recetas` (`cuir` único, estado,
>   `prescriptor_cuil`, `paciente_dni_hash`, jurisdicción, `policy_version`,
>   `tipo_firma`, emitida y vence) y `receta_documentos` (`sha256` PK,
>   `receta_id`, perfil), con **varios hashes por receta** (la custodia
>   admite mejorar B-T a B-LT). Estados: `emitida`, `anulada`, `vencida` y
>   `suspendida`. Sin tabla de dispensas.
> - **El rol `validacion` no tiene privilegios sobre tablas.** Solo tiene
>   `EXECUTE` sobre funciones `SECURITY DEFINER` con `search_path` fijo:
>   `consultar_por_hash`, `consultar_por_cuir_y_dni` y `validar` (que escribe
>   la auditoría y el outbox).
> - **Hash primero:** si el hash del QR no está registrado, se rechaza sin
>   abrir ningún PDF.
> - **Parseo en proceso (P1)** con *bulkhead* y límites: el único PDF que se
>   abre es el guardado, que generó `firma`.
> - **`SigningPolicy` y política de validación** en un *bundle* firmado con
>   un *slot* del HSM; `policy_version` en cada validación; regla
>   desconocida → rechazo. **pyHanko** solo en CI.
> - **Aviso al paciente** en cada validación: "tu receta fue validada en la
>   farmacia X".

Lo que sigue del debate: EU DSS sin red y en `firma` (coincidencia de R y
S), las reglas como datos, los permisos por funciones (ganó S: con `SELECT`,
un RCE leería todas las recetas del país), los límites más estrictos de R,
la vinculación cruzada de CUIL, CUIR y `tipo_firma` (S) y el bloqueo ante
una firma inválida con hash registrado (S).

### Integración de producción

El portal cubre la validación de la consigna. Para operar en producción
se prevén los registros aplicables en ReNaPDiS y el acceso a la receta
solicitada por el paciente desde toda farmacia habilitada. El módulo
integra el repositorio correspondiente a su cobertura. Si opera un
repositorio propio, expone una interfaz pública documentada con
autenticación y autorización, respaldo y recuperación de recetas.
El registro valida el perfil vigente y la CUIR antes de firmar.
Usa el outbox para la publicación y, cuando corresponde a su rol,
para enviar al índice nacional los punteros reglamentarios. Los
reintentos conservan la identidad de la prescripción y se auditan.
Se verifica en el entorno oficial y con una farmacia sin convenio
previo. La farmacia realiza la dispensa y tiene a cargo su libro
recetario cuando corresponde. La receta archivada y la de expendio
legalmente restringido requieren al menos tres años de guarda en el
repositorio. La habilitación activa del profesional para expendio
legalmente restringido se verifica en REFEPS antes de emitir.

[Resolución 5744/2024, arts. 1 a 4](https://www.argentina.gob.ar/normativa/nacional/406757/texto) ·
[Resolución 2214/2025, arts. 2 a 7 y anexos I, II y IV](https://www.argentina.gob.ar/normativa/nacional/415349/texto).

## Justificación

- **Superficie de ataque:** con el QR, `validacion` no recibe ningún
  binario desde afuera; solo una CUIR y un hash (o una CUIR y un DNI). Por
  eso alcanza con P1: la amenaza que justificaba P3, un PDF malicioso
  subido por una farmacia, desaparece. Si el equipo vuelve a la subida del
  PDF (Q1 o R3), se vuelve a P3.
- **Privacidad:** el hash del QR no se puede enumerar, y el respaldo exige
  el DNI, así que una cuenta de farmacia no puede recorrer recetas ajenas.
  Por mínimo privilegio (Ley 25.326, arts. 2 y 9; conocimiento general, a
  verificar), las funciones devuelven lo justo y los logs nunca llevan el
  contenido.
- **Solo lectura:** sin dispensa, el componente más expuesto (en la DMZ,
  abierto a las farmacias) no puede escribir en la base salvo la auditoría,
  y sigue validando aunque la base pierda el quórum.
- **Integridad:** se verifica la firma del médico y no solo el estado, así
  que una alteración del registro no pasa inadvertida (por eso se descarta
  A7).
- **"Al instante":** la validación es local (anclajes, evidencia embebida y
  un registro por índice). Presupuesto p95 del servidor: consulta ≤ 20 ms,
  DSS ≤ 300 ms y reglas < 5 ms; unos 350 ms. El objetivo es p95 < 2 s desde
  el escaneo hasta el resultado en la pantalla de la farmacia (propuesta, a
  acordar con el equipo).
- **Una sola implementación PAdES:** EU DSS evita la criptografía propia
  (L3) y otro *runtime* (L2); pyHanko en CI cubre usar una sola librería.
- **Responde a PR-005:** cada componente tiene sus alternativas y el flujo
  está documentado con sus fallas.

## Flujo crítico: validación en farmacia

0. **Ingreso.** El farmacéutico entra a la SPA con WebAuthn. El token dura
   5 min y está ligado con DPoP. HAProxy de la DMZ aplica TLS 1.3, un cuerpo
   de pocos KB como máximo, un límite de tasa por farmacéutico y por
   farmacia, y *timeouts*.
1. **Escaneo.** La SPA lee el QR con el lector 2D o la cámara y envía la CUIR y el hash
   (`POST /recetas/validar`). `validacion` llama a `consultar_por_hash` en la
   réplica local para obtener el documento. Si no aparece, consulta el primario. Si
   el primario confirma que la receta no está registrada, responde
   `NO_EMITIDA` sin abrir ningún PDF. Si solo se dispone de una réplica
   atrasada, la ausencia por sí sola deja la vigencia sin confirmar. La
   CUIR del QR debe coincidir con la del registro.
   - **Respaldo:** si el QR no se lee, el farmacéutico tipea la CUIR y el DNI
     del paciente, y `consultar_por_cuir_y_dni` compara el hash del DNI. Si
     no coincide, responde lo mismo que una receta inexistente.
2. **Verificación criptográfica** del PDF guardado, con DSS sin red: el
   `ByteRange` y las revisiones (deben coincidir con el perfil registrado),
   la cadena hasta la AC Raíz con anclajes locales, el certificado vigente
   al momento del sello y la revocación embebida (B-LT) o B-T, si la política
   lo admite. Además hace la **vinculación cruzada**: el CUIL del certificado
   debe ser igual a `prescriptor_cuil`, la CUIR del PDF a la del registro, y
   el `tipo_firma` debe coincidir.
3. **Reglas.** La política de la jurisdicción controla el `tipo_firma`
   admitido. Aun cuando la réplica tenga el documento, `validar` consulta el
   estado en el primario autorizado, verifica el documento asociado y
   serializa la lectura con las anulaciones. En la misma transacción registra la auditoría (quién,
   qué farmacia, qué receta, cuándo, `policy_version` y el reporte DSS) y
   deja en el outbox el aviso al paciente.
4. **Resultado.** La SPA muestra por separado la verificación de la firma
   digital y el estado de la receta (`emitida`, `anulada`, `vencida` o
   `suspendida`). Si la firma se verifica y el primario no confirma la
   transacción, se exige primero la auditoría y el aviso con dos acuses
   locales de JetStream. La disponibilidad del PDF en la réplica permite
   comprobar la firma. En ese caso se muestra **«Firma digital verificada
   · Vigencia sin confirmar»**. El resultado **«Vigente»** requiere un estado confirmado
   con datos actualizados y el cumplimiento de la política de validación.
   Si la política lo exige (controlados), el farmacéutico verifica el DNI
   del portador.
5. **Después.** El relay publica el aviso al paciente. La entrega del
   medicamento y su registro los hace la farmacia en su propio sistema.

### Fallas

| Falla | Respuesta |
|---|---|
| QR falsificado o hash que el primario confirma como no registrado | `NO_EMITIDA` sin abrir ningún PDF. Hay una métrica por farmacia |
| CUIR con un DNI que no corresponde | Misma respuesta que una receta inexistente; alerta por volumen |
| Hash registrado con firma inválida | «Validación rechazada» y alerta de seguridad: el registro fue alterado o la firma tiene un defecto. El estado de la receta no cambia |
| Base sin primario o sin quórum | La consulta sigue en la réplica local. La comprobación de firma y la certeza sobre la vigencia se informan por separado. Se confirma la auditoría en JetStream antes de responder y se vuelca al recuperar el quórum. Si falla la auditoría, se niega la validación (regla de identidad) |
| La verificación excede la memoria o el tiempo | Se corta y se responde 422 con alerta: un PDF propio nunca debería excederlos |
| Pico por encima del *bulkhead* | 503 con `Retry-After`. La API del médico tiene otro *pool* y otra VM |
| *Bundle* o anclajes vencidos o sin firma | `validacion` no arranca y el azul-verde conserva la versión previa |
| Certificado del médico comprometido | La [custodia](custodia-de-claves-y-firma-de-recetas.md) anula las recetas y la respuesta es `ANULADA` |
| CVE en DSS o PDFBox | Despliegue azul-verde de `validacion`, sin tocar el resto |
| Cuenta de farmacéutico comprometida | Límite de tasa, alerta por volumen y baja en Keycloak (token de 5 min) |

## Consecuencias

- **Límites de la verificación:** 1 MB, 4 páginas, 4 revisiones y 3 firmas o
  sellos como máximo; sin JavaScript, XFA, adjuntos ni referencias externas;
  memoria de PDFBox acotada, sin *rendering*; 2 s como máximo. Son una
  defensa por si `firma` produjera un PDF defectuoso.
- **Capacidad:** dos VM chicas por sitio en la DMZ, por redundancia y no por
  carga (supuesto, a medir).
- **Pipeline:** versión fijada, SBOM y CVE de DSS, PDFBox y BouncyCastle;
  comparación con pyHanko en cada release.
- **Política:** la edita *compliance* en `api-clinica` con dos
  aprobaciones; se firma en un *slot* nuevo del HSM (la custodia debe
  sumarlo) y llega por despliegue.
- **[Descomposición](descomposicion-del-sistema.md):** alineada en los
  permisos del rol y el acceso del personal autorizado. El modo de
  presentación del documento queda pendiente de confirmar.
- **Riesgos identificados:**
  - **Doble dispensa:** la misma receta podría usarse en dos farmacias. Se
    acepta porque registrar la entrega es responsabilidad de la farmacia, y
    hacerlo acá convertiría a `validacion` en un componente que escribe en
    la base. Lo mitigan el aviso al paciente en cada validación y el DNI
    del portador en los controlados.
  - El titular puede mostrar el QR en más de una farmacia (misma mitigación).
- **Preguntas abiertas (legales, a verificar):** qué jurisdicción rige una
  receta interprovincial; la vigencia en cada provincia; los requisitos
  para psicotrópicos (Ley 19.303) en la receta electrónica; si ReNaPDiS
  exige que alguien informe la dispensa.

## Verificación

| Atributo | Cómo se mide | Umbral | Origen |
|---|---|---|---|
| Hash primero | 10⁴ QR con hashes no registrados | 0 PDF abiertos; 100 % rechazados | Regla de esta decisión |
| Enumeración | Recorrer CUIR con DNI incorrectos desde una cuenta de farmacia | 0 recetas mostradas; alerta por volumen | Elección (R2) |
| Solo lectura | Desde el rol de PG de `validacion`: `SELECT`, `INSERT` o `UPDATE` sobre tablas | 0 éxitos | [Descomposición](descomposicion-del-sistema.md) |
| "Al instante" | Escaneo a resultado en la SPA, a 10× el pico con un solo sitio y la API del médico en paralelo | p95 < 2 s (a acordar); sin degradar la p95 del médico | Supuesto derivado de PR-001, p. 2 |
| Continuidad | Validar con la base sin quórum | Sigue validando con auditoría diferida; 0 validaciones sin auditoría | [Identidad](identidad-y-control-de-acceso.md) |
| Firma verificada con vigencia incierta | Simular una réplica atrasada que todavía figura como `emitida` aunque el primario registró una anulación. Validar con el primario disponible y después aislarlo. Repetir sin documento y sin quórum de auditoría | Con primario se informa «Anulada». Sin primario y con firma comprobada, «Firma digital verificada · Vigencia sin confirmar». Sin documento, «Vigencia sin confirmar». Sin auditoría, rechazo | Elección |
| Sin egreso | Inspección de red de la DMZ | 0 llamadas externas | [Custodia](custodia-de-claves-y-firma-de-recetas.md) |
| Trazabilidad | Validaciones con `policy_version`, reporte DSS y auditoría | 100 % | [Identidad](identidad-y-control-de-acceso.md) |
| Aviso al paciente | Validaciones que generan el aviso | 100 % | Elección |
| Equivalencia | Corpus de preproducción validado con DSS y con pyHanko en CI | 0 discrepancias | Regla del debate |
| Manipulación | Hash registrado con firma inválida, inyectado en una prueba | Alerta en ≤ 5 min | Supuesto |
