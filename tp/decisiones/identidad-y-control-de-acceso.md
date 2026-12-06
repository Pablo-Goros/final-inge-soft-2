# Identidad y control de acceso

**Estado:** propuesta

## Contexto

La funcionalidad 6 (definida por el equipo) pide identificar qué paciente y
qué profesional participan en cada consulta, controlar sus permisos y
habilitar a las farmacias adheridas para validar recetas. Todas las lecturas
y escrituras de las funcionalidades 2 a 5 (historia clínica, recetas,
estudios) pasan por este control.

### Requisitos y restricciones que la motivan

- **Datos sensibles y protección:** la consigna menciona "regulaciones
  sanitarias sobre datos sensibles de los pacientes" y exige "protección
  absoluta del tráfico contra intercepciones" (PR-001, p. 2). Cifrar el canal
  no alcanza si cualquier profesional autenticado puede leer cualquier
  historia clínica (HC).
- **Continuidad:** la consigna exige "operación continua ininterrumpida ante
  cualquier eventualidad o fallas en zonas remotas" (PR-001, p. 2). Por eso
  la caída del proveedor de identidad (IdP) o de un registro externo no puede
  cortar una consulta en curso.
- **Solo IaaS:** quedan excluidos Cognito, Entra ID, Auth0 y los KMS
  gestionados. Usarlos implica la reprobación automática (PR-001, p. 1). Todo
  corre sobre VM, en los colocation nacionales que fija la
  [plataforma de infraestructura](plataforma-de-infraestructura.md).
- **Antecedentes de la cátedra:**
  - En la devolución de la Plataforma de campañas SMS se critica que el
    informe omitiera "cosas básicas como un ACL (control de accesos)"
    (PR-007). Hay que describir el mecanismo concreto.
  - En la devolución de Clases Virtuales se critica que faltaran
    alternativas por componente y flujos críticos de punta a punta (PR-005).
  - El informe de Liquidación de Haberes usa Keycloak con OIDC y una
    auditoría inmutable con anclaje externo (PR-003, §4.2.4 y §4.2.5).
- **Marco legal (conocimiento general, a verificar):**
  - Ley 25.326: los datos de salud son datos sensibles y existe un deber de
    seguridad y confidencialidad.
  - Ley 26.529: la HC debe ser confidencial e íntegra y conservarse al menos
    10 años.
  - Ley 27.553 y Decreto 345/2024: la receta electrónica requiere un
    prescriptor habilitado.
  - REFEPS registra a los profesionales y REFES a los establecimientos y
    farmacias.
  - Mi Argentina y RENAPER validan la identidad de las personas.

### Supuesto de carga

En el pico hay 10.000 consultas simultáneas, según el supuesto de la
[plataforma de infraestructura](plataforma-de-infraestructura.md). Esto
produce del orden de cientos de eventos de auditoría por segundo (supuesto:
accesos a la HC, a los estudios y a las recetas de ambos participantes).

### Principio rector

**El IdP autentica en la entrada. Dentro de la consulta autoriza un token de
consulta firmado que cada servicio valida localmente.** Ningún paquete de
medios, mensaje de señalización ni acceso a la HC espera un viaje de red al
IdP, a un motor de políticas o a un registro externo. Si alguno de ellos cae,
se bloquean los ingresos nuevos, pero no las consultas en curso.

## Alternativas

### Identidad (autenticación)

