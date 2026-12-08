# Custodia de claves y firma de recetas

## Contexto

La consigna pide "prescribir medicamentos con **firma digital** validada al
instante por farmacias adheridas" y exige "operación continua ininterrumpida
ante cualquier eventualidad" (PR-001, p. 2). Corresponde a las
funcionalidades 3 y 4 definidas por el equipo. Esta decisión fija quién
custodia la clave del médico, dónde viven las claves y los secretos de la
plataforma y cómo se aporta evidencia de revocación para verificar la firma.

### Restricciones y decisiones de las que depende

- **Solo IaaS (PR-001, p. 1):** un KMS o HSM gestionado implica la
  reprobación. La [plataforma](plataforma-de-infraestructura.md) fija un
  HSM físico y OpenBao en los colocation. Los nodos de desborde de video
  usan solo credenciales efímeras limitadas al propio nodo.
- [Descomposición](descomposicion-del-sistema.md): el rol `firma` es el
  único con PKCS#11, acepta solo mTLS desde `api-clinica` y tiene dos
  instancias, timeout y cortacircuitos.
- [Identidad](identidad-y-control-de-acceso.md): pide las claves del token
  de consulta y de Keycloak y la firma de la raíz Merkle cada 60 s. Fija
  también la passkey del médico y la revalidación de REFEPS.
- **Alcance acordado.** El personal autorizado de la farmacia usa un portal
  para verificar la firma digital. La farmacia entrega el medicamento y
  lleva su propio registro. La [propuesta de registro y validación](registro-y-validacion-de-recetas.md)
  describe la verificación de la receta y mantiene el QR como alternativa
  pendiente de acuerdo frente a subir el PDF.
- **Antecedente:** PR-003 (§4.2.14–4.2.17) firma PAdES con un puerto
  `signDigest`, un HSM por PKCS#11, Vault OSS y una política por
  jurisdicción.

### Marco legal (conocimiento general, a verificar)

- **Ley 25.506:** la *firma digital* requiere un certificado de un
  certificador licenciado y una clave bajo el control exclusivo del
  firmante, y tiene presunción de autoría e integridad (arts. 7 y 8). Con la
  *firma electrónica*, quien la invoca debe probar su validez (art. 5).
- **Ley 27.553, Decretos 98/2023 y 345/2024 y Res. 5744/2024:** admitirían
  la firma electrónica o digital del prescriptor y exigen plataformas
  inscriptas en ReNaPDiS y una CUIR por receta. Las reglas pueden variar por
  provincia.
- Existe firma digital remota: la clave queda en el HSM del certificador
  licenciado y el firmante autoriza cada firma con un segundo factor. Falta
  verificar si hay API para terceros, SLA y costo.

### Carga de referencia

