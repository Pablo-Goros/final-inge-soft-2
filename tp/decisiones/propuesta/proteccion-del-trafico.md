# Protección del tráfico

## Contexto

La consigna exige "protección absoluta del tráfico contra intercepciones",
"cero fluctuación" y "operación continua ininterrumpida ... en zonas remotas"
(PR-001, p. 2), y prohíbe los servicios gestionados de la nube (PR-001,
p. 1). Por eso no se usan KMS, CA gestionada ni VPN gestionada. El
antecedente de Clases Virtuales se limitaba a "TLS + DTLS-SRTP" con un SFU
que descifraba (PR-004, pp. 13 y 32).

La [propuesta de topología](topologia-de-transmision-de-video.md) prevé un
SFU (*Selective Forwarding Unit*), un servidor que recibe los flujos de los
participantes y elige qué reenviar. En una llamada P2P (*peer to peer*), los
dispositivos son los extremos de la conexión de medios, incluso si un relay
TURN reenvía los paquetes entre ellos. Este documento define la propuesta de
seguridad para la topología con SFU y sus condiciones de verificación.
También se decide la red interna que delegaron la
[plataforma](plataforma-de-infraestructura.md), la
[descomposición](descomposicion-del-sistema.md) y la
[identidad](identidad-y-control-de-acceso.md).

La wiki no trata seguridad. El fundamento técnico es **conocimiento
general**, a verificar: RFC 9605 (SFrame), RFC 9420 (MLS), RFC 6184
(H.264/RTP), RFC 6464 y documentación de mediasoup.