| Alternativa | Ventajas | Desventajas |
| --- | --- | --- |
| **I1. Keycloak propio con cuentas locales** | Open source, maduro y apto para VM. Ofrece OIDC, MFA (WebAuthn, TOTP) y *Organizations*. Hay antecedente en PR-003. | La plataforma valida sola la identidad en el alta. La replicación multisitio de sesiones (Infinispan) es delicada (conocimiento general). |
| **I2. Keycloak como *broker* con Mi Argentina obligatoria en cada login** | Reutiliza la identidad validada por el Estado (RENAPER). | Si Mi Argentina cae o la red remota se degrada, el paciente no puede entrar. La disponibilidad queda en manos de un tercero. |
| **I3. Federación con IdP provinciales o de prestadores** | Respeta la competencia provincial en salud. | Son 24 jurisdicciones heterogéneas, cada una con su integración y sus modos de falla. Queda como extensión futura. |
| **I4. IdP desarrollado a medida** | Control total. | Reimplementar OIDC, MFA y sesiones es una fuente clásica de vulnerabilidades y no aporta nada frente a I1. Descartada. |
| **I5. Híbrido: federación para el alta, credencial local para operar** | Combina la verificación fuerte del alta (RENAPER) con logins sin dependencia externa. | Hay que operar dos caminos de alta (federado y validación propia de DNI). |

### Autorización

| Alternativa | Ventajas | Desventajas |
| --- | --- | --- |
| **A1. RBAC puro (roles en Keycloak)** | Simple y evaluado localmente. | Que alguien tenga el rol "médico" no implica que pueda ver la HC de *ese* paciente. Sería una IDOR (referencia directa insegura a objetos) a escala nacional. Insuficiente sola. |
| **A2. ReBAC con OpenFGA (estilo Zanzibar)** | Modelo de relaciones expresivo. | Es otro servicio con estado y base propia, consultado por red en cada decisión. Suma un punto de falla y una copia de la relación profesional–paciente que puede desincronizarse. La única relación necesaria nace y muere con la consulta. |
| **A3. OPA como servicio central (PDP remoto)** | Políticas como código, versionadas y probadas. | Agrega el salto de red y el punto de falla de A2. |
| **A4. RBAC + token de consulta + OPA en proceso** | La decisión se toma en microsegundos, sin salto de red. Las políticas se prueban en CI. Si cae el IdP, la consulta sigue. | Hay que diseñar la revocación del token y su ligadura al cliente. |
| **A5. Consentimiento explícito por alcance (OAuth delegado)** | Da control al paciente. | No cubre la emergencia ni al paciente inconsciente. Complementa a A4, no la reemplaza. |

### Farmacias adheridas

El mecanismo de validación es fijo: la farmacia sube el PDF de la receta
([registro y validación de recetas](registro-y-validacion-de-recetas.md)).
Lo que se decide es cómo se autentica quien lo sube.

| Alternativa | Ventajas | Desventajas |
| --- | --- | --- |
| **F1. Usuario farmacéutico con MFA cualquiera (TOTP)** | Sin infraestructura extra. | El TOTP admite *phishing* en tiempo real. |
| **F2. mTLS por establecimiento + usuario con MFA** | Autentica el equipo y la persona. Usa la PKI propia de la [protección del tráfico](proteccion-del-trafico.md). | Hay que emitir, renovar y revocar certificados para miles de establecimientos. Un certificado vencido o revocado por error impide validar recetas "al instante". No frena el *malware* en la PC del mostrador. |
| **F3. WebAuthn obligatorio + mTLS o `private_key_jwt` solo para integraciones de sistemas** | WebAuthn está ligado al origen y resiste el *phishing* (conocimiento general). El mostrador no depende de certificados. Las integraciones máquina a máquina se autentican fuerte. | Cada farmacéutico necesita un autenticador compatible (passkey de plataforma o llave FIDO2). |

### Auditoría

