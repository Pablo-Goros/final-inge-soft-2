# Protección del tráfico

**Estado:** propuesta

## Contexto

La consigna exige "protección absoluta del tráfico contra intercepciones",
"cero fluctuación" y "operación continua ininterrumpida ... en zonas remotas"
(PR-001, p. 2), y prohíbe los servicios gestionados de la nube (PR-001,
p. 1). Por eso no se usan KMS, CA gestionada ni VPN gestionada. El
antecedente de Clases Virtuales se limitaba a "TLS + DTLS-SRTP" con un SFU
que descifraba (PR-004, pp. 13 y 32).

La [topología](topologia-de-transmision-de-video.md) ya fijó que el cifrado
por cuadro es obligatorio y que el SFU no ve la carga útil. Acá se decide el
**mecanismo**: formato, claves, protección contra la sustitución, rotación y
grabación. También se decide la red interna que delegaron la
[plataforma](plataforma-de-infraestructura.md), la
[descomposición](descomposicion-del-sistema.md) y la
[identidad](identidad-y-control-de-acceso.md).

La wiki no trata seguridad. El fundamento técnico es **conocimiento
general**, a verificar: RFC 9605 (SFrame), RFC 9420 (MLS), RFC 6184
(H.264/RTP), RFC 6464 y documentación de mediasoup.

**Carga (supuesto):** 10.000 consultas simultáneas, casi todas 1 a 1.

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

### Formato del cifrado por cuadro

| | Ventajas | Desventajas |
|---|---|---|
| **SFrame (RFC 9605) en *encoded transforms*** (`RTCRtpScriptTransform` o `createEncodedStreams`; `FrameCryptor`/`FrameEncryptor` de libwebrtc en apps) | Estándar AEAD. El KID permite tener varias claves vivas | Soporte desigual entre navegadores; 26–30 B por cuadro |
| AES-GCM propio | Sin dependencias | Criptografía casera (nonces, repetición). **Descartada** |
| `RTCSFrameTransform` nativo | Sin código propio | Hoy solo Safari. **Descartada** como base |

### Distribución de claves

| | Ventajas | Desventajas |
|---|---|---|
| Clave por sala emitida por un servidor | Trivial; habilita grabar en servidor | No es E2EE: quien controla el servidor lee todo. **Descartada** |
| **MLS (RFC 9420); la clave SFrame sale del *exporter* de la época** | Estándar; secreto hacia adelante y poscompromiso; la señalización solo ordena mensajes opacos | Integrar OpenMLS (MIT) o mls-rs (Apache 2.0/MIT) en WASM y nativo; secuenciar los *commits* |
| Pares estilo Olm (ECDH firmado) | Menos código | Protocolo de grupo propio sin seguridad poscompromiso. Solo como contingencia, con revisión externa |
| Frase compartida | Trivial | Inusable para pacientes. **Descartada** |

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

**Recomendada por el debate:**

> - **Medios.** SFrame (AES-128-GCM) sobre DTLS-SRTP, con perfil base VP8
>   simulcast + Opus.
>   - Los primeros bytes VP8 (10 B en cuadro clave, 3 B en delta) van en
>     claro, autenticados como AAD. Es una **desviación declarada de
>     RFC 9605** y permite que mediasoup conmute capas. Opus no deja prefijo.
>   - No se negocia la extensión de nivel de audio (RFC 6464).
> - **Claves.** MLS (suite `MLS_128_DHKEMX25519_AES128GCM_SHA256_Ed25519`)
>   con la señalización como *Delivery Service* no confiable.
>   - Credencial X.509 de **24 h** por dispositivo, de la intermedia de
>     medios activa en los dos colocation. La raíz de medios va fijada en la
>     app y en la página.
>   - Cada emisión queda en el sellado Merkle, con aviso al usuario de
>     dispositivo nuevo. Código de verificación opcional de 6 dígitos,
>     derivado de la época.
> - **Rotación.**
>   - Nueva época en cada alta, baja o reconexión, y cada **10 min**.
>   - La clave anterior se retiene 5 s; las del expulsado se descartan en
>     el acto.
>   - Rotar no pide un cuadro clave.
> - **Grabación.** G0; G3 como única excepción.
> - **Red interna.**
>   - OpenBao PKI con la raíz fuera de línea en el HSM y tres intermedias
>     (servicios, medios, externa), cada una con clave propia, EKU y
>     *name constraints*.
>   - mTLS con TLS 1.3. Certificados de 72 h en el núcleo y 7 días en el
>     borde, renovados al 50 %, sin OCSP y con lista de denegación en
>     < 15 min.
>   - Dos túneles WireGuard por par de sitios, con BFD (BIRD). La cascada
>     `PipeTransport` va fuera del túnel, con SRTP y lista de IP
>     permitidas.
>   - `X25519MLKEM768` habilitado, sin exigirlo.

