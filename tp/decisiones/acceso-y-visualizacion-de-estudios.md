# Acceso y visualización de estudios

**Estado:** propuesta

## Contexto

La funcionalidad 5 pide que el médico vea "estudios de alta resolución"
durante la consulta, sin interrumpir la transmisión. La consigna también
exige "cero fluctuación" del video, "protección absoluta del tráfico contra
intercepciones" y "operación continua ininterrumpida" (PR-001, p. 2). Si se
usa nube pública, solo se admite IaaS: nada de Healthcare API, S3 ni visores
SaaS (PR-001, p. 1). Un estudio es un dato de salud (Ley 25.326, arts. 2 y 7;
Ley 26.529; conocimiento general, a verificar). La devolución de Clases
Virtuales pide justificar cada pieza y documentar los flujos de punta a punta
(PR-005).

Depende de decisiones ya fijadas:
[descomposición](descomposicion-del-sistema.md) (el PACS es un producto aparte,
`api-clinica` guarda los metadatos y el DICOM es entrada no confiable);
[plataforma](plataforma-de-infraestructura.md) (datos solo en los dos
colocation); [identidad](identidad-y-control-de-acceso.md) (DPoP, OPA,
auditoría en la transacción, URL firmadas de vida corta, MinIO con *object
lock*); [despliegue](despliegue-geografico-y-continuidad.md) (RPO ≤ 15 min,
lectura ≤ 60 s, bordes sin datos);
[protección del tráfico](proteccion-del-trafico.md) (mTLS interno);
[conectividad limitada](adaptacion-a-conectividad-limitada.md) (escalera de
6 niveles, el video primero) y [orquestación](orquestacion-y-despliegue.md)
(el frente de estudios es una unidad sin estado en VM del núcleo).

La wiki no trata DICOM ni PACS. Son **conocimiento general, a verificar**:
PS3.18 (DICOMweb), PS3.15 (seguridad), Orthanc, dcm4chee, OHIF y HTJ2K.

### Carga (supuestos)

- 10.000 consultas simultáneas en el pico; el 30 % usa estudios, ≈ 3.000
  visores (supuesto). Radiografía 10–30 MB, TC 100–500 MB, RM 50–300 MB;
  promedio de 150 MB (conocimiento general).
- **Egreso:** sin precarga, si todos bajan en 2 min, 3.000 × 150 MB × 8 /
  120 s ≈ **30 Gbps**; con precarga en la hora previa, ≈ **1 Gbps**. Un
  colocation no tiene elasticidad: la precarga vuelve dimensionable el egreso.
- **Riesgo propio del caso:** una ráfaga TCP de una TC satura el enlace del
  médico, y el control de congestión del video (GCC, basado en el retardo)
  le cede (conocimiento general). Sin gobierno, el video baja del nivel 0 al
  2 o al 3.

## Alternativas

### Origen

- **O1. PACS propio total** (las instituciones envían todo). *Ventajas:* la
  lectura depende solo de nuestros sitios y el control de acceso es único.
  *Desventajas:* copia estudios que ninguna consulta usará; almacenamiento y
  retención a escala nacional; somos responsables de datos que ya custodia
  otra institución (Ley 25.326, art. 9).
- **O2. Federación DICOMweb pura** (QIDO/WADO-RS en vivo contra cada PACS).
  *Ventajas:* no hay copia. *Desventajas:* la consulta depende del enlace de
  subida de un hospital y de un PACS sin SLA, detrás de NAT o VPN; cada
  origen entra en nuestra frontera de confianza; incumple la lectura en
  ≤ 60 s y no deja nada que replicar. **Descartada.**
- **O3. Mixto: se descubre por federación y se ingesta para consultar.**
  *Ventajas:* la consulta en vivo no depende del tercero y solo se copia lo
  que se usa; coincide con el RPO de despliegue ("se pueden volver a pedir
  al origen"). *Desventajas:* dos caminos de entrada (federado y subida del
  paciente), convenios y mTLS con cada institución, y una retención que
  definir.

### Entrega

