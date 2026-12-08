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
| **Residual aceptado:** tamaño y tiempo de los paquetes (Opus VBR/DTX revelan cuándo hay voz), IP y horarios | Registro de incidentes con borrado a los 7 días desde la captura. El perfil evita relleno para ahorrar ancho de banda en zonas remotas |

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

Fuera de los cortes se comparó renovar solo ante cambios del dispositivo,
del estado o de la autorización, y sumar una renovación cada 10 min.
Se elige la primera para el alcance 1 a 1. Una cadencia fija acotaría el
uso de cada clave, a cambio de sumar intercambios durante llamadas con
red degradada.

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
| **Credencial X.509 por dispositivo**, emitida por una CA de medios propia, más comprobación de la asignación a la consulta | Se verifica la identidad sin agregar un paso manual al ingreso. La señalización entrega mensajes y carece de autoridad para emitir credenciales o autorizar participantes. | Los clientes dependen de la autoridad emisora y del núcleo clínico para confiar en las identidades. **Elegida**. |
| Verificación manual obligatoria | Brinda una comprobación adicional entre los dos participantes. | Agrega un paso antes de atender. **Descartada** como base. |
| Credencial por dispositivo más código de verificación opcional | Permite una comprobación adicional en casos especiales. | Agrega una interfaz y un flujo de soporte. Queda fuera del borrador. |
| Prueba de inclusión verificada por el cliente | Detecta una emisión maliciosa aunque se suprima el aviso | Más trabajo en el cliente; el sellado cada 60 s demora la primera alta. **Evolución prevista** |

### Grabación

Se elige **G0, sin grabación en la plataforma**. Una grabación local del
médico dejaría una copia sensible en su equipo. Una grabación en servidor
con una clave depositada daría acceso a los medios a la infraestructura.
Un grabador visible como miembro MLS (**G3**) también tendría acceso al
contenido y exigiría ampliar el alcance y acordar custodia, acceso y
retención. Esas alternativas quedan fuera del diseño inicial.

### Registros técnicos de medios

| Alternativa | Consecuencia |
|---|---|
| Solo métricas agregadas | Reduce los datos conservados. Es más difícil investigar un incidente de una llamada concreta. |
| **Métricas agregadas y registro separado de incidentes** | Conserva 90 días de métricas agregadas para comparar la operación. El registro restringido de incidentes guarda solo los datos imprescindibles y los borra a los 7 días desde la captura. **Elegida**. |
| Conservar por defecto IP, horarios e identificadores de flujo por 30 días y métricas por 13 meses | Facilita búsquedas retrospectivas, a cambio de conservar identificadores aun sin un incidente que los justifique. |