| Alternativa | Ventajas | Desventajas |
| --- | --- | --- |
| **U1. Tabla común en la base clínica, en la misma transacción** | No se pierden eventos y es simple. | Un DBA o un atacante con acceso puede alterarla sin dejar rastro. |
| **U2. immudb aparte (PR-003, §4.2.5)** | Pruebas criptográficas de inclusión y consistencia. | Es otro motor con estado que operar y replicar. La escritura en dos bases obliga a usar *outbox* o a asumir pérdidas. No se encontró una norma que exija pruebas verificables por terceros más allá de un anclaje externo. |
| **U3. Tabla *append-only* con cadena de hashes por partición, dentro de la transacción, y anclaje cada 5 min** | Detecta alteraciones fila a fila. | Bloquea la cabeza de la cadena hasta el commit de la transacción clínica. En el pico, la latencia de la HC depende de transacciones de otros pacientes de la misma partición. |
| **U4. Fila *append-only* en la misma transacción + sellado Merkle fuera de la transacción cada 60 s + raíz firmada y copiada a WORM en el otro sitio** | No se pierden eventos y no hay contención. La ventana de alteración indetectada es de unos 60 s. No requiere *outbox* ni *broker*. | Agrega un proceso sellador por sitio. Detecta alteraciones (*tamper-evident*), pero no las impide (*tamper-proof*). |
| **U5. *Event sourcing* de todo el dominio** | Auditoría inherente. | Desproporcionado como solución de auditoría. Se evalúa en la [historia clínica](historia-clinica-alcance-y-persistencia.md). |

## Elección

**Recomendada por el debate: I5 + A4 (con A5 y *break-glass*) + F3 + U4.**

> - **Identidad:**
>   - Keycloak propio en alta disponibilidad, en los dos colocation.
>   - El paciente se da de alta con Mi Argentina o con validación de DNI
>     contra RENAPER y registra una credencial local: passkey preferida, TOTP
>     como alternativa, nunca SMS. Opera con esa credencial; Mi Argentina
>     queda como opción de login.
>   - El profesional usa MFA obligatoria y su matrícula se verifica contra
>     REFEPS en el alta, en una sincronización diaria y al emitir cada receta.
> - **Autorización:**
>   - RBAC grueso en Keycloak.
>   - Token de consulta firmado por la plataforma, validado localmente y
>     ligado al cliente con DPoP en las APIs de HC, estudios y recetas, y con
>     una prueba DPoP por conexión WSS en la señalización (extensión de
>     [balanceo de señalización](balanceo-de-senalizacion.md)).
>   - Políticas OPA evaluadas en proceso.
>   - Consentimiento por consulta, acceso de emergencia (*break-glass*)
>     auditado y fallo cerrado para los datos clínicos.
> - **Farmacias:**
>   - WebAuthn obligatorio para el farmacéutico, vinculado a su
>     establecimiento (*Organization*) habilitado en REFES.
>   - mTLS o `private_key_jwt` solo para las integraciones de sistemas.
> - **Auditoría:**
>   - Fila *append-only* en la misma transacción que la operación.
>   - Sellado Merkle cada 60 s, con la raíz firmada con la clave de la
>     [custodia de claves](custodia-de-claves-y-firma-de-recetas.md).
>   - Copia WORM en el otro colocation, con credenciales distintas de las del
>     DBA.

El arquitecto R priorizó el rendimiento y la operación y el arquitecto S, la
seguridad y el cumplimiento. Coincidieron desde el principio en Keycloak
propio, en el token de consulta validado localmente, en OPA en proceso y en
descartar OpenFGA y un PDP central. Las diferencias se resolvieron así:

- **Mi Argentina en cada login (S) o solo en el alta (R).** S concedió. La
  verificación fuerte (RENAPER) ya ocurre en el alta, así que exigirla en cada
  login solo agrega un punto de falla externo. S pidió fijar el factor local:
  passkey, TOTP como alternativa y nunca SMS, por el riesgo de *SIM swap*.
- **Token de consulta como *bearer* de larga vida.**
  - *Objeción (S):* si alguien lo roba (XSS, *malware*, un log), lo puede
    usar desde cualquier lado.
  - *Resolución:* se liga al cliente con DPoP (RFC 9449, conocimiento
    general) en las APIs de HC, estudios y recetas. El SFU y la señalización
    no lo exigen, porque los medios ya viajan por DTLS-SRTP y el SFU solo
    acepta altas de la señalización. El costo es una verificación de firma
    local por pedido.