La [carga de referencia acordada](../../requisitos-de-producto.md#carga-de-referencia-y-recuperación)
es de hasta 200 consultas activas simultáneas en el pico, cada una con
una conexión del paciente y una del médico.

### Modelo de amenazas

| Adversario | Protección |
|---|---|
| Red (ISP, Wi-Fi, IXP, enlaces internacionales) | DTLS-SRTP + SFrame; TLS 1.3; WireGuard entre sitios |
| SFU, coturn, hipervisor de la IaaS o nodo de borde comprometido | SFrame: las claves solo existen en los clientes |
| Señalización comprometida que inyecta una clave o un miembro | MLS con credenciales de una CA propia en el HSM y raíz fijada en el cliente |
| Movimiento lateral dentro de un sitio | mTLS en todo servicio, más filtrado de red |
| Certificado público mal emitido para un dominio propio | Registros CAA y monitoreo de Certificate Transparency |
| **Fuera de alcance:** dispositivo del usuario comprometido; interno que controla a la vez la CA y el aviso al usuario | Se mitiga con separación de funciones y auditoría |
| **Residual aceptado:** tamaño y tiempo de los paquetes (Opus VBR/DTX revelan cuándo hay voz), IP y horarios | Retención corta; sin relleno, para no gastar ancho de banda en zonas remotas |

## Alternativas

### Topología y protección de medios

| Alternativa | Topología | Ventajas y costos |
|---|---|---|
| DTLS-SRTP por tramo | SFU | Permite al servidor adaptar y medir flujos por tramo con menos integración en el cliente. El SFU puede leer los medios. **Descartada para el criterio de seguridad**. |
| DTLS-SRTP entre dispositivos, con TURN cuando haga falta | P2P | Protege la llamada de a dos frente al relay. Los dispositivos adaptan la calidad y el relay carece de las funciones de medios de un SFU. **Alternativa si se reabre la topología**. |
| **SFrame sobre DTLS-SRTP** | SFU | Los dispositivos protegen los cuadros y el servidor puede usar los metadatos necesarios para reenviar. Requiere verificar transformaciones, códecs y adaptación con los clientes soportados. **Elegida en la propuesta de seguridad**. |
| Formato propio de cifrado por cuadro, por ejemplo sobre AES-GCM | SFU | Permite ajustar el formato a los clientes. El equipo debe especificar y revisar el uso de claves, contadores y protección contra repetición. **Descartada**. |

SFrame es el formato de cifrado por cuadro. Se puede aplicar mediante
transformaciones de WebRTC sobre medios codificados, o con soporte nativo
cuando exista en los clientes elegidos. Son dos formas de integrar el mismo
mecanismo. La matriz de clientes y códecs queda por verificar.
[RFC 9605, §§3–4](https://www.rfc-editor.org/rfc/rfc9605.html#section-3) ·
[WebRTC Encoded Transform](https://www.w3.org/TR/webrtc-encoded-transform/).

### Distribución de claves

| | Ventajas | Desventajas |
|---|---|---|
| Clave por sala generada por un servidor | Simplifica el inicio de la llamada | El servidor conoce la clave de medios. **Descartada** |
| **MLS (RFC 9420), con derivación de claves SFrame por época** | Estandariza el intercambio autenticado y la renovación de claves. SFrame especifica cómo usar MLS | Requiere integrar la biblioteca en los clientes y coordinar las actualizaciones del grupo. **Elegida en la propuesta de seguridad** |
| Canal autenticado entre dos dispositivos | Adecuado para el caso 1 a 1 si ya existe ese canal. Cada emisor envía su clave SFrame por el canal seguro | Sin ese canal, hay que incorporar un protocolo autenticado y resolver su integración con la identidad de la consulta y el cambio de dispositivo |
| Frase compartida | Trivial | Inusable para pacientes. **Descartada** |

### Claves ante una reconexión

| Política | Consecuencia |
|---|---|
| Renovar ante todo corte | Agrega un intercambio de claves incluso cuando solo cambió la red. Puede demorar la recuperación de medios. |
| Guardar el estado para continuar incluso si se reinicia la aplicación | Puede acelerar el retorno. Requiere persistir claves y contadores de manera segura y evitar que una restauración vuelva a usar el mismo estado. |
| **Conservar el estado durante un corte de red y renovar cuando se pierde** | Permite retomar con las claves vigentes si se mantienen los dos dispositivos, su autorización y el estado criptográfico. Ante pérdida del estado o cambio de dispositivo, primero se vuelven a autenticar los extremos y se acuerdan claves nuevas. **Elegida en la propuesta de seguridad**. |

### Adaptación de video con cifrado activo

La [adaptación por sentido](../../requisitos-de-producto.md#4-calidad-y-continuidad-del-video)
está acordada. Para el borrador se toma **un flujo de video por emisor**, de
acuerdo con la [propuesta de Videollamadas](adaptacion-a-conectividad-limitada.md#elección).
Cada dispositivo ajusta la calidad que envía y el SFU reenvía el flujo
cifrado. Se conservan las alternativas de varias capas para el caso en que
las pruebas de adaptación o recuperación justifiquen reconsiderarlas.

| Condición | Opción | Consecuencia |
|---|---|---|
| Cada dispositivo puede adaptar lo que envía dentro de los objetivos de calidad | **Un flujo por emisor**, elegido para el borrador | Simplifica la integración y evita enviar varias calidades en paralelo. El SFU no puede saltar a una capa que ya esté recibiendo. |
| El SFU debe conmutar capas | **Varias capas con metadatos en RTP** | Es la primera opción para conmutar capas. Mantiene cifrado el cuadro completo si los clientes y el SFU pueden producir, reenviar e interpretar los metadatos necesarios. |
| El SFU debe conmutar capas y los metadatos RTP disponibles resultan insuficientes | **VP8 con prefijo técnico visible y autenticado** | Permite evaluar si el SFU reconoce cuadros clave sin acceder al resto del cuadro. Acopla el formato a VP8. Se admite como candidato solo si aporta una mejora medible y se verifica la compatibilidad y la integridad del prefijo. |

El [RFC 9605, §§6.1 y 9.4](https://www.rfc-editor.org/rfc/rfc9605.html#section-6.1)
describe el reenvío selectivo y los metadatos autenticados. El
[análisis de VP8 del grupo SFrame](https://datatracker.ietf.org/meeting/109/materials/slides-109-sframe-video-payloads-usage-with-sframe-00.pdf#page=2)
documenta el problema técnico del prefijo. Queda por verificar la
combinación de clientes, códec y SFU con el flujo elegido.

### Protección contra la sustitución

| | Ventajas | Desventajas |
|---|---|---|
| **Credencial X.509 por dispositivo**, de una intermedia de medios en el HSM, emitida tras MFA + DPoP | La señalización no puede fabricar credenciales | Si se compromete la CA, cae la propiedad |
| Verificación manual obligatoria | No depende de la plataforma | Inviable para pacientes y emergencias. **Descartada** como base |
| Prueba de inclusión verificada por el cliente | Detecta una emisión maliciosa aunque se suprima el aviso | Más trabajo en el cliente; el sellado cada 60 s demora la primera alta. **Evolución prevista** |

### Grabación

Sin grabación (**G0**); grabación en servidor con clave depositada (rompe el
E2EE, **descartada**); grabación local del médico (video sensible fuera de la
HC, **descartada**); grabador como miembro MLS visible en colocation, con
consentimiento (**G3**).

### Red interna

| | Ventajas | Desventajas |
|---|---|---|
| **OpenBao PKI + mTLS nativo** | OpenBao ya está en la plataforma; todos los componentes soportan TLS | Hay que configurar TLS en cada componente (plantillas Ansible) |
| step-ca con ACME | Simple | Un componente más |
| Malla (Istio/Linkerd) | mTLS automático | Solo cubre Kubernetes; deja afuera SFU, BD y HSM; un *sidecar* por salto |
| SPIFFE/SPIRE | Identidad atestiguada | Otro plano de control crítico |
| **WireGuard entre sitios** | Mínimo, en kernel, reconecta rápido | Claves estáticas: se rotan desde OpenBao |
| IPsec IKEv2 (strongSwan) | Usa certificados de la PKI | Más complejo; solo si el operador lo exige |

## Elección

### Criterio de cifrado de medios

El borrador exige **cifrado de extremo a extremo para el audio y el video
de todas las videollamadas**. Los dispositivos del paciente y del médico
son los únicos autorizados a descifrar el contenido. Los servidores de
medios reenvían los flujos cifrados en operación habitual, en reserva y en
desborde. Ante la pérdida total de la conexión IP, la consulta se pausa y
puede retomar dentro de su plazo. El perfil del borrador prescinde de
respaldo telefónico.
[Requisitos de producto](../../requisitos-de-producto.md#4-calidad-y-continuidad-del-video) ·
[Adaptación](adaptacion-a-conectividad-limitada.md#elección).

### Mecanismo elegido por el bloque de seguridad

Para la topología propuesta con SFU se elige **SFrame sobre DTLS-SRTP y
MLS para el acuerdo autenticado de claves**. Esta combinación conserva
las funciones del SFU y usa un mecanismo estándar para acordar y renovar
las claves entre dispositivos. A cambio, requiere integrar MLS en los
clientes y comprobar en preproducción la compatibilidad por dispositivo,
códec y navegador, la adaptación por sentido y la recuperación durante
una rotación. Los clientes necesitan soporte para transformar cuadros
codificados. [WebRTC Encoded Transform](https://www.w3.org/TR/webrtc-encoded-transform/).

La señalización entrega los mensajes de MLS. La autoridad de certificación
acredita la identidad del dispositivo. Cada extremo verifica la credencial
del otro y contrasta su identidad con la asignación de paciente y médico
autorizada por el núcleo clínico para esa consulta. Esa autorización debe
poder verificarse con independencia de la señalización. Los dispositivos
derivan localmente las claves SFrame y cada emisor cifra con una clave
propia.
[RFC 9605, §5.2](https://www.rfc-editor.org/rfc/rfc9605.html#section-5.2) ·
[RFC 9420, §5.3](https://www.rfc-editor.org/rfc/rfc9420.html#section-5.3) ·
[RFC 9420, §8.5](https://www.rfc-editor.org/rfc/rfc9420.html#section-8.5).

**La reconexión de red conserva las claves vigentes** dentro del plazo de
reconexión de la consulta, si ambos dispositivos siguen autorizados y
conservan su estado de cifrado, incluidos los contadores y el estado de
recepción. Esto aplica a un cambio entre Wi-Fi y datos móviles o al cambio
de SFU. Si se pierde el estado, se reemplaza un dispositivo o cambia la
autorización, se valida de nuevo la participación y se usan claves nuevas
antes de reanudar los medios. No se restaura el estado de medios desde el
disco tras reiniciar la aplicación. La cadencia de rotación periódica es
independiente de la reconexión y queda por validar.
[RFC 9605, §9.1](https://www.rfc-editor.org/rfc/rfc9605.html#section-9.1) ·
[Requisitos de reconexión](../../requisitos-de-producto.md#alcance-acordado).

### Parámetros técnicos por verificar

> - **Medios.** SFrame (AES-128-GCM) sobre DTLS-SRTP y Opus como candidato
>   de audio. El perfil de video depende de la decisión de adaptación.
>   - No se negocia la extensión de nivel de audio (RFC 6464).
> - **Claves.** MLS (suite `MLS_128_DHKEMX25519_AES128GCM_SHA256_Ed25519`)
>   con la señalización como *Delivery Service* no confiable.
>   - Credencial X.509 de **24 h** por dispositivo, de la intermedia de
>     medios activa en los dos colocation. La raíz de medios va fijada en la
>     app y en la página.
>   - Cada emisión queda en el sellado Merkle, con aviso al usuario de
>     dispositivo nuevo. Código de verificación opcional de 6 dígitos,
>     derivado de la época.
> - **Rotación periódica.** Evaluar el intervalo de 10 min y una ventana
>   de hasta 5 s para descifrar cuadros en tránsito en rotaciones con los
>   mismos participantes. Ante una baja, se deja de enviar bajo la clave
>   anterior antes de retomar. Estos valores son supuestos por validar.
> - **Grabación.** G0; G3 como única excepción.
> - **Red interna.**
>   - OpenBao PKI con la raíz fuera de línea en el HSM y dos intermedias
>     para el alcance actual (servicios y medios), cada una con clave
>     propia, EKU y *name constraints*.
>   - mTLS con TLS 1.3. Certificados de 72 h en el núcleo y 7 días en el
>     borde, renovados al 50 %, sin OCSP y con lista de denegación en
>     < 15 min.
>   - Dos túneles WireGuard por par de sitios, con BFD (BIRD). La cascada
>     `PipeTransport` va fuera del túnel, con SRTP y lista de IP
>     permitidas.
>   - `X25519MLKEM768` habilitado, sin exigirlo.

Así se resolvieron las diferencias. Los dos concedieron cruzado en la
ronda 2, y en la ronda 3 se decidió por el argumento, no por quién cedió:

- **H.264:** queda **condicional**. La variante propuesta con mediasoup
  requiere verificar que el empaquetado y la detección de cuadros clave
  funcionen con el formato cifrado.
- **Dispositivo, 24 h y no 7 días:** el paciente esporádico emite al entrar
  de todos modos, y la sub-CA comparte el dominio de falla de Keycloak. Para
  dispositivos no hay lista de denegación confiable, así que la vida corta
  es la revocación.
- **Servicio, 72 h y no 24 h:** una falla correlacionada de software deja
  sin emisión a OpenBao en los dos sitios a la vez. La lista de denegación de
  S cubre la exposición más larga.
- **Cascada fuera del túnel:** adentro solo se protegerían metadatos que ya
  cruzan Internet en el tramo del cliente, al costo de una malla de claves
  N×M o una puerta de enlace que es cuello de botella.
- ***Pinning* HTTPS:** se descartó por el riesgo de dejar sin servicio a
  todas las apps; CAA y Certificate Transparency detectan la mala emisión.
- **Transparencia:** la prueba de inclusión del cliente queda para una
  evolución futura (R proponía una promesa de inclusión estilo CT).

## Justificación

- **Confidencialidad de medios.** Solo los dispositivos autorizados tienen
  claves de medios. Separar la emisión de credenciales y la autorización de
  la consulta impide que la señalización admita por sí sola a otro
  participante. Los clientes confían en la verificación de identidad de la
  plataforma (RFC 9420, §§16.9–16.10).
- **Estabilidad del video.** Se mide el costo del cifrado en el cliente y
  se prueba la adaptación por sentido con el perfil elegido. Si hay una
  rotación con los mismos participantes, el receptor debe poder procesar
  cuadros que ya estaban en tránsito dentro de la ventana validada.
- **Continuidad:**
  - Si cae la señalización y el transporte de medios sigue disponible, los
    dispositivos pueden seguir usando la época vigente. Si cae un SFU, la
    recuperación del transporte puede conservar las claves cuando se
    cumplen las condiciones de reconexión.
  - Si OpenBao no emite, quedan 36 h de margen.
  - Sin OCSP, un respondedor caído no puede cortar conexiones.
- **Solo IaaS:** OpenBao, OpenMLS/mls-rs, WireGuard y BIRD son open source
  sobre VMs propias, y las CA públicas se obtienen por ACME.

## Consecuencias

- **Corrección a la [topología](topologia-de-transmision-de-video.md):**
  rotar claves **no** fuerza un cuadro clave, salvo para quien entra. El
  KID de SFrame permite distribuir la clave nueva antes de usarla.
- **Coordinación con Videollamadas.** Actualizar la
  matriz de clientes junto con el bloque de video. Verificar el flujo
  único por emisor a 720p30 nominal y la adaptación por sentido. Si el
  ajuste del emisor resulta insuficiente, evaluar las variantes de varias
  capas con el cifrado activo.
- **Desborde en Argentina.** La capacidad habitual, la reserva y el
  desborde de video se ubican en el país, según el
  [alcance acordado](../../requisitos-de-producto.md#5-ubicación-del-desborde-de-video).
  La propuesta limita los datos de las salas que recibe el SFU de
  desborde a identificadores opacos y omite direcciones IP de sus logs.
- **Credenciales del desborde:** son **efímeras por nodo**. Se emiten al
  arrancar, viven 72 h y se revocan al destruir el nodo; la imagen no lleva
  secretos. Esto está alineado con
  [orquestación y despliegue](orquestacion-y-despliegue.md).
- **NATS:** las NKey/JWT rotan con el ciclo de los certificados de servicio.
- **Metadatos:** IP, horarios y SSRC se retienen 30 días. Las métricas
  agregadas sin identificadores, 13 meses (supuesto).
- **Dependencias:** la raíz y las claves de las intermedias en el HSM
  dependen de la [custodia de claves](custodia-de-claves-y-firma-de-recetas.md).
- **Portal de farmacias.** El navegador se conecta al portal por HTTPS y
  el personal autorizado se autentica según la
  [propuesta de identidad](identidad-y-control-de-acceso.md#farmacias-adheridas).
  El mTLS protege los servicios internos. El alcance actual del portal
  prescinde de certificados de cliente para las farmacias y de una CA
  intermedia para integraciones con sus sistemas.
- **Costo de desarrollo:** integrar MLS en WASM y en las apps nativas, el
  *encoded transform* por códec y una prueba de compatibilidad previa a la
  llamada.

### Modos de falla

| Falla | Efecto | Respuesta |
|---|---|---|
| Señalización (DS) caída | Sin altas ni rotación | La época vigente sigue; el medio no se corta; se reintenta al volver |
| Cambio de red con los mismos dispositivos y estado vigente | Se interrumpe el transporte | Reconectar dentro del plazo de la consulta y conservar la época y los contadores de medios |
| Reinicio con pérdida de estado o reemplazo del dispositivo | Se pierde la capacidad de continuar con las claves vigentes | Verificar nuevamente a los dispositivos y acordar claves nuevas antes de retomar |
| *Commit* llega después que los cuadros con la clave nueva | Cuadros indescifrables | El emisor cambia al confirmarse el *commit*; el receptor guarda 1 s los cuadros con KID desconocido |
| Intermedia de medios caída | No hay logins nuevos | Activa en los dos colocation; las llamadas en curso no se afectan |
| OpenBao sin emitir | Los certificados no se renuevan | 36 h de margen en el núcleo y 3,5 días en el borde (renovación al 50 %) |
| Clave de servicio robada | Suplantación interna | Lista de denegación en < 15 min |
| Credencial inválida o de otra identidad | Alta rechazada | Alerta al usuario y a seguridad |
| Túnel WireGuard caído | Sin replicación ni control por ese enlace | Segundo túnel por otro tránsito con BFD < 1 s; sin túnel, sin tráfico (fallo cerrado) |
| Cliente sin SFrame | Llamada sin E2EE | Se bloquea en la prueba previa |

## Verificación

| Prueba | Umbral | Origen |
|---|---|---|
| Sobrecosto de latencia del cifrado por cuadro, p95, en el dispositivo más lento soportado | < 5 ms | Topología (supuesto) |
| Primer cuadro descifrado desde que entra el segundo miembro, p95 | < 1 s | Supuesto |
| Degradar solo la subida del paciente | Baja o se pausa su imagen y la del médico se sostiene mientras su enlace lo permita. El cifrado de extremo a extremo se mantiene | Requisitos de producto |
| Interrumpir por completo la conexión IP de un participante | La consulta queda en pausa y puede retomar con cifrado de extremo a extremo dentro del plazo de reconexión | Requisitos de producto y adaptación |
| Conmutación con metadatos RTP, si se eligen varias capas | El SFU cambia de capa y el receptor descifra el resultado con el cuadro completo protegido | Perfil candidato |
| Alterar un byte del prefijo autenticado, si se elige la variante VP8 | El receptor rechaza el cuadro alterado | Perfil candidato |
| Cambiar entre Wi-Fi y datos móviles conservando el estado de los dos dispositivos | La consulta se retoma dentro del plazo con las claves vigentes, sin reiniciar contadores y con cifrado activo | Política de reconexión |
| Reiniciar la aplicación con pérdida de estado o cambiar de dispositivo | Se verifica la autorización y se reanuda con claves nuevas. Hasta entonces se detiene el envío de medios | Política de reconexión |
| Señalización bajo control del equipo de prueba inyecta una clave o un miembro | Rechazo en el 100 % de los casos | Elección |
| Caída de la señalización durante la llamada | Medio sin corte | Elección |
| Captura y volcado en SFU, coturn y `PipeTransport` | 0 cuadros decodificables | Topología |
| Escaneo interno: puertos que aceptan conexión sin certificado de cliente | 0 | Elección |
| `testssl.sh` en el borde | Solo TLS 1.3 | Elección |
| Certificado agregado a la lista de denegación | Rechazado en < 15 min | Supuesto |
| OpenBao detenido | Servicios operativos ≥ 36 h | Elección (72 h al 50 %) |
| Corte de un túnel | Conmutación < 1 s | Supuesto |
| Inventario de Terraform | Sin KMS, CA ni VPN gestionadas | PR-001, p. 1 |
| H.264 (para habilitarlo) | Pasa todas las pruebas anteriores con cifrado consciente de NAL | Elección |
| Auditoría mensual | Emisiones de credenciales = altas de dispositivo | Supuesto |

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
