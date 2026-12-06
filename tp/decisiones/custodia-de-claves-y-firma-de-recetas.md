# Custodia de claves y firma de recetas

**Estado:** propuesta

## Contexto

La consigna pide "prescribir medicamentos con **firma digital** validada al
instante por farmacias adheridas" y exige "operación continua ininterrumpida
ante cualquier eventualidad" (PR-001, p. 2). Corresponde a las
funcionalidades 3 y 4 definidas por el equipo. Esta decisión fija quién
custodia la clave del médico, dónde viven las claves y los secretos de la
plataforma y cómo se resuelve la revocación sin frenar la dispensa.

### Restricciones y decisiones de las que depende

- **Solo IaaS (PR-001, p. 1):** un KMS o HSM gestionado implica la
  reprobación. La [plataforma](plataforma-de-infraestructura.md) fija un
  HSM físico y OpenBao en los colocation, y ninguna clave en IaaS.
- [Descomposición](descomposicion-del-sistema.md): el rol `firma` es el
  único con PKCS#11, acepta solo mTLS desde `api-clinica` y tiene dos
  instancias, timeout y cortacircuitos.
- [Identidad](identidad-y-control-de-acceso.md): pide las claves del token
  de consulta y de Keycloak y la firma de la raíz Merkle cada 60 s. Fija
  también la passkey del médico y la revalidación de REFEPS.
- **Fijo por el equipo:** la farmacia sube el PDF y `validacion` verifica
  PAdES, el hash y la transición emitida→dispensada
  ([registro y validación](registro-y-validacion-de-recetas.md)).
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

### Carga (supuesto unificado)

Con 10.000 consultas simultáneas en el pico, unos 20 min cada una y el 60 %
con receta, resultan unas 5 firmas de receta por segundo, unos 20 ingresos
por segundo (tokens de consulta), unas 10 validaciones en farmacia por
segundo y una raíz Merkle por minuto y por sitio. Un HSM de red hace miles
de operaciones por segundo (conocimiento general). **No decide la capacidad,
sino la legalidad, la disponibilidad de los externos y el impacto de un
compromiso.**

## Alternativas

### Clave del médico

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| **M1. Token PKCS#11 del médico** | Firma digital plena y control exclusivo máximo. Firma local en menos de 1 s, sin red. | El navegador no accede a PKCS#11: requiere un agente nativo. No funciona en tablets ni teléfonos. Tokens perdidos, drivers y logística en zonas remotas. |
| **M2. Firma remota con certificador licenciado** | Firma digital sin hardware para el médico. Solo viaja el hash. El HSM y la licencia son del certificador. No es un servicio del proveedor de nube, sino un tercero exigido por ley, como REFEPS. | Hay un externo en cada emisión. El segundo factor suma segundos. El alta del certificado es presencial. |
| **M3. Claves de los médicos en el HSM propio** | Latencia de ms y sin externos. | Sin licencia de certificador no es firma digital. El operador podría firmar como cualquier médico. |
| **M4. Solo firma electrónica** (sello de plataforma más passkey) | Simple y siempre disponible. | La consigna dice "firma digital". Depende de la norma de cada jurisdicción. |
| **M5. Híbrido por política:** M2 normal, M1 alternativa y M4 como contingencia solo donde la norma lo admita | Firma digital en operación normal y continuidad trazable. Un solo puerto `signDigest`. | Dos o tres proveedores detrás del puerto. Hay que probar la contingencia. |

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
| **R1. OCSP en línea al validar** | Información fresca. | Cada dispensa depende del OCSP del certificador. Al vencer el certificado ya no se puede probar que era válido al firmar. |
| **R2. B-T al emitir, B-LT en segundo plano y caché de CRL en `validacion`** | La emisión no espera al OCSP. | Requiere salida desde la DMZ o un canal de distribución de CRL. Una CRL vencida frena dispensas. |
| **R3. B-LT al firmar con cascada, y LTA en el archivo** | El PDF lleva toda la evidencia y `validacion` no hace llamadas de red. | El OCSP queda en la emisión, acotado a 500 ms. |

