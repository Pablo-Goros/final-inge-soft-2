# Identidad y control de acceso

## Contexto

La funcionalidad 6 (definida por el equipo) pide identificar qué paciente y
qué profesional participan en cada consulta, controlar sus permisos y
habilitar al personal autorizado de las farmacias adheridas para verificar
la firma de las recetas en el portal. Este control cubre historia clínica,
estudios, prescripción y validación. La plataforma atiende bajo demanda y
asigna un solo médico a cada pedido. La farmacia se ocupa de la entrega del
medicamento y de su registro.
[Requisitos de producto](../../requisitos-de-producto.md).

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

### Carga de referencia

Se toman **200 consultas activas simultáneas** en el pico, con una conexión
del paciente y una del médico por consulta. La adopción inicial supone
700.000 consultas completadas al año y 10 minutos de duración media.
La espera, los ingresos al portal de farmacias y las reconexiones se
consideran por separado. Para dimensionar autenticación y auditoría falta
estimar las llegadas por franja, las validaciones de farmacia y la frecuencia
de las operaciones que se auditan.
[Carga acordada](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación).

### Principio rector

**El proveedor de identidad (IdP) autentica la cuenta. El núcleo clínico
emite el token que autoriza acciones en una consulta asignada.** Los
servicios validan localmente ese token y aplican sus políticas con el estado
vigente de la consulta. La caída del IdP impide nuevos inicios de sesión.
Las consultas que ya tienen credenciales vigentes pueden continuar. Cada
registro externo afecta las operaciones que requieren sus datos, como el
alta federada o la verificación de matrícula para emitir una receta.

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
| **A4. RBAC + token de consulta + OPA en proceso** | Evalúa las políticas sin consultar un motor remoto. Las políticas se prueban en CI. Si cae el IdP, una consulta con token vigente puede seguir. | Hay que diseñar la revocación del token, su ligadura al cliente y qué pasa cuando el servicio desconoce el estado de la consulta. |
| **A5. Consentimiento explícito por alcance (OAuth delegado)** | Da al paciente control sobre los permisos que otorga. | Requiere que el paciente pueda dar su consentimiento. Complementa a A4. |

### Momento del acceso clínico