- **E1. OHIF en el navegador, con DICOMweb progresivo y precarga.**
  *Ventajas:* calidad diagnóstica; ventaneo, medición y desplazamiento en
  local, sin RTT por interacción; el servidor solo sirve bytes.
  *Desventajas:* los píxeles quedan en el dispositivo (en memoria), la
  descarga compite con el video si no se gobierna y el visor es una
  superficie de XSS grande.
- **E2. Render en servidor** (cuadros JPEG o un flujo). *Desventajas:* cada
  interacción paga un RTT de 150–300 ms, hace falta CPU o GPU para 3.000
  sesiones sin elasticidad y lo renderizado sigue siendo dato de salud. Solo
  se usa para las vistas previas de la ingesta.
- **E3. Compartir el visor como pista de video por el SFU.** *Desventajas:*
  es con pérdida, no diagnóstico, y gasta el presupuesto que la escalera
  reserva para la cara y el audio. No se usa.

**Producto de ingesta.** Orthanc (C++, liviano, *plugins* DICOMweb,
PostgreSQL y objetos) frente a dcm4chee-arc (IHE y ATNA sobre WildFly y
LDAP): este último suma operación que la carga no justifica, y la auditoría
ya la hace el núcleo.

## Elección

**Recomendada por el debate: O3 + E1**, con Orthanc como producto de ingesta.
No hizo falta ronda 2: R y S coincidieron en O3 + E1 y en Orthanc, y el
moderador resolvió las diferencias. Los veredictos son estos:

1. **Lecturas (gana R):** Orthanc solo ingesta; la lectura es DICOMweb
   estático (HTJ2K progresivo sin pérdida, JSON y vistas previas) en MinIO,
   servido por el frente nginx. Con las zonas de S: ingesta y frente en la
   DMZ; Orthanc y MinIO en la zona de datos, sin ruta desde Internet.
2. **URL firmadas (síntesis):** todo pasa por el frente, sin URL prefirmadas
   de MinIO. Alcance de serie dentro de la consulta, con una autorización y
   una auditoría por serie, no por corte (R). Vida ≤ 5 min renovable y
   revocación inmediata al cierre (S).
3. **Cuarentena de ingesta (gana S, completa).**
4. **Prioridad del video:** la tabla por nivel de R. En el nivel 3, solo a
   pedido explícito (ambos). La precarga en la hora previa dimensiona el
   egreso (S: ≈ 30 → ≈ 1 Gbps).
5. **Paciente (R):** una imagen clave fija; ni video ni descarga.
6. **Dispositivo del médico:** caché solo en memoria y borrada al cierre (R);
   `no-store`, `no-referrer`, CSP estricta y tasa por token (S).
7. **Retención (S):** *object lock governance* para lo referenciado en la HC;
   lo nunca abierto se borra a los 90 días; lo que sube el paciente, guarda
   larga.
8. **Residencia (S):** sin estudios ni caché en el borde ni en la IaaS.
9. **Desfase entre índice y objetos (S)** y **10. licencia de MinIO (S):** se
   tratan en Continuidad y en Consecuencias.

## Justificación

### Componentes

```
 DMZ (colocation A y B)
   ingesta-estudios : STOW-RS (mTLS por institución), C-STORE sobre TLS,
                      subidas del paciente → bucket de cuarentena → sandbox
   frente-estudios  : nginx sin estado, ≥ 2 VM con 10 GbE por sitio;
                      verifica HMAC y revocación, limita tasa, proxy por mTLS
 Zona de datos (colocation A y B), sin ruta desde Internet
   Orthanc (solo ingesta, C-MOVE/WADO-RS hacia los orígenes) ─ índice en PostgreSQL propio
   MinIO: bucket `estudios-derivados` (DICOMweb estático) y `cuarentena`
 Núcleo: api-clinica = metadatos, SHA-256 por instancia, autorización y auditoría
```

### Flujo de ingesta

1. Envía una institución (mTLS con certificado de nuestra PKI tras el
   convenio) o un paciente (token y límite de tasa), o la plataforma lo trae
   del origen al agendar la consulta.