## Elección

**Recomendada por el debate: M5 + P4 + R3.**

> - **Médico:** firma digital remota con dos certificadores licenciados
>   detrás de `signDigest`, y token PKCS#11 como alternativa. La
>   contingencia de firma electrónica (passkey sobre el hash más el sello de
>   plataforma) queda **desactivada por defecto** y la habilita la
>   `SigningPolicy` de cada jurisdicción.
> - **Plataforma:** HSM físico, 2 por colocation, con *slots* por propósito
>   (sello, token de consulta, raíz Merkle, TSA propia, CA intermedias, KEK
>   de OpenBao y firma del *bundle* de políticas de dispensa, según el
>   [registro de recetas](registro-y-validacion-de-recetas.md)). CA raíz fuera de línea. OpenBao, desellado contra el HSM,
>   para Keycloak, los secretos dinámicos y el mTLS de vida corta.
> - **Revocación:** PAdES-B-LT al firmar (cascada OCSP → CRL en caché de
>   `firma` → B-T) y LTA en el archivo. `validacion` no sale a la red: usa
>   anclajes locales y el registro de emitidas.

El arquitecto R priorizó el rendimiento y la operación, y el arquitecto S,
la seguridad y el cumplimiento. Coincidieron desde el principio en M2 como
camino normal, M1 como alternativa, el descarte de M3, el HSM más OpenBao y
la validación sin llamadas externas. Las diferencias se resolvieron así:

- **Contingencia (S):** la propuso para que el paciente no se quede sin
  receta. R aportó las condiciones: la cascada (certificador principal →
  segundo certificador → token → política de la jurisdicción), la activación
  solo con el cortacircuitos abierto, con alerta y auditoría, y un simulacro
  mensual.
- **Máquina de estados (R):** `redactada → pendiente_firma → emitida →
  anulada`. S precisó tres reglas:
  - los 10 s cubren solo la API del certificador; la aprobación humana tiene
    una ventana de 2 min;
  - una receta pendiente no se entrega y `validacion` la rechaza;
  - a las 72 h se anula, con aviso al médico y al paciente.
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
  - La caché de CRL va en `firma`, que ya tiene salida a los certificadores,
    y no en la DMZ. Así una CRL vencida no frena dispensas.
- **Almacenamiento de OpenBao:** se evaluó un Patroni propio y pequeño
  (alternativa de S, sujeta a verificar el soporte). Rige lo que fija el
  [despliegue geográfico](despliegue-geografico-y-continuidad.md): Raft con
  3 votantes en A y 2 no votantes en B, sin tercer colocation. Si cae A, se
  recupera en B desde una instantánea, con desellado automático por el HSM
  de B, en 30 min como máximo.
- **TSA:** se prefiere una licenciada. Si no responde en 500 ms, se usa la
  TSA propia del HSM (ajuste de R), nunca B-B.

## Justificación

- **"Firma digital" literal:** en operación normal firma el médico con un
  certificado licenciado. La firma electrónica es solo contingencia, marcada
  `tipo_firma = electronica`, donde la norma la admita.
- **Continuidad:** ninguna falla de firma toca el video ni la HC. Cada falla
  de firma tiene respaldo: certificador → segundo, token o política;
  HSM → clúster y otro sitio; OCSP o TSA → cascada.
- **"Al instante":** la dispensa es local: firma, cadena y revocación
  incrustada, más el hash y el estado en el registro.
- **Control exclusivo:** la plataforma no tiene claves de médicos. La
  aserción WebAuthn liga el contenido que el médico vio. Si cambia un byte
  tras confirmar, se rechaza.
- **Mínimo privilegio:** *slots* separados (la credencial de `firma` no
  firma tokens ni raíces Merkle), raíz Merkle fuera del dominio del DBA y
  administración del HSM con quórum de 2 de 3 custodios.
- **Certificador y solo IaaS:** no es un servicio gestionado del proveedor
  de nube (PR-001, p. 1), sino un tercero exigido por la Ley 25.506; nada
  suyo corre en IaaS, y el informe debe decirlo.