Así se resolvieron las diferencias. Los dos concedieron cruzado en la
ronda 2, y en la ronda 3 se decidió por el argumento, no por quién cedió:

- **Prefijo VP8 en claro (R):** S lo aceptó, porque sin él el SFU no
  conmuta simulcast y se pierde la razón de tener un SFU. Pidió declararlo y
  probar que alterar el AAD hace fallar el descifrado.
- **H.264:** queda **condicional**. El empaquetador busca códigos de inicio
  dentro del cuadro y mediasoup lee el tipo de NAL. Para usarlo hace falta
  cifrado consciente de NAL, que es una segunda desviación no verificada.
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
- **Período de rotación, 10 min:** ≈ 17 *commits*/s con la carga supuesta,
  un costo despreciable.
- **Transparencia:** la prueba de inclusión del cliente queda para una
  evolución futura (R proponía una promesa de inclusión estilo CT).

## Justificación

- **Protección absoluta:** ningún componente de la plataforma tiene una
  clave de medios. Para inyectar un miembro hace falta la CA en el HSM y que
  el usuario ignore el aviso. Todo servicio interno exige identidad
  criptográfica.
- **Cero fluctuación:**
  - el cifrado corre en el cliente con AES-GCM por hardware (< 5 ms por
    cuadro, supuesto);
  - el SFU sigue conmutando capas;
  - rotar no pide cuadro clave y la ventana de 5 s absorbe el *jitter* de un
    enlace satelital.
- **Continuidad:**
  - Si cae la señalización, la época vigente sigue cifrando y no se corta el
    medio. Si cae un SFU, el ICE restart no toca las claves.
  - Si OpenBao no emite, quedan 36 h de margen.
  - Sin OCSP, un respondedor caído no puede cortar conexiones.
- **Solo IaaS:** OpenBao, OpenMLS/mls-rs, WireGuard y BIRD son open source
  sobre VMs propias, y las CA públicas se obtienen por ACME.

## Consecuencias

- **Corrección a la [topología](topologia-de-transmision-de-video.md):**
  rotar claves **no** fuerza un cuadro clave, salvo para quien entra. El
  KID de SFrame permite distribuir la clave nueva antes de usarla.
- **Conflicto con la
  [adaptación a conectividad limitada](adaptacion-a-conectividad-limitada.md):**
  - no puede usar simulcast H.264 por hardware hasta que el cifrado
    consciente de NAL pase la verificación;
  - mientras tanto, VP8 simulcast con capas reducidas en gama baja;
  - el *gateway* SIP/PSTN, si se adopta, es un miembro MLS visible en
    colocation, con aviso de que el tramo telefónico no está cifrado.
- **Desborde fuera del país:** como el E2EE es universal, la condición de la
  plataforma se cumple en todas las salas.
  - El SFU externo solo recibe IDs de sala opacos: ni token ni nombres.
  - Sus logs van sin IP y el orquestador prefiere capacidad nacional.
  - **Pregunta abierta:** cláusulas modelo con el proveedor (Ley 25.326,
    art. 12, a verificar).
- **Credenciales del desborde:** son **efímeras por nodo**. Se emiten al
  arrancar, viven 72 h y se revocan al destruir el nodo; la imagen no lleva
  secretos. Esto está alineado con
  [orquestación y despliegue](orquestacion-y-despliegue.md).
- **NATS:** las NKey/JWT rotan con el ciclo de los certificados de servicio.
- **Metadatos:** IP, horarios y SSRC se retienen 30 días. Las métricas
  agregadas sin identificadores, 13 meses (supuesto).
- **Dependencias:** la raíz y las claves de las intermedias en el HSM
  dependen de la [custodia de claves](custodia-de-claves-y-firma-de-recetas.md).
  La intermedia externa (90 días) sirve a las integraciones de farmacias de
  la [identidad](identidad-y-control-de-acceso.md).
- **Costo de desarrollo:** integrar MLS en WASM y en las apps nativas, el
  *encoded transform* por códec y una prueba de compatibilidad previa a la
  llamada.

### Modos de falla

| Falla | Efecto | Respuesta |
|---|---|---|
| Señalización (DS) caída | Sin altas ni rotación | La época vigente sigue; el medio no se corta; se reintenta al volver |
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
| Conmutación simulcast VP8 con SFrame frente a sin cifrar | ± 10 % | Supuesto |
| Alterar un byte del prefijo AAD | Falla el descifrado en el 100 % de los casos | Elección |
| Alta o baja de un tercero con `tc netem` (3 % de pérdida, 50 ms de *jitter*) | 0 congelamientos > 500 ms; fallos de descifrado < 0,01 % | Topología / supuesto |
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