2. `ingesta-estudios` lo escribe en la cuarentena. Un trabajador en *sandbox*
   sin red (seccomp, usuario sin privilegios, tiempo y memoria acotados) lo
   procesa con DCMTK o pydicom: pone en cero el preámbulo de 128 B (políglota
   PE/DICOM, CVE-2019-11687); aplica listas blancas de *transfer syntax* y
   SOP Class y límites de tamaño; rasteriza o rechaza el PDF encapsulado. Si
   el `PatientID` o el DNI no coinciden, el estudio va a conciliación manual
   y nunca se mezcla con otra HC.
3. El SHA-256 de cada instancia se registra en `api-clinica`, en la misma
   transacción que la auditoría.
4. Orthanc lo recibe por la red interna; un trabajador lo vuelve a codificar
   a HTJ2K con OpenJPH y escribe en MinIO el DICOMweb estático y las vistas
   previas. El navegador solo recibe lo que produjo nuestro codificador.

### Flujo de lectura

1. El visor pide la lista de estudios con el token de consulta y la prueba
   DPoP. Se valida la firma, el vencimiento, la DPoP y la lista de
   revocadas. OPA comprueba que el `StudyInstanceUID` sea del `paciente_id`
   de la consulta, lo que impide el IDOR.
2. Al abrir una serie, `api-clinica` inserta **una** fila de auditoría y
   emite una firma HMAC sobre `consulta_id` + el prefijo de la serie. Vale
   ≤ 5 min (supuesto), se renueva con la consulta activa y lleva la tasa.
3. El visor pide los cuadros al frente. nginx verifica el HMAC sin llamar a
   nadie, consulta su lista local de consultas cerradas (alimentada por el
   evento de cierre en NATS), aplica `limit_rate` y hace de *proxy* a MinIO
   por mTLS. Las respuestas salen con `no-store` y `no-referrer`, y los logs
   no guardan el *query string*.
4. Al cierre, el frente rechaza esas URL y el visor purga la memoria. No hay
   botón de exportar (control de interfaz, no de seguridad).

### Prioridad del video: presupuesto ligado a la escalera

HTTP no admite DSCP desde el navegador y la red del médico no es nuestra:
la prioridad se impone en el emisor. Con el BWE que mide mediasoup, la
señalización le envía al visor un presupuesto cada 2 s, y el visor descarga
con un *token bucket* sobre `fetch` + `ReadableStream`. El `limit_rate` del
frente es el respaldo. No se agrega ningún componente.

| Nivel | Presupuesto de estudios | Qué se descarga |
|---|---|---|
| Sala de espera, antes del video | hasta 20 Mbps | Informe, vistas previas y la serie principal |
| 0 | BWE − 2,5 Mbps, tope 20 Mbps | Todo, en orden de visualización |
| 1 | BWE − 1 Mbps, sin descarga de fondo | Solo la serie abierta |
| 2 | ≤ 15 % del BWE | Vistas previas y un corte a pedido |
| 3 (solo audio) | 0; a pedido explícito del médico, un corte con aviso | Informe en texto |
| 4–5 | 0 | — |

El informe del radiólogo (texto) llega primero. La ingesta trae y
transcodifica al agendar; en la hora previa el visor precarga en memoria si
el nivel es 0 o 1. Al paciente se le manda la imagen clave fija
(≈ 100–300 KB, por HTTP), sin pasar por el SFU.

### Continuidad y fallas

MinIO se replica entre sitios en forma asíncrona (RPO ≤ 15 min); el índice
vive en `api-clinica` (Patroni, RPO 0) y Orthanc se reconstruye desde el
origen. Si el índice está al día y el objeto no, el frente recibe un 404,
responde "estudio en réplica" y vuelve a pedirlo al origen (o al paciente).
Antes de mostrarlo se verifica el SHA-256; nunca se muestra un estudio
parcial sin aviso. Lo ya replicado se lee en ≤ 60 s, con el cambio de DNS
del frente.