La [carga acordada](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación)
es de **200 consultas activas simultáneas** en el pico, 10 minutos de
duración media y 700.000 consultas completadas al año. Si el 60 % genera
una receta y se firma un documento por consulta que prescribe, el régimen
sostenido de pico da unas **12 firmas de receta por minuto** (0,2 por
segundo) y el supuesto anual da unas **420.000 firmas de receta**. La
estimación cubre recetas y deja aparte otros documentos que se firmen en
el cierre clínico.
[Supuesto de prescripción](../../requisitos-de-producto.md#2-firma-digital-de-recetas).

El dimensionamiento debe distinguir la tasa sostenida de las ráfagas de
firmas y reconexiones. Las validaciones del portal, las firmas de tokens y
el sellado de auditoría tienen perfiles propios. La disponibilidad del
prestador y la custodia de claves guían la elección. La capacidad de cada
componente se verifica con su carga respectiva.

## Alternativas

### Clave del médico

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **M1. Token PKCS#11 del médico** | Firma digital plena y control exclusivo máximo. Firma local en menos de 1 s, sin red. | El navegador no accede a PKCS#11: requiere un agente nativo. No funciona en tablets ni teléfonos. Tokens perdidos, drivers y logística en zonas remotas. |
| **M2. Firma remota con certificador licenciado** | Firma digital sin token físico del médico en el puesto. Si la integración lo admite, el servicio recibe solo el hash del documento. | Cada emisión depende de un prestador y de la aprobación del médico. Hay que confirmar el alta, la API y el SLA. |
| **M3. Claves de los médicos en el HSM propio** | Acorta el camino al firmar. | Custodiar claves del médico en el HSM de plataforma obliga a demostrar el control exclusivo del firmante y a resolver la relación con un certificador. |
| **M4. Solo firma electrónica** (sello de plataforma más passkey) | Simple y siempre disponible. | La consigna dice "firma digital". Depende de la norma de cada jurisdicción. |
| **M5. Firma digital remota con alternativa digital:** M2 como camino habitual, otro prestador compatible o M1 si el médico dispone de la credencial | Mantiene la firma digital en ambos caminos. Si las alternativas fallan, se puede evaluar retomar la firma pendiente después. | Hay que comprobar la integración, la habilitación del médico y el modo de contingencia para cada prestador. |

### Claves y secretos de la plataforma

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **P1. HSM físico propio solo** | Claves no exportables, quórum de custodios. | No guarda secretos dinámicos. Keycloak no usa PKCS#11 de forma nativa (a verificar). |
| **P2. OpenBao solo, con desellado Shamir** | Open source, con secretos dinámicos y PKI. | La clave maestra queda en memoria de las VM y el desellado manual en cada reinicio contradice la continuidad. |
| **P3. SoftHSM2** | Gratis. | Sin protección física: solo sirve para pruebas. |
| **P4. HSM como raíz más OpenBao como gestor, desellado contra el HSM** | El hardware guarda lo crítico y OpenBao reparte lo operativo con *leases* cortos. | Son dos piezas que operar, y OpenBao necesita alta disponibilidad entre sitios. |

### Revocación

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **R1. OCSP en línea al validar** | Consulta información de revocación al momento de verificar. | Cada verificación del portal depende de la disponibilidad del respondedor. Hace falta conservar evidencia de validez en el momento de firmar. |
| **R2. B-T al emitir, B-LT en segundo plano y caché de CRL en `validacion`** | La emisión no espera al OCSP. | Requiere salida desde la DMZ o un canal de distribución de CRL. Una CRL vencida puede impedir la verificación. |
| **R3. B-LT al firmar con cascada, y LTA en el archivo** | El PDF lleva toda la evidencia y `validacion` no hace llamadas de red. | El OCSP queda en la emisión, acotado a 500 ms. |

## Elección

**Propuesta para revisión: M5 + P4 + R3.** Los
[requisitos de producto](../../requisitos-de-producto.md#2-firma-digital-de-recetas)
prefieren un prestador externo. Queda por confirmar su integración. La entrevista eligió para el borrador
cerrar la consulta con la receta pendiente si falla la firma, con aviso y
finalización posterior por el prescriptor autorizado.

> - **Médico:** firma digital remota de un certificador licenciado detrás
>   de `signDigest`. Se evalúa un segundo prestador compatible o un token
>   PKCS#11 si el médico dispone de la credencial. Cuando no se pueda
>   completar la firma digital, el médico conserva la receta pendiente, puede cerrar la consulta y
>   firma más adelante con un permiso acotado a ese documento. La receta se considera
>   emitida al obtener la firma digital. La firma electrónica queda fuera
>   del alcance actual.
> - **Plataforma:** HSM físico, 2 por colocation, con *slots* por propósito
>   (sello, token de consulta, raíz Merkle, TSA propia, CA intermedias, KEK
>   de OpenBao y firma del *bundle* de políticas de firma y validación, según el
>   [registro de recetas](registro-y-validacion-de-recetas.md)). CA raíz fuera de línea. OpenBao, desellado contra el HSM,
>   para Keycloak, los secretos dinámicos y el mTLS de vida corta.
> - **Revocación:** PAdES-B-LT al firmar (cascada OCSP → CRL en caché de
>   `firma` → B-T) y LTA en el archivo. `validacion` no sale a la red: usa
>   anclajes locales y el registro de emitidas.

El arquitecto R priorizó el rendimiento y la operación, y el arquitecto S,
la seguridad y el cumplimiento. Coincidieron desde el principio en M2 como
camino normal, M1 como alternativa, el descarte de M3, el HSM más OpenBao y
la validación sin llamadas externas. Las diferencias se resolvieron así:

- **Contingencia.** Para reducir la dependencia del camino habitual se
  evalúa la cascada hacia otro método de firma digital habilitado para el
  profesional, con auditoría. Si queda una receta pendiente al cerrar la
  consulta, el prescriptor puede retomar la firma con el permiso acotado
  durante las 24 h siguientes.
- **Máquina de estados (R):** `redactada → pendiente_firma → emitida →
  anulada`. S precisó tres reglas:
  - los 10 s cubren solo la API del certificador; la aprobación humana tiene
    una ventana de 2 min;
  - una receta pendiente no se entrega y `validacion` la rechaza;
  - al cumplirse 24 h desde el cierre vence el permiso para iniciar un
    nuevo intento de firma. Queda por definir el estado y el aviso de la
    receta si sigue pendiente al vencer la ventana.
- **Autorización:** R pedía una por consulta y S, una por receta. Se resolvió
  con un **lote visible**:
  - el médico ve las N recetas confirmadas y hace una aserción WebAuthn
    sobre el hash de la lista `(hash, CUIR, consulta_id)`;
  - hace un segundo factor del certificador para los N *digests*, si la API
    lo admite;
  - una receta suelta es un lote de 1; nunca hay sesión abierta.
- **Clave del token de consulta:** los dos cambiaron de postura y se decidió
  por mérito: **HSM**.
  - La disponibilidad es equivalente: las dos opciones son un clúster que
    solo afecta los ingresos, y las consultas en curso validan con la clave
    pública en caché.
  - En *transit*, la clave queda en claro en la memoria de la VM de OpenBao,
    y permite falsificar el acceso a cualquier HC.
  - Se adoptan los controles de S: rotación cada 30 días y alerta si las
    firmas superan 3 veces los ingresos.
- **Revocación:** hubo concesión cruzada y se decidió por mérito: **B-LT al
  firmar**.
  - El certificador que acaba de firmar responde su OCSP, acotado a 500 ms
    tras segundos de aprobación humana.
  - La caché de CRL va en `firma`, que ya tiene salida a los certificadores.
    `validacion` se apoya en la evidencia disponible y en la política para
    decidir si puede verificar la receta sin consultar al prestador.
- **Almacenamiento de OpenBao:** se evaluó un Patroni propio y pequeño
  (alternativa de S, sujeta a verificar el soporte). Rige lo que fija el
  [despliegue geográfico](despliegue-geografico-y-continuidad.md): Raft con
  3 votantes en A y 2 no votantes en B, sin tercer colocation. Si cae A, se
  recupera en B desde una instantánea, con desellado automático por el HSM
  de B, en 30 min como máximo.
- **TSA:** se prefiere una licenciada. El uso de una TSA propia como
  respaldo queda sujeto a que la política de firma la admita.

## Justificación

- **Firma digital.** El médico firma con una credencial habilitada para
  cumplir la consigna y el alcance de producto. Un documento pendiente de
  firma todavía no es una receta emitida.
- **Continuidad.** Si falla la firma, la llamada puede continuar. Se
  proponen caminos alternativos de firma digital sujetos a verificar la
  integración, la disponibilidad de credenciales y la política aplicable.
- **Validación «al instante».** El portal verifica la firma, la cadena y la
  evidencia disponible con el registro de recetas emitidas. La entrega se
  gestiona en la farmacia.
- **Control exclusivo:** la plataforma no tiene claves de médicos. La
  aserción WebAuthn liga el contenido que el médico vio. Si cambia un byte
  tras confirmar, se rechaza.
- **Mínimo privilegio:** *slots* separados (la credencial de `firma` no
  firma tokens ni raíces Merkle), raíz Merkle fuera del dominio del DBA y
  administración del HSM con quórum de 2 de 3 custodios.
- **Certificador y solo IaaS.** La plataforma opera sus servicios de
  preparación y custodia en infraestructura propia. La firma remota se
  evalúa como integración con un certificador externo y sus condiciones
  se deben distinguir de la contratación de IaaS (PR-001, p. 1).

## Flujo crítico: emisión de la receta

1. **Confirmación.** El médico confirma las recetas en `api-clinica` (token
   de consulta con alcance `prescribir` y DPoP). Se asigna la CUIR y se
   genera el PDF/A con su *digest* (precalculado, ≤ 200 ms). La receta
   queda `redactada`.
2. **Autorización.** El cliente muestra el lote y el médico hace una
   aserción WebAuthn sobre la lista de hashes. `api-clinica` la verifica y
   llama a `firma` por mTLS. Para iniciar una prescripción se exige una
   consulta activa y se aplica el límite por médico. Para retomar una
   receta ya registrada después del cierre rige el permiso acotado.
3. **Firma.** `firma` revalida REFEPS **al firmar**, aplica la
   `SigningPolicy` y envía los *digests* al certificador principal del
   médico; la receta queda `pendiente_firma`. El médico aprueba con el
   segundo factor del certificador, en 3 a 15 s (supuesto).
4. **Ensamblado.** `firma` incrusta el CMS, el sello de tiempo RFC 3161 y la
   evidencia de revocación (B-LT) sin que el PDF salga de la zona (≤ 300 ms
   más el OCSP, de 500 ms como máximo).
5. **Registro.** En una transacción: la receta pasa a `emitida` y se guardan
   el hash, el `tipo_firma`, la auditoría y el outbox hacia ReNaPDiS. El
   paciente recibe el PDF.
6. **Verificación en farmacia.** El personal autorizado consulta en el
   portal. `validacion` comprueba la firma y el estado de la receta con
   los datos disponibles en la plataforma. La farmacia decide sobre la
   entrega y la registra por su cuenta.
   [Registro y validación](registro-y-validacion-de-recetas.md).

### Retomar una firma pendiente después del cierre

El prescriptor original se autentica y solicita el permiso para esa
receta. La plataforma comprueba que la receta quedó registrada como
pendiente, que el médico sigue autorizado y que todavía no se cumplieron
24 h desde el cierre registrado por el servidor. La autorización se liga
a la receta y al documento pendiente
identificado por su hash, según
[identidad y control de acceso](identidad-y-control-de-acceso.md#permisos-posteriores-al-cierre).

Para reintentar, `firma` consulta el estado del pedido anterior si la
respuesta se perdió y continúa el mismo trámite cuando corresponda. Usa
el documento ya registrado y deja auditada la operación. La receta pasa
a `emitida` al confirmar la firma digital y la persistencia exigida para
esa operación. La autorización caduca al cumplirse 24 h desde el cierre o al
completar o anular la receta.

### Fallas

| Falla | Respuesta |
|---|---|
| La API del certificador no responde en el plazo previsto (10 s como supuesto) | Se usa otra opción de firma digital si está disponible para el médico. Si ninguna responde, la alternativa propuesta es dejar `pendiente_firma` y completar después. La receta se emite una vez firmada y la llamada puede seguir. |
| El médico no aprueba dentro de la ventana de aprobación | La receta sigue `pendiente_firma` y puede reintentar dentro de las 24 h posteriores al cierre. Cumplido el plazo, el permiso deja de habilitar nuevos intentos. |
| REFEPS no responde | Se aplica la política de matrícula de [identidad](identidad-y-control-de-acceso.md). El uso de una comprobación en caché queda sujeto a confirmar la política. |
| OCSP caído | Se usa la CRL en caché de `firma` si es aceptable. Se evalúa emitir en B-T y sumar la evidencia después solo si la política de firma lo admite. En el portal se verifica según la evidencia disponible y la política de validación. |
| TSA licenciada caída | Se usa la TSA propia si la política aprobada la admite. En caso contrario la firma sigue pendiente. |
| Caída del clúster HSM de un sitio | Se usa el HSM del otro sitio por el túnel. Las consultas en curso siguen, porque validan con la clave pública en caché. |
| OpenBao de A caído | Se recupera en B, como fija el [despliegue](despliegue-geografico-y-continuidad.md), en 30 min como máximo. La firma de recetas y tokens sigue, porque usa el HSM y credenciales en caché. |
| OpenBao reiniciado sin el HSM | Desellado Shamir de contingencia, con procedimiento documentado. |
| Compromiso del certificado de un médico | Se identifican las recetas afectadas a partir del registro de emisión y se aplica la política de suspensión o anulación. El portal refleja ese estado. |
| ReNaPDiS caído | El outbox acumula y reenvía. |

## Consecuencias

- El rol `firma` no desaparece: es cliente de los certificadores y de la
  TSA, ensamblador PAdES (librería a definir en el
  [registro y validación](registro-y-validacion-de-recetas.md)), único con
  PKCS#11 y único con salida hacia los certificadores.
- El token de consulta se firma en el HSM, con *pool* de sesiones PKCS#11,
  timeout de 200 ms y conmutación entre sitios. Las claves de *realm* de
  Keycloak van al HSM si se verifica su proveedor PKCS#11; si no, se cargan
  desde OpenBao y rotan con JWKS solapado.
- `validacion` recibe los anclajes de confianza (AC Raíz, certificadores y
  TSA) por despliegue, y no tiene egreso.
- **Costos y riesgos nuevos:** el costo por firma de los certificadores, la
  segunda inscripción opcional del médico, la compra y las ceremonias del
  HSM. La alternativa de firma remota depende de la disponibilidad del
  certificador y la opción con token depende de que el profesional cuente
  con una credencial y un cliente compatibles.
- **Dependencia con el
  [despliegue geográfico](despliegue-geografico-y-continuidad.md):** esa
  decisión fija la topología de OpenBao (3 votantes en A y 2 no votantes en
  B). Por eso, con A caído, OpenBao puede faltar hasta 30 min. Esta decisión
  no pone a OpenBao en el camino crítico: el token de consulta, el sello y
  la raíz Merkle se firman en el HSM; las credenciales duran 24 h o más y
  están en caché; y las del desborde se emiten por adelantado.
- **Preguntas abiertas.** Confirmar el prestador, su API, SLA y soporte de
  lotes. Acordar la contingencia de firma digital, el estado y aviso de
  una receta pendiente al vencer el plazo y cómo conciliar una respuesta
  tardía del certificador. Definir cómo persistir el pedido si no está
  disponible la copia clínica remota. Verificar qué perfiles
  admite la política de cada jurisdicción, qué TSA se puede usar y el
  soporte PKCS#11 de OpenBao y Keycloak.

## Verificación

| Atributo | Cómo se mide | Umbral | Origen |
|---|---|---|---|
| Continuidad | Caos: certificador inaccesible 1 h | 0 consultas cortadas; 0 recetas sin `tipo_firma` registrado | PR-001, p. 2 |
| Continuidad | Caos: apagar el clúster HSM de un sitio | 0 consultas cortadas; ingresos con p95 ≤ 2 s | PR-001, p. 2; supuesto |
| Emisión | Latencia de la plataforma, sin la aprobación humana | p95 ≤ 1 s | Supuesto |
| Emisión | Latencia de la API del certificador, medida por separado de la aprobación del médico | p95 ≤ 10 s como objetivo propuesto | Supuesto |
| Carga de firma | Simular ≈ 12 solicitudes de firma por minuto en régimen sostenido y ráfagas al cerrar consultas | Medir tiempo de respuesta y cola de pendientes. El perfil de ráfagas queda por acordar | Carga de referencia |
| Firma pendiente tras el cierre | Reintentar tras perder la respuesta del prestador. Probar otro documento y un nuevo intento al cumplirse 24 h desde el cierre | Se recupera o completa la misma receta sin emitir otra. Los otros documentos y los nuevos intentos al vencer el plazo se rechazan | Elección de identidad y requisitos de producto |
| Validación «al instante» | Latencia del portal al verificar una receta e inspección del egreso de `validacion` | Medir tiempo de respuesta y verificar que no depende de llamadas a los certificadores. El umbral de respuesta queda por acordar | PR-001, p. 2 y requisitos de producto |
| Validez a largo plazo | Recetas en B-LT | ≥ 99,9 % al emitir; 100 % en 24 h | Supuesto |
| Custodia | Intento de exportar claves o usar el *slot* de otro propósito | 0 éxitos | Regla de la elección |
| Custodia | Escaneo de material de claves en disco y en IaaS | 0 hallazgos | [Plataforma](plataforma-de-infraestructura.md) |
| Abuso | Firmas de token sobre ingresos | Alerta por encima de 3× | Supuesto |
| Trazabilidad | Operaciones de firma con fila de auditoría | 100 % | [Identidad](identidad-y-control-de-acceso.md) |
| Contingencia | Simulacro mensual por jurisdicción habilitada | Exitoso | Regla del debate |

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