La [admisión](admision-y-recuperacion-de-consultas.md#comportamiento)
distingue una reserva temporal para un solo médico de la confirmación de
la consulta tras el primer intercambio cifrado entre los participantes.
Los dos necesitan permiso para establecer los medios durante la reserva.
Para la lectura de la historia clínica del paciente se compararon estas
alternativas:

| Acceso al historial | Beneficio | Costo |
| --- | --- | --- |
| Al reservar el pedido para el médico | El profesional puede revisar antecedentes mientras se prepara la sala. | Se accede a datos clínicos aunque la llamada falle o la reserva venza. Hay que auditar y revocar ese acceso si la consulta no se confirma. |
| **Al confirmar la consulta (elegida)** | El acceso se limita a consultas que llegaron a establecer medios cifrados. | El médico empieza a revisar el historial cuando la llamada ya está en curso. |

El permiso ordinario se revoca al cerrar la consulta o si el médico pierde
su autorización. Los permisos para completar operaciones pendientes tienen
un alcance propio.

También se evaluó un acceso de emergencia (*break-glass*) con motivo,
auditoría y revisión posterior. Se descarta para el alcance actual. La
consulta confirmada establece qué médico atiende al paciente y delimita
cuándo puede leer su historial. Un motivo de urgencia por sí solo no
amplía ese permiso.

### Farmacias adheridas

El personal autorizado entra al portal de farmacias para verificar la firma.
Escanea el QR que presenta el paciente o, si el código es ilegible, ingresa
la CUIR y el DNI. Ambos caminos requieren una cuenta autenticada y
vinculada a una farmacia habilitada.
[Registro y validación](registro-y-validacion-de-recetas.md#elección).

| Alternativa | Ventajas | Desventajas |
| --- | --- | --- |
| **F1. Usuario farmacéutico con MFA cualquiera (TOTP)** | Sin infraestructura extra. | El TOTP admite *phishing* en tiempo real. |
| **F2. mTLS por establecimiento + usuario con MFA** | Autentica el equipo y la persona. Usa la PKI propia de la [protección del tráfico](proteccion-del-trafico.md). | Hay que emitir, renovar y revocar certificados para miles de establecimientos. Un certificado vencido o revocado por error impide validar recetas "al instante". No frena el *malware* en la PC del mostrador. |
| **F3. WebAuthn obligatorio en el portal** | El autenticador está ligado al origen y el mostrador puede usar el portal sin gestionar certificados por equipo. | Cada usuario necesita un autenticador compatible, como una passkey o una llave FIDO2. |

### Auditoría

| Alternativa | Ventajas | Desventajas |
| --- | --- | --- |
| **U1. Tabla común en la base clínica, en la misma transacción** | No se pierden eventos y es simple. | Un DBA o un atacante con acceso puede alterarla sin dejar rastro. |
| **U2. immudb aparte (PR-003, §4.2.5)** | Pruebas criptográficas de inclusión y consistencia. | Es otro motor con estado que operar y replicar. La escritura en dos bases obliga a usar *outbox* o a asumir pérdidas. No se encontró una norma que exija pruebas verificables por terceros más allá de un anclaje externo. |
| **U3. Tabla *append-only* con cadena de hashes por partición, dentro de la transacción, y anclaje cada 5 min** | Detecta alteraciones fila a fila. | Bloquea la cabeza de la cadena hasta el commit de la transacción clínica. En el pico, la latencia de la HC depende de transacciones de otros pacientes de la misma partición. |
| **U4. Fila *append-only* en la misma transacción + sellado Merkle por lotes + raíz firmada y copiada a WORM en el otro sitio** | La operación y su auditoría se confirman juntas en operación normal. El sellado queda fuera de la transacción clínica. | Agrega un proceso sellador por sitio. La protección de las filas depende de cuándo se sellan y se conserva su raíz firmada. |
| **U5. *Event sourcing* de todo el dominio** | Auditoría inherente. | Desproporcionado como solución de auditoría. Se evalúa en la [historia clínica](historia-clinica-alcance-y-persistencia.md). |

## Elección

**Elección del bloque de Seguridad.** I5 para identidad, A4 con
consentimiento por consulta para autorización, F3 para farmacias y U4 para
auditoría. El médico asignado puede leer la historia clínica del paciente
**desde que el núcleo confirma la consulta**. Al cierre se revoca el
permiso ordinario y se habilitan solo las operaciones acotadas que se
describen en [permisos posteriores al cierre](#permisos-posteriores-al-cierre).
El permiso de lectura exige una consulta confirmada y abierta. El diseño
prescinde de un acceso excepcional de emergencia (*break-glass*).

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
>   - Consentimiento por consulta y fallo cerrado ante permisos
>     insuficientes o falta de auditoría. La lectura por el médico se
>     limita a la consulta confirmada y abierta a la que está asignado.
> - **Farmacias:**
>   - Cuenta individual con WebAuthn para el personal autorizado del
>     portal, vinculada a su farmacia adherida y habilitada. La validación
>     en REFES y el proceso de alta y baja quedan por confirmar.
>   - El permiso se limita a verificar recetas presentadas al portal y
>     conocer el resultado autorizado para esa operación.
> - **Auditoría:**
>   - En operación normal, fila *append-only* en la misma transacción que
>     la operación.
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
  - *Resolución propuesta:* se liga al cliente con DPoP (RFC 9449,
    conocimiento general) en las APIs clínicas. La señalización también
    verifica una prueba al establecer cada conexión WSS, según la
    [propuesta de balanceo](balanceo-de-senalizacion.md). El SFU acepta las
    altas que autoriza la señalización. Los dispositivos verifican aparte
    la identidad del par para el cifrado de medios.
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
  - El mTLS en el mostrador solo agrega un modo de falla (certificado
    vencido → no se valida "al instante") y costo de operación por
    establecimiento.
  - La propuesta exige WebAuthn. Si se confirma la integración con REFES,
    una baja del establecimiento debe suspender la autorización de su
    personal en el portal. Las integraciones entre sistemas quedan fuera
    del alcance acordado para las farmacias.
- **Esquema de auditoría.** También hubo concesiones cruzadas: S aceptó U3 y
  R aceptó el Merkle por lotes. Se decidió por la carga:
  - U3 bloquea la cabeza de la cadena en cada transacción clínica y puede
    hacer que unas consultas esperen a otras. Se comparará con U4 bajo la
    carga acordada, incluidas las ráfagas de operaciones auditadas.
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
  - La caché de matrículas permitiría continuar la prescripción ante una
    caída breve de REFEPS si el equipo confirma la política de verificación.
  - Ningún componente de autorización agrega un salto de red.
- **Confidencialidad (PR-001, p. 2; Ley 26.529, a verificar):**
  - El médico asignado puede leer el historial del paciente entre la
    confirmación y el cierre mientras conserve su autorización. Una sala
    que falla durante la admisión no expone el historial al médico reservado.
    Cada lectura requiere autorización y auditoría.
  - Esto cierra la IDOR que dejaría RBAC solo y responde a la crítica de
    PR-007 con un control de acceso concreto.
- **Integridad de la auditoría:**
  - En operación normal, la operación clínica y la auditoría se registran
    juntas. En modo de solo lectura, el acceso del médico al historial de
    teleconsultas propias requiere un evento de auditoría duradero antes
    de entregar el dato, según la [regla de lectura degradada](#lectura-degradada-del-historial).
  - El sello firmado y conservado por separado permite detectar cambios
    posteriores en los registros que cubre.
- **Rendimiento:**
  - La validación local de JWT, la evaluación de OPA en proceso y la
    verificación DPoP no agregan una consulta de red al IdP. Se mide su
    costo con la carga acordada.
  - Sellar por lotes evita que cada operación clínica espere a que se
    firme la raíz de auditoría.
- **Solo IaaS (PR-001, p. 1).** La propuesta opera los componentes de
  identidad, autorización y auditoría en infraestructura propia. Mi
  Argentina, RENAPER, REFEPS y REFES se evalúan como integraciones con el
  Estado.

## Flujo de punta a punta: ingreso a la consulta

Complementa la [admisión de consultas](admision-y-recuperacion-de-consultas.md)
y la [asignación de servidores de medios](asignacion-de-servidores-de-medios.md).
La autorización para establecer medios se vincula al intento de admisión.
El acceso clínico se evalúa por separado según el estado de la consulta.

1. **Autenticación.**
   - El paciente o el profesional inicia sesión en Keycloak con OIDC
     (Authorization Code + PKCE) y su credencial local con MFA.
   - Keycloak emite un token de acceso corto (5 min, supuesto) con rol,
     matrícula y jurisdicción como *claims*.
2. **Cola y asignación.**
   - El paciente solicita atención y espera en la cola por orden de llegada.
     Mientras espera, su sesión lo identifica para gestionar su propio
     pedido. Estar en la cola no otorga al médico acceso a su historia
     clínica ni a sus estudios.
   - El paciente puede autorizar por separado la consulta de antecedentes
     en la Red Nacional para esa atención. La precarga puede comenzar
     durante la espera. El médico asignado puede acceder a los datos
     autorizados cuando la consulta se confirma.
   - Cuando varios médicos intentan tomar el mismo pedido, el servicio
     concede una sola reserva. Comprueba la identidad de ambos
     participantes y que la matrícula del profesional cumpla la política
     de verificación. Registra el consentimiento por consulta por separado.
3. **Autorización de medios durante la reserva.** El núcleo clínico firma
   una autorización para cada participante, ligada a su clave pública
   DPoP y al intento de admisión. Es válida mientras dure la reserva y
   permite preparar la llamada. Los permisos clínicos se evalúan por
   separado.
4. **Señalización y confirmación.** La señalización valida la autorización
   de medios y la prueba del cliente. Los dispositivos comprueban de forma
   independiente la asignación de ambos participantes, según la
   [propuesta de cifrado](proteccion-del-trafico.md). El núcleo confirma la
   consulta tras el primer intercambio cifrado en ambos sentidos mientras
   la reserva siga vigente. Si vence la reserva, esa autorización deja de
   servir para ingresar a la sala.
5. **Acceso a datos clínicos.**
   - Tras confirmar la consulta, el núcleo emite el token clínico ligado
     al usuario, la consulta y la clave DPoP, con permisos acotados al rol.
     La lectura del historial se habilita al médico asignado para el
     paciente de esa consulta. El núcleo registra la emisión en auditoría.
   - Cada pedido a las APIs de HC, estudios o recetas lleva el token y una
     prueba DPoP.
   - El servicio valida la firma, el vencimiento, la prueba DPoP y que la
     consulta no esté en la lista local de revocadas.
   - OPA evalúa el rol, el estado confirmado de la consulta y el alcance
     del recurso del paciente. La vigencia del token se alinea con el
     plazo de reconexión. El cierre revoca el acceso aunque el token siga
     vigente.
   - En operación normal se registra la auditoría en la misma transacción
     y se entrega el dato después de confirmarla.
   - Los estudios se sirven con URL firmadas de vida corta (minutos).
6. **Receta.** Al emitirla, se revalida la matrícula contra REFEPS según la
   política propuesta. El uso de una caché de hasta 24 h durante una caída
   queda sujeto a confirmar qué verificación se exige. La firma sigue la
   [custodia de claves](custodia-de-claves-y-firma-de-recetas.md).
7. **Reconexión y cierre.**
   - Al reconectar desde la cola se verifica la titularidad del pedido y el
     plazo de 2 minutos de retención. Al reconectar a una consulta
     confirmada se verifica que siga abierta, que el participante conserve
     su autorización y que siga dentro de los 5 minutos desde la
     interrupción. Al vencer el plazo se cierra el pedido o la consulta.
     [Requisitos de reconexión](../../requisitos-de-producto.md#alcance-acordado).
   - El servicio de consultas marca la consulta como cerrada y publica el
     evento. Cada servicio agrega `consulta_id` a su lista local de
     revocadas.

### Permisos posteriores al cierre

Al cerrar la consulta, el permiso general deja de ser válido. El médico
original puede solicitar una autorización nueva para una tarea concreta
si su cuenta sigue habilitada. El núcleo comprueba el médico, la consulta,
la operación y el plazo aplicable con la hora del servidor. El permiso se
liga a la clave DPoP del cliente. Los dos permisos permiten completar la
tarea sin volver a abrir el historial ni los estudios.

| Tarea | Alcance del permiso | Comportamiento |
| --- | --- | --- |
| **Firmar una receta pendiente** | Solo el prescriptor autorizado, la receta en `pendiente_firma` y el documento que ya quedó registrado | Puede retomar la firma de ese mismo documento. Cambiar el contenido, crear otra receta o usar el permiso para otra receta queda fuera de alcance. Si se perdió la respuesta anterior, primero se recupera el estado del trámite para evitar una segunda emisión. |
| **Registrar una observación diferida** | Solo el médico que atendió y solo para agregar una observación de la bandeja a esa consulta | Se admite el envío aunque el servidor no lo hubiera recibido antes del cierre. Se guarda como entrada diferida, con la hora de recepción del servidor y la hora de autoría declarada por separado. El reintento con el mismo identificador y contenido devuelve el resultado existente. Si cambia el contenido con el mismo identificador, se rechaza. |

Restringir el envío de observaciones a las que el servidor ya recibió
dejaría afuera lo que el médico completó durante un corte. Dar acceso
general después del cierre habilitaría lecturas y operaciones que la tarea
no requiere. El envío diferido conserva la observación y deja claro cuándo
se registró. La hora declarada por el dispositivo se conserva como dato
de contexto y queda fuera de la verificación de autorización. Cada
operación confirmada conserva su auditoría.

**Ambas tareas tienen un plazo de 24 h desde el cierre de la consulta
registrado por el servidor.** El núcleo comprueba ese límite al emitir el
permiso y al recibir la operación. Un permiso nuevo nunca vence después
del límite original. Cumplidas las 24 h, se rechazan nuevos envíos de
observaciones y nuevos intentos de firma con estos permisos.
Si una observación queda sin incorporar, la bandeja local informa al
médico y conserva el borrador cifrado hasta su descarte explícito.
Si se perdió la confirmación de un envío anterior, el médico que lo
intentó puede consultar solo el resultado asociado a su identificador.
Los datos de la historia clínica se rigen por los permisos de consulta
confirmada y abierta. El seguimiento de una observación vencida se
registra como una entrada nueva en una atención posterior confirmada.
[Bandeja de salida](adaptacion-a-conectividad-limitada.md#f3-bandeja-de-salida) ·
[Seguimiento de observaciones vencidas](historia-clinica-alcance-y-persistencia.md#seguimiento-de-observaciones-vencidas).

La plataforma todavía puede consultar el resultado de un pedido de firma
enviado dentro del plazo. El paciente y el prescriptor reciben el aviso
correspondiente al confirmarse el resultado, según la
[regla de vencimiento de recetas](custodia-de-claves-y-firma-de-recetas.md#receta-pendiente-al-vencer-el-plazo).

### Lectura degradada del historial

Si la base clínica queda en solo lectura, el médico asignado puede
consultar en la réplica el historial de las teleconsultas propias de ese
paciente. El acceso requiere una consulta confirmada y abierta, la
verificación del permiso vigente y la confirmación del registro de
auditoría diferida por el **quórum de JetStream del sitio sobreviviente**
(dos de las tres réplicas locales) antes de enviar los datos. Si falla la
verificación del permiso o el registro de auditoría, se deniega la lectura.

El registro se replica entre sitios de forma asíncrona. Si también se
pierde el sitio sobreviviente antes de que llegue la copia, el evento
puede perderse. Se acepta este riesgo para mantener la lectura durante
la caída de un sitio. Cuando se recupera la escritura en la base clínica,
los eventos pendientes se vuelcan por identificador y se incluyen en el
siguiente sello Merkle.
[Continuidad del bus entre sitios](despliegue-geografico-y-continuidad.md#justificación).

La interfaz muestra que el historial puede estar incompleto y la fecha y
hora hasta las que está actualizada la copia. Esto conserva contexto para
la atención durante el corte. Esperar una copia al día evitaría mostrar
un historial incompleto, a cambio de suspender el acceso durante la falla.
[Historia clínica](historia-clinica-alcance-y-persistencia.md#fallas-y-respuesta).

### Fallas y respuesta

| Falla | Respuesta |
| --- | --- |
| Keycloak cae en un sitio | El otro colocation atiende los logins. Las consultas en curso siguen con el token de consulta y el JWKS cacheado. |
| Keycloak cae en ambos sitios | No se pueden iniciar sesiones nuevas. Las consultas con autorización vigente siguen mientras sus demás dependencias estén disponibles. |
| Mi Argentina no responde | Solo se frenan las altas federadas. El login se hace con la credencial local. |
| REFEPS no responde | Si se admite la caché de hasta 24 h, se registra el uso de una verificación vigente. Sin una verificación admisible, se bloquea la emisión de la receta y la llamada puede continuar. |
| Se da de baja una farmacia adherida | Se retira el permiso de validación a las cuentas de ese establecimiento. |
| Base clínica en solo lectura | El médico puede consultar el historial propio de la plataforma según la [regla de lectura degradada](#lectura-degradada-del-historial). Para farmacias rige la [propuesta de validación de recetas](registro-y-validacion-de-recetas.md#fallas). Las escrituras clínicas esperan al primario. |
| La operación no puede registrar su auditoría | Se niega la operación protegida. La consulta por video puede continuar. |
| El sellador o el WORM no están disponibles | Las filas se siguen insertando y se sellan al recuperarse. Se alerta cuando la ventana sin sellar supera los 5 min (supuesto). |
| Roban el token de consulta | Sin la clave DPoP, el token no sirve en las APIs clínicas. Además está acotado a una consulta y se revoca al cerrarla. |
| Un profesional intenta abrir una HC sin una consulta confirmada y abierta con ese paciente | Se rechaza el acceso con 403, incluso si el profesional solicita una excepción por urgencia. |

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
  alertas si se confirma su disponibilidad para la plataforma. Queda por
  verificar qué datos se pueden consultar, en qué condiciones y con qué
  política ante una caída.
- **Personal del portal de farmacias:** necesita un autenticador WebAuthn.
  Hace falta un proceso de alta, baja y recuperación de la credencial con
  verificación de identidad y vínculo al establecimiento.
- **Auditoría:**
  - El rol de la aplicación solo tiene `INSERT` y un *trigger* rechaza los
    `UPDATE` y `DELETE`.
  - Hay un proceso sellador por sitio y un *bucket* WORM de Ceph RGW con
    *Object Lock* en modo *compliance* en el otro colocation, con credenciales
    propias. Si la [historia clínica](historia-clinica-alcance-y-persistencia.md)
    elige otro motor, la fila de auditoría debe seguir yendo en la misma
    transacción.
  - Retención de 10 años o más (Ley 26.529, a verificar).
- **Riesgo aceptado:** la auditoría detecta alteraciones, pero no las impide.
  Un atacante con control total puede reescribir las filas no selladas
  (unos 60 s) sin que se note.
- **Riesgo a evaluar:** si se admite una caché REFEPS de hasta 24 h, una baja
  puede tardar en reflejarse. La propuesta registra cuándo se hizo la última
  verificación y cuándo se autorizó con datos de la caché.
- **Dependencias:**
  - [Plataforma de infraestructura](plataforma-de-infraestructura.md): los
    sitios.
  - [Protección del tráfico](proteccion-del-trafico.md): la identidad de
    los dispositivos para el cifrado de medios, la PKI y el mTLS interno.
  - [Custodia de claves](custodia-de-claves-y-firma-de-recetas.md): las
    claves de firma.
  - [Registro y validación de recetas](registro-y-validacion-de-recetas.md):
    autorización de la cuenta del portal y auditoría de la verificación.
  - [Acceso y visualización de estudios](acceso-y-visualizacion-de-estudios.md):
    las URL firmadas y la elección de Ceph RGW para el almacenamiento de
    objetos.

## Verificación

| Qué se mide | Cómo | Umbral | Origen |
| --- | --- | --- | --- |
| Latencia agregada por la autorización (JWT + DPoP + OPA) en el acceso a la HC | Trazas por pedido | p99 < 2 ms | Supuesto |
| Emisión de la autorización de medios desde que la reserva está habilitada | Trazas, con la espera en cola medida por separado | p95 < 3 s | Supuesto |
| Continuidad sin IdP | Apagar Keycloak en ambos sitios con 200 consultas activas y tokens vigentes | 0 consultas activas cortadas por la caída del IdP | PR-001, p. 2 y carga acordada |
| Continuidad sin registros externos | Simular indisponibilidad de Mi Argentina y REFEPS | Las consultas en curso siguen. La emisión aplica la política de matrícula vigente o se bloquea si no puede verificarla | PR-001, p. 2 y política propuesta |
| Asignación y alcance del acceso | Dos médicos intentan tomar el mismo pedido. Probar lectura con un médico no asignado y con un token de consulta cerrada | Una sola asignación. Se rechazan las lecturas no autorizadas por la vía ordinaria | Requisitos de producto y PR-007 |
| Lectura del historial durante la admisión | Probar con el médico asignado durante una reserva, tras confirmarla y en un intento que vence sin confirmarse | Se pueden establecer medios durante la reserva. La lectura se rechaza hasta la confirmación y si vence la reserva. Tras confirmar, el médico asignado puede leer solo el historial del paciente de esa consulta y la lectura queda auditada | Elección y mínimo privilegio |
| Lectura con una réplica atrasada | Retrasar la réplica y consultar con permiso vigente, con permiso revocado y con JetStream sin confirmar la auditoría | Solo el médico asignado a una consulta confirmada y abierta recibe datos si se verifica su permiso y se confirma el registro de auditoría. La respuesta informa hasta cuándo está actualizada la copia | Elección |
| Auditoría de lecturas en el sitio sobreviviente | Aislar el otro sitio, consultar con y sin quórum local en JetStream y restablecer la base clínica | Con quórum se registra el evento antes de devolver los datos. Al recuperar la escritura, cada evento se incorpora y se sella una sola vez. Si falta el quórum, se deniega la lectura | Elección |
| Firma de receta tras el cierre | Retomar una receta pendiente. Probar con otro médico, otro documento, un permiso vencido y una respuesta perdida | Solo se puede firmar el documento pendiente autorizado. No se duplica la emisión ni se habilita leer el historial | Elección y requisitos de producto |
| Registro diferido tras un corte | Cerrar la consulta con una observación en la bandeja que el servidor todavía no recibió. Reconectar y repetir el envío dentro y fuera del plazo | El médico original registra una sola entrada diferida y auditada. El mismo identificador con contenido distinto se rechaza. Se rechazan los permisos vencidos y la lectura del historial | Elección y continuidad |
| Límite de permisos de cierre | Solicitar y usar ambos permisos justo antes de las 24 h y al cumplirse las 24 h desde el cierre registrado | Dentro del plazo se aplican los permisos por tarea. Al cumplirse el plazo se rechaza tanto la emisión de permisos como nuevos envíos o intentos de firma | Elección del bloque de Seguridad |
| Resultado de un envío anterior al vencimiento | El médico que hizo el envío y otro profesional consultan el resultado con el mismo identificador después de las 24 h | Solo el autor del envío puede consultar su resultado. La consulta del resultado no devuelve contenido clínico ni agrega una entrada | Elección |
| Permisos del portal | Probar la validación con cuentas de establecimientos activos y dados de baja. Intentar acceder a la historia clínica con una cuenta del portal | Solo valida el personal autorizado de una farmacia habilitada. La cuenta del portal no accede al historial clínico | Requisitos de producto y alcance de F3 |
| Token robado | Prueba de reenvío del token sin la clave DPoP | 100 % rechazado | Supuesto |
| Lectura por urgencia fuera de consulta | Un médico autenticado intenta abrir un historial sin una consulta confirmada y abierta con ese paciente | Se deniega la lectura y el intento queda registrado | Elección del bloque de Seguridad |
| Integridad de la auditoría | Alterar una fila ya sellada y recalcular contra el WORM | Detección en la siguiente verificación (diaria) con 0 falsos negativos | Supuesto |
| Ventana sin sellar | Métrica del sellador | ≤ 60 s en operación normal; alerta si supera 5 min | Supuesto |
| Contención de la auditoría | Carga con 200 consultas activas y ráfagas de escrituras, lecturas y validaciones auditadas | Medir la latencia de escritura de HC con y sin el sellado por lotes. El margen aceptable y el perfil de ráfagas quedan por acordar | Carga acordada y objetivo de rendimiento |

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