## Flujo crítico: emisión de la receta

1. **Confirmación.** El médico confirma las recetas en `api-clinica` (token
   de consulta con alcance `prescribir` y DPoP). Se asigna la CUIR y se
   genera el PDF/A con su *digest* (precalculado, ≤ 200 ms). La receta
   queda `redactada`.
2. **Autorización.** El cliente muestra el lote y el médico hace una
   aserción WebAuthn sobre la lista de hashes. `api-clinica` la verifica y
   llama a `firma` por mTLS (consulta activa y límite por médico).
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
6. **Dispensa.** La farmacia sube el PDF. `validacion` verifica en local y
   hace el `UPDATE` condicional emitida→dispensada
   ([registro y validación](registro-y-validacion-de-recetas.md)).

### Fallas

| Falla | Respuesta |
|---|---|
| La API del certificador no responde en 10 s | Se abre el cortacircuitos y se pasa al segundo certificador o al token, si el médico los tiene. Si no, decide la `SigningPolicy`: contingencia electrónica (si está habilitada) o `pendiente_firma` con fallo cerrado solo para la prescripción. La consulta sigue. |
| El médico no aprueba en 2 min | La receta sigue `pendiente_firma` y puede reintentar. A las 72 h pasa a `anulada` con aviso. |
| REFEPS no responde | Rige la regla de 24 h de la [identidad](identidad-y-control-de-acceso.md). |
| OCSP caído | Se usa la CRL en caché de `firma`. Si no hay, sale B-T, un trabajo la mejora y, si sigue en B-T a las 24 h, se alerta. La dispensa no se afecta: el estado lo decide el registro. |
| TSA licenciada caída | Se usa la TSA propia del HSM. |
| Caída del clúster HSM de un sitio | Se usa el HSM del otro sitio por el túnel. Las consultas en curso siguen, porque validan con la clave pública en caché. |
| OpenBao de A caído | Se recupera en B, como fija el [despliegue](despliegue-geografico-y-continuidad.md), en 30 min como máximo. La firma de recetas y tokens sigue, porque usa el HSM y credenciales en caché. |
| OpenBao reiniciado sin el HSM | Desellado Shamir de contingencia, con procedimiento documentado. |
| Compromiso del certificado de un médico | Se anulan en el registro las recetas no dispensadas desde la fecha declarada. |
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
  HSM. Queda un riesgo residual en la contingencia
  electrónica: la plataforma controla el registro de las passkeys, y por eso
  se limita a contingencia.
- **Dependencia con el
  [despliegue geográfico](despliegue-geografico-y-continuidad.md):** esa
  decisión fija la topología de OpenBao (3 votantes en A y 2 no votantes en
  B). Por eso, con A caído, OpenBao puede faltar hasta 30 min. Esta decisión
  no pone a OpenBao en el camino crítico: el token de consulta, el sello y
  la raíz Merkle se firman en el HSM; las credenciales duran 24 h o más y
  están en caché; y las del desborde se emiten por adelantado.
- **Preguntas abiertas:** qué firma exige cada jurisdicción (habilita la
  contingencia); API, SLA y lote de los certificadores; si hay una TSA
  licenciada; desellado PKCS#11 en OpenBao y PKCS#11 en Keycloak.

## Verificación

| Atributo | Cómo se mide | Umbral | Origen |
|---|---|---|---|
| Continuidad | Caos: certificador inaccesible 1 h | 0 consultas cortadas; 0 recetas sin `tipo_firma` registrado | PR-001, p. 2 |
| Continuidad | Caos: apagar el clúster HSM de un sitio | 0 consultas cortadas; ingresos con p95 ≤ 2 s | PR-001, p. 2; supuesto |
| Emisión | Latencia de la plataforma, sin la aprobación humana | p95 ≤ 1 s | Supuesto |
| Emisión | Firma remota completa | p95 ≤ 10 s | Supuesto |
| Dispensa "al instante" | Latencia de `validacion` e inspección de red | p95 ≤ 1 s; 0 llamadas externas | Supuesto derivado de PR-001, p. 2 |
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