La minimización se aplica a captura y retención de los datos técnicos.
La auditoría de las operaciones clínicas tiene sus propios eventos y
controles. [RFC 6973, §6.1](https://www.rfc-editor.org/rfc/rfc6973.html#section-6.1) ·
[Identidad y auditoría](identidad-y-control-de-acceso.md#auditoría).

### Red interna

| | Ventajas | Desventajas |
|---|---|---|
| **OpenBao PKI + mTLS nativo** | Reutiliza OpenBao y permite autenticar cada conexión entre servicios. **Elegida**. | Hay que automatizar el alta y la renovación y verificar la compatibilidad por componente. |
| mTLS con `step-ca` | Separa la emisión del gestor de secretos. | Agrega un servicio que operar y proteger. |
| Malla (Istio/Linkerd) | Automatiza mTLS donde la malla tiene cobertura. | Agrega un plano de control y requiere integrar los componentes que quedan fuera de la malla. |
| SPIFFE/SPIRE | Identidad atestiguada | Otro plano de control crítico |
| **WireGuard entre sitios** | Protege el tramo entre redes de forma uniforme. **Elegida entre AMBA y Córdoba**. | Hay que operar rutas independientes y rotar las claves de los nodos del túnel. |
| IPsec IKEv2 (strongSwan) | Puede adecuarse a equipos o condiciones del operador. | Agrega otra configuración operativa. |
| TLS/mTLS por conexión | Permite prescindir de un túnel de red. | Hay que comprobar la cobertura de todos los enlaces que requieren protección. |

## Elección

### Criterio de cifrado de medios

El borrador exige **cifrado de extremo a extremo para el audio y el video
de todas las videollamadas**. Los dispositivos del paciente y del médico
son los únicos autorizados a descifrar el contenido. Los servidores de
medios reenvían los flujos cifrados en operación habitual, en reserva y en
desborde. Ante la pérdida total de la conexión IP, la consulta se pausa y
puede retomar dentro de su plazo. El perfil del borrador prescinde de
respaldo telefónico y de grabación en la plataforma.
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
propia emite una credencial X.509 por dispositivo con la que acredita su
identidad. Cada extremo verifica la credencial
del otro y contrasta su identidad con la asignación de paciente y médico
autorizada por el núcleo clínico para esa consulta. Esa autorización debe
poder verificarse con independencia de la señalización. Los dispositivos
derivan localmente las claves SFrame y cada emisor cifra con una clave
propia.
[RFC 9605, §5.2](https://www.rfc-editor.org/rfc/rfc9605.html#section-5.2) ·
[RFC 9420, §5.3](https://www.rfc-editor.org/rfc/rfc9420.html#section-5.3) ·
[RFC 9420, §8.5](https://www.rfc-editor.org/rfc/rfc9420.html#section-8.5).

La verificación es automática. El ingreso a la llamada prescinde de la
comparación manual de códigos. Las altas de dispositivo quedan auditadas
y se avisa al usuario. Si se revoca un dispositivo o su autorización,
se rechazan nuevos ingresos de ese dispositivo y se interrumpe su acceso
a la sala en curso. Los medios se retoman con dispositivos autorizados y
claves nuevas.

**La reconexión de red conserva las claves vigentes** dentro del plazo de
reconexión de la consulta, si ambos dispositivos siguen autorizados y
conservan su estado de cifrado, incluidos los contadores y el estado de
recepción. Esto aplica a un cambio entre Wi-Fi y datos móviles o al cambio
de SFU. Si se pierde el estado, se reemplaza un dispositivo o cambia la
autorización, se valida de nuevo la participación y se usan claves nuevas
antes de reanudar los medios. No se restaura el estado de medios desde el
disco tras reiniciar la aplicación. En el despliegue inicial las claves
solo se renuevan por esos eventos.
[RFC 9605, §9.1](https://www.rfc-editor.org/rfc/rfc9605.html#section-9.1) ·
[Requisitos de reconexión](../../requisitos-de-producto.md#alcance-acordado).

### Perfil inicial de medios y privacidad del audio

El perfil candidato para la primera verificación es **VP8 y Opus sobre
SFrame**, con un flujo por emisor y un SFU por sala. H.264 se evalúa solo
si hace falta para cubrir los dispositivos objetivo. El cliente evita
anunciar el nivel de audio por RTP y reserva la supresión de silencios
(DTX) para el nivel degradado en que ahorrar ancho de banda sostiene la
conversación. Con menos paquetes en los silencios, el patrón del tráfico
puede revelar cuándo se habla. Se acepta ese riesgo residual en el modo
degradado a cambio de reducir el uso del enlace.
[RFC 6464](https://www.rfc-editor.org/rfc/rfc6464.html) ·
[Adaptación](adaptacion-a-conectividad-limitada.md#elección).

El despliegue inicial prescinde de una cascada entre SFU. Si se incorpora
más adelante, se comparan SRTP dentro del túnel y SRTP fuera del túnel
con filtrado de red. La variante y sus pruebas quedan para esa decisión
con Videollamadas. [Asignación](asignacion-de-servidores-de-medios.md#elección).

### Protección entre servicios y sitios

Los servicios usan **mTLS nativo con TLS 1.3 y certificados de OpenBao
PKI**. La raíz permanece fuera de línea en el HSM. Se emplean dos
autoridades intermedias con claves separadas, una para servicios y otra
para dispositivos de medios. Los servicios renuevan sus certificados
antes de que venzan y consultan el estado de revocación de manera local.
[OpenBao PKI](https://openbao.org/docs/secrets/pki/) ·
[TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446.html#section-4.4).

Entre AMBA y Córdoba se usan **túneles WireGuard propios sobre rutas
independientes**. El túnel protege el tránsito entre redes y el mTLS
identifica los dos servicios. La conmutación se prueba cortando una ruta
y comprobando que el tráfico protegido usa el otro camino.
[WireGuard](https://www.wireguard.com/protocol/).

### Tratamiento de metadatos

Para el monitoreo habitual se guardan **métricas agregadas sin
identificadores clínicos durante 90 días** en el despliegue inicial. Ese
plazo permite comparar la calidad de las llamadas entre meses y revisar el
efecto de los despliegues recientes. Los SFU y TURN omiten las IP de participantes
en sus logs. **HAProxy, en el ingreso de señalización, es el único punto
de captura de IP para incidentes.** La captura se activa si el dato es
imprescindible para un incidente y se limita a ese diagnóstico. La IP
observada corresponde a la conexión de señalización. Para diagnosticar
el audio o el video se usan las métricas de medios.
[Ingreso de señalización](balanceo-de-senalizacion.md#flujo-de-punta-a-punta) ·
[Monitoreo](monitoreo-y-verificacion-operativa.md#elección).

Las IP capturadas y los demás datos técnicos imprescindibles se guardan
en un registro separado y con acceso restringido. Cada entrada se borra
automáticamente a los **7 días desde su captura**. Se elige una semana
para investigar reportes recientes y acotar la exposición de los datos
técnicos. El cifrado de los medios deja visibles datos necesarios para el
transporte y el reenvío.

### Parámetros técnicos por verificar

- **Compatibilidad de medios.** Verificar SFrame con AES-128-GCM y MLS
  con la suite `MLS_128_DHKEMX25519_AES128GCM_SHA256_Ed25519` en la matriz
  de dispositivos, navegadores y códecs. Mantener las alternativas de
  varias capas para evaluación posterior.
- **Credenciales de dispositivo.** Las 24 h de vigencia son un supuesto
  de prueba. Verificar emisión, validación, baja y cambio de dispositivo.
  Probar el rechazo de un dispositivo revocado antes de que caduque su
  credencial.
- **Certificados de servicios.** Probar 72 h de vigencia en el núcleo y
  7 días en el borde con renovación al 50 %. Validar qué margen operativo
  queda si falla la emisión y si se puede denegar un certificado en menos
  de 15 min. Los valores son supuestos, con denegación local y sin consulta
  OCSP en el camino crítico.
- **Túneles.** Verificar el mecanismo y el tiempo de detección y
  conmutación de ruta en las redes contratadas.

## Justificación

- **Confidencialidad de medios.** Solo los dispositivos autorizados tienen
  claves de medios. Separar la emisión de credenciales y la autorización de
  la consulta impide que la señalización admita por sí sola a otro
  participante. Los clientes confían en la verificación de identidad de la
  plataforma (RFC 9420, §§16.9–16.10).
- **Estabilidad del video.** Se mide el costo del cifrado en el cliente y
  se prueba la adaptación por sentido con el perfil elegido. La rotación
  por eventos evita intercambios de claves durante una llamada estable y
  exige coordinar la reanudación si cambia el dispositivo o la autorización.
- **Continuidad:**
  - Si cae la señalización y el transporte de medios sigue disponible, los
    dispositivos pueden seguir usando la época vigente. Si cae un SFU, la
    recuperación del transporte puede conservar las claves cuando se
    cumplen las condiciones de reconexión.
  - Si OpenBao deja de emitir, las conexiones dependen de la vigencia
    restante de sus certificados. La renovación anticipada y la denegación
    local reducen la dependencia del emisor durante esa falla.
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
- **Credenciales del desborde:** son **efímeras por nodo**. Se habilitan al
  arrancar y se revocan al dar de baja el nodo. La imagen se crea sin
  secretos. El canje inicial y las credenciales de NATS y TURN se
  describen en
  [orquestación y despliegue](orquestacion-y-despliegue.md).
- **NATS:** las NKey/JWT rotan con el ciclo de los certificados de servicio.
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
| Señalización (DS) caída | Sin altas ni renovación de claves | Los dispositivos que conservan estado y autorización pueden seguir con la época vigente. Si se requiere renovar claves, se pausan los medios hasta completar la renovación |
| Cambio de red con los mismos dispositivos y estado vigente | Se interrumpe el transporte | Reconectar dentro del plazo de la consulta y conservar la época y los contadores de medios |
| Reinicio con pérdida de estado o reemplazo del dispositivo | Se pierde la capacidad de continuar con las claves vigentes | Verificar nuevamente a los dispositivos y acordar claves nuevas antes de retomar |
| Cambio de dispositivo o de autorización sin actualización MLS confirmada | El estado anterior deja de servir para retomar la llamada | Se reanuda cuando los extremos autorizados hayan establecido la nueva época. El tratamiento de cuadros en tránsito se verifica durante las pruebas |
| Intermedia de medios caída | No hay logins nuevos | Activa en los dos colocation; las llamadas en curso no se afectan |
| OpenBao sin emitir | Los certificados no se renuevan | Los servicios con certificados aún vigentes pueden continuar. Se verifica el margen con los plazos de prueba |
| Credencial de servicio o dispositivo comprometida | Riesgo de suplantación | Revocar la credencial y rechazar nuevas conexiones. Si es un dispositivo en una consulta, retirar su autorización y renovar las claves antes de retomar con un dispositivo válido |
| Credencial inválida o de otra identidad | Alta rechazada | Alerta al usuario y a seguridad |
| Túnel WireGuard caído | Sin replicación ni control por ese enlace | Se usa el túnel por la ruta independiente. Si ambos fallan, el tráfico del enlace protegido queda bloqueado |
| Cliente sin SFrame | El cliente no puede establecer el cifrado de extremo a extremo | Se bloquea en la prueba previa |

## Verificación

| Prueba | Umbral | Origen |
|---|---|---|
| Sobrecosto de latencia del cifrado por cuadro, p95, en el dispositivo más lento soportado | < 5 ms | Topología (supuesto) |
| Primer cuadro descifrado desde que entra el segundo miembro, p95 | < 1 s | Supuesto |
| Degradar solo la subida del paciente | Baja o se pausa su imagen y la del médico se sostiene mientras su enlace lo permita. El cifrado de extremo a extremo se mantiene | Requisitos de producto |
| Perfil VP8 y Opus con cifrado en los clientes objetivo | Se establecen los medios con un flujo por emisor, sin indicador de nivel de audio. DTX se aplica solo en el modo degradado | Elección de perfil |
| Interrumpir por completo la conexión IP de un participante | La consulta queda en pausa y puede retomar con cifrado de extremo a extremo dentro del plazo de reconexión | Requisitos de producto y adaptación |
| Conmutación con metadatos RTP, si se eligen varias capas | El SFU cambia de capa y el receptor descifra el resultado con el cuadro completo protegido | Perfil candidato |
| Alterar un byte del prefijo autenticado, si se elige la variante VP8 | El receptor rechaza el cuadro alterado | Perfil candidato |
| Cambiar entre Wi-Fi y datos móviles conservando el estado de los dos dispositivos | La consulta se retoma dentro del plazo con las claves vigentes, sin reiniciar contadores y con cifrado activo | Política de reconexión |
| Reiniciar la aplicación con pérdida de estado o cambiar de dispositivo | Se verifica la autorización y se reanuda con claves nuevas. Hasta entonces se detiene el envío de medios | Política de reconexión |
| Señalización bajo control del equipo de prueba inyecta una clave o un miembro | Rechazo en el 100 % de los casos | Elección |
| Revocar un dispositivo con credencial aún vigente | Se rechaza su nuevo ingreso y se retira su autorización de la consulta en curso, si la tenía | Elección |
| Caída de la señalización durante la llamada | Medio sin corte | Elección |
| Inspección de SFU y TURN en una llamada de prueba | 0 cuadros decodificables y 0 grabaciones generadas por la plataforma | Topología y grabación G0 |
| Revisar logs y métricas de una llamada de prueba | Los servidores de medios omiten IP de los participantes. Las métricas no exponen identificadores clínicos y el registro de incidentes tiene acceso restringido | Política de metadatos |
| Activar y desactivar la captura de IP durante un incidente simulado | Solo HAProxy en el ingreso de señalización envía la IP al registro restringido durante la captura. Los logs de SFU, TURN y de operación habitual omiten las IP de participantes | Elección de captura |
| Vencimiento de una entrada en el registro técnico de incidentes | Se borra automáticamente a los 7 días contados desde la captura, incluso si se incorporó al registro después | Elección de retención |
| Retención de métricas agregadas de videollamadas | Las consultas de monitoreo disponen de las métricas de los últimos 90 días | Elección de retención |
| Escaneo interno: puertos que aceptan conexión sin certificado de cliente | 0 | Elección |
| `testssl.sh` en el borde | Solo TLS 1.3 | Elección |
| Certificado agregado a la lista de denegación | Rechazado en < 15 min | Supuesto |
| OpenBao detenido | Medir el tiempo de operación con certificados vigentes y comprobar el rechazo de certificados vencidos. Evaluar 36 h en el núcleo con el esquema de 72 h al 50 % | Supuesto |
| Corte de un túnel | Conmutación < 1 s | Supuesto |
| Inventario de OpenTofu | Sin KMS, CA ni VPN gestionadas | PR-001, p. 1 |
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