- **REFEPS caído al recetar.**
  - *Posiciones iniciales:* R proponía fallo abierto auditado y S, fallo
    cerrado después de 24 h.
  - *Resolución:* se combinaron.
    - Si REFEPS responde, se revalida.
    - Si no responde y la última verificación tiene 24 h o menos, se aplica
      fallo abierto con un evento auditado ("matrícula verificada por caché,
      fecha X").
    - Si tiene más de 24 h, se aplica fallo cerrado **solo para la
      prescripción**. La videollamada y la HC siguen.
    - Si el equipo confirma que la norma exige verificación en línea, rige el
      fallo cerrado.
- **mTLS en cada mostrador de farmacia.** Hubo concesiones cruzadas. Se
  decidió por el modelo de amenazas:
  - WebAuthn frena el *phishing* y la contraseña filtrada igual que F2.
  - Ninguna de las dos frena el *malware* en el mostrador.
  - La doble dispensa la impide el estado atómico emitida→dispensada, no la
    autenticación.
  - El mTLS en el mostrador solo agrega un modo de falla (certificado
    vencido → no se valida "al instante") y costo de operación por
    establecimiento.
  - Condición de S que se mantiene: WebAuthn **obligatorio**, sin TOTP. Una
    baja en REFES desactiva la *Organization* entera.
- **Esquema de auditoría.** También hubo concesiones cruzadas: S aceptó U3 y
  R aceptó el Merkle por lotes. Se decidió por la carga:
  - U3 bloquea la cabeza de la cadena durante toda la transacción clínica.
    Con cientos de eventos por segundo, eso acopla la latencia de la HC entre
    pacientes.
  - U4 conserva la atomicidad (la fila va en la misma transacción) y mueve el
    encadenado fuera del camino crítico.
  - Se eliminó el *outbox* que proponía S: el sellador lee la tabla
    directamente.
  - Condiciones de S que se mantienen:
    - La raíz se firma con una clave fuera del servidor de base de datos.
    - El WORM tiene credenciales separadas de las del DBA.
    - Si se usa RFC 3161, la TSA está en otro dominio de administración.
  - immudb queda como alternativa si se exigen pruebas de inclusión para
    terceros.

## Justificación

- **Disponibilidad (PR-001, p. 2):**
  - El token de consulta y las claves públicas cacheadas (JWKS) desacoplan la
    consulta en curso del IdP.
  - La credencial local desacopla el login de Mi Argentina.
  - La caché de matrículas desacopla la receta de una caída breve de REFEPS.
  - Ningún componente de autorización agrega un salto de red.
- **Confidencialidad (PR-001, p. 2; Ley 26.529, a verificar):**
  - Un profesional accede a la HC de un paciente solo con una consulta activa
    entre ambos, dentro de la ventana para completar su propia observación,
    con consentimiento longitudinal del paciente o por *break-glass*
    auditado.
  - Esto cierra la IDOR que dejaría RBAC solo y responde a la crítica de
    PR-007 con un control de acceso concreto.
- **Integridad y no repudio:**
  - Toda operación clínica deja su fila de auditoría en la misma transacción.
  - El sellado firmado y copiado fuera del alcance del DBA detecta cualquier
    alteración posterior.
- **Rendimiento:**
  - La validación local de JWT, la evaluación de OPA en proceso y la
    verificación DPoP cuestan microsegundos (conocimiento general).
  - La auditoría es un `INSERT` sin bloqueos compartidos.
- **Solo IaaS (PR-001, p. 1):** Keycloak, OPA, PostgreSQL y MinIO son open
  source sobre VM. Mi Argentina, RENAPER, REFEPS y REFES son integraciones
  con el Estado, no servicios del proveedor de nube.

## Flujo de punta a punta: ingreso a la consulta

Complementa el paso 2 de la
[asignación de servidores de medios](asignacion-de-servidores-de-medios.md),
donde la API "valida el rol y emite un token": ese token es el token de
consulta.

1. **Autenticación.**
   - El paciente o el profesional inicia sesión en Keycloak con OIDC
     (Authorization Code + PKCE) y su credencial local con MFA.
   - Keycloak emite un token de acceso corto (5 min, supuesto) con rol,
     matrícula y jurisdicción como *claims*.
2. **Pedido de ingreso.**
   - El cliente genera un par de claves efímero para DPoP y pide unirse a la
     consulta.
   - El servicio de consultas verifica cuatro cosas:
     - que el usuario es el paciente o el profesional del turno;
     - que la consulta está activa;
     - que la matrícula tiene una verificación REFEPS vigente en caché;
     - que el paciente aceptó el ingreso. Esa aceptación es su
       consentimiento por consulta.
3. **Emisión del token de consulta.**
   - Está firmado con la clave de plataforma y contiene: `consulta_id`,
     `paciente_id`, rol, permisos (leer HC, escribir observación, ver
     estudios, prescribir) y `cnf` con la clave DPoP.
   - Vence a la duración máxima de la consulta más un margen.
   - El ingreso queda auditado en la misma transacción.
4. **Señalización y medios.** La señalización valida el token localmente y el
   orquestador asigna el SFU. Los medios viajan por DTLS-SRTP y el SFU solo
   acepta altas que vienen de la señalización.
5. **Acceso a datos clínicos.**
   - Cada pedido a las APIs de HC, estudios o recetas lleva el token y una
     prueba DPoP.
   - El servicio valida la firma, el vencimiento, la prueba DPoP y que la
     consulta no esté en la lista local de revocadas.
   - OPA evalúa la política (rol + consulta activa + recurso del paciente).
   - Se inserta la fila de auditoría y se devuelve el dato, todo en la misma
     transacción.
   - Los estudios se sirven con URL firmadas de vida corta (minutos).
6. **Receta.** Al emitirla, se revalida la matrícula contra REFEPS según la
   regla de 24 h. La firma sigue la
   [custodia de claves](custodia-de-claves-y-firma-de-recetas.md).
7. **Cierre.**
   - El servicio de consultas marca la consulta como cerrada y publica el
     evento. Cada servicio agrega `consulta_id` a su lista local de
     revocadas.
   - El profesional recibe un token nuevo y acotado, válido 24 h (supuesto),
     solo para completar su propia observación.

### Fallas y respuesta

| Falla | Respuesta |
| --- | --- |
| Keycloak cae en un sitio | El otro colocation atiende los logins. Las consultas en curso siguen con el token de consulta y el JWKS cacheado. |
| Keycloak cae en ambos sitios | No hay ingresos nuevos. Las consultas en curso no se cortan. |
| Mi Argentina no responde | Solo se frenan las altas federadas. El login se hace con la credencial local. |
| REFEPS no responde | Con una caché de 24 h o menos, la receta sale con un evento auditado. Con más de 24 h, se bloquea solo la prescripción, sigue la consulta y se alerta a operaciones. |
| REFES informa la baja de una farmacia | La *Organization* se desactiva y sus usuarios no pueden validar recetas. |
| Falla el `INSERT` de auditoría | Se niega la lectura o escritura clínica (fallo cerrado). El video sigue. |
| El sellador o el WORM no están disponibles | Las filas se siguen insertando y se sellan al recuperarse. Se alerta cuando la ventana sin sellar supera los 5 min (supuesto). |
| Roban el token de consulta | Sin la clave DPoP, el token no sirve en las APIs clínicas. Además está acotado a una consulta y se revoca al cerrarla. |
| Un profesional sin consulta activa intenta abrir una HC | Recibe 403. Si se trata de una emergencia, usa *break-glass*. |
| *Break-glass* | El token dura 15 min (supuesto) y se exige un motivo. Se alerta al responsable de datos y al paciente en menos de 1 min y el acceso queda sujeto a revisión posterior. |

## Consecuencias

- **Keycloak** corre en cada colocation sobre la base PostgreSQL en alta
  disponibilidad. Las claves de firma del IdP y del token de consulta rotan
  con solapamiento (JWKS con dos claves) y se custodian según la
  [custodia de claves](custodia-de-claves-y-firma-de-recetas.md), nunca en
  disco plano.
- **Políticas en Rego**, versionadas en el repositorio, con pruebas en CI
  (incluida la prueba negativa de IDOR) y registro de cada decisión sobre
  datos clínicos en la auditoría.
- **Integraciones con el Estado:** Mi Argentina (requiere convenio), RENAPER,
  REFEPS y REFES. Cada una necesita un cliente con tiempo de espera, caché y
  alertas. Ninguna queda en el camino crítico de una consulta en curso.
- **Farmacéuticos:** necesitan un autenticador WebAuthn. Hace falta un proceso
  de alta y de recuperación de la credencial con verificación de identidad.
- **Auditoría:**
  - El rol de la aplicación solo tiene `INSERT` y un *trigger* rechaza los
    `UPDATE` y `DELETE`.
  - Hay un proceso sellador por sitio y un *bucket* MinIO con bloqueo de
    objetos en modo *compliance* en el otro colocation, con credenciales
    propias. Si la [historia clínica](historia-clinica-alcance-y-persistencia.md)
    elige otro motor, la fila de auditoría debe seguir yendo en la misma
    transacción.
  - Retención de 10 años o más (Ley 26.529, a verificar).
- **Riesgo aceptado:** la auditoría detecta alteraciones, pero no las impide.
  Un atacante con control total puede reescribir las filas no selladas
  (unos 60 s) sin que se note.
- **Riesgo aceptado:** con una caché REFEPS de 24 h o menos, un profesional
  dado de baja puede emitir recetas hasta la siguiente verificación. Queda
  auditado y es revisable.
- **Dependencias:**
  - [Plataforma de infraestructura](plataforma-de-infraestructura.md): los
    sitios.
  - [Protección del tráfico](proteccion-del-trafico.md): la PKI y el mTLS
    interno y de integraciones.
  - [Custodia de claves](custodia-de-claves-y-firma-de-recetas.md): las
    claves de firma.
  - [Registro y validación de recetas](registro-y-validacion-de-recetas.md):
    la dispensa.
  - [Acceso y visualización de estudios](acceso-y-visualizacion-de-estudios.md):
    las URL firmadas y MinIO.

## Verificación

| Qué se mide | Cómo | Umbral | Origen |
| --- | --- | --- | --- |
| Latencia agregada por la autorización (JWT + DPoP + OPA) en el acceso a la HC | Trazas por pedido | p99 < 2 ms | Supuesto |
| Ingreso a la consulta (pedido → token de consulta) | Trazas | p95 < 3 s | Supuesto |
| Continuidad sin IdP | Caos: apagar Keycloak en ambos sitios con 100 consultas activas | 0 consultas cortadas | PR-001, p. 2 |
| Continuidad sin registros externos | Caos: Mi Argentina y REFEPS inaccesibles | 0 consultas cortadas. Receta emitida con evento auditado si la caché tiene 24 h o menos; bloqueada si tiene más de 24 h | PR-001, p. 2; regla del debate |
| Ausencia de IDOR | Pruebas automatizadas de políticas en CI | 100 % de 403 para un profesional sin consulta activa | PR-007 (control de accesos) |
| Token robado | Prueba de reenvío del token sin la clave DPoP | 100 % rechazado | Supuesto |
| Alerta de *break-glass* | Prueba de extremo a extremo | < 1 min al responsable de datos y al paciente | Supuesto |
| Integridad de la auditoría | Alterar una fila ya sellada y recalcular contra el WORM | Detección en la siguiente verificación (diaria) con 0 falsos negativos | Supuesto |
| Ventana sin sellar | Métrica del sellador | ≤ 60 s en operación normal; alerta si supera 5 min | Supuesto |
| Contención de la auditoría | Carga con 10.000 consultas simultáneas | Sin degradación de la latencia de escritura de la HC frente a la línea base sin auditoría (> 5 % se investiga) | Supuesto de carga de la plataforma |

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