| Falla | Respuesta |
|---|---|
| PACS de origen caído al agendar | Se usa la copia propia; si no hay, el paciente puede subirlo; la consulta sigue |
| Frente caído en un sitio | El otro sitio sirve (RTO de nodo < 30 s); el video no comparte proceso |
| DICOM malicioso | Queda en cuarentena, nunca llega a Orthanc y dispara una alerta |
| El enlace del médico cae al nivel ≥ 2 | El presupuesto baja o queda en 0; el video conserva su nivel |
| Token robado con su clave DPoP | Solo los estudios de esa consulta, con límite de tasa |
| URL firmada filtrada | Vale ≤ 5 min, para una serie, y muere al cerrar la consulta |

## Consecuencias

- **Positivas:** la lectura escala como servicio de archivos estáticos;
  Orthanc sale del camino crítico; el video no pierde nivel por abrir un
  estudio; el parseo DICOM queda en un *sandbox* sin red.
- **Negativas:** código propio (gobernador de descargas, generador DICOMweb
  estático, HMAC del frente, conciliación manual); convenios y certificados
  con cada institución; CPU de transcodificación (supuesto: una TC de 500
  cortes en 1–2 min con 8 núcleos); almacenamiento que crece con lo
  referenciado en la HC.
- **Riesgo transversal: licencia de MinIO** (conocimiento general, **a
  verificar**). Durante 2025, MinIO habría pasado su edición comunitaria a
  distribución solo como código fuente y a modo de mantenimiento. Si se
  confirma, la alternativa es **Ceph RGW** (LGPL, API S3 y *object lock*).
  El riesgo afecta también a los *buckets* WORM de auditoría
  ([identidad](identidad-y-control-de-acceso.md)) y de respaldo
  ([despliegue](despliegue-geografico-y-continuidad.md)). El equipo debe
  revisarlo en conjunto. También hay que verificar la licencia del *plugin*
  de objetos de Orthanc y de KES (cifrado con claves en OpenBao).
- **Preguntas abiertas:** ¿la Ley 26.529 alcanza a los estudios como parte
  de la HC, y con qué plazo de guarda? ¿Son razonables los 90 días para lo
  no abierto? (supuesto, minimización, Ley 25.326, art. 4).
- **Conflictos:** ninguno con las decisiones previas. La URL con alcance de
  serie, emitida por `api-clinica` y verificada en el frente, es la forma
  concreta de las "URL firmadas de vida corta" de identidad.

## Verificación

| Qué se mide | Umbral | Origen |
|---|---|---|
| Primera imagen útil de una serie precargada, nivel 0 | p95 ≤ 2 s | supuesto |
| Primera imagen de una RX sin precarga, nivel 0 | p95 ≤ 5 s | supuesto |
| Serie de 150 MB con un enlace del médico ≥ 20 Mbps | p95 ≤ 60 s | supuesto |
| Descensos de la escalera causados por abrir una TC en un enlace de 6 Mbps (`tc netem`) | 0 descensos y 0 congelamientos > 200 ms | prioridad del video (fijada) |
| Aciertos de precarga en consultas agendadas | ≥ 90 % | supuesto |
| Egreso sostenido del frente por sitio | ≥ 5 Gbps con TTFB p99 ≤ 200 ms | cálculo de carga con margen |
| Puertos de Orthanc o MinIO alcanzables desde Internet | 0 | elección |
| Corpus de DICOM malformados y políglotas (*fuzzing*) | 0 llegan a Orthanc; 0 caídas fuera del *sandbox* | elección |
| Estudio de otro paciente pedido con un token válido (IDOR) | 403 siempre | elección |
| URL firmada usada tras cerrar la consulta | 403 en ≤ 1 s | elección |
| Caché en memoria del visor después del cierre | vacía en el 100 % de los casos | elección |
| Lectura tras la caída de un sitio | ≤ 60 s | [despliegue](despliegue-geografico-y-continuidad.md) |
| SHA-256 servido frente al registrado en la HC | coincide en el 100 % de los casos | elección |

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
