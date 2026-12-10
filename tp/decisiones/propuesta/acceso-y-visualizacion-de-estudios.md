# Acceso y visualización de estudios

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

La atención es **bajo demanda**, sin turnos
([requisitos de producto](../../requisitos-de-producto.md)): no se puede
traer el estudio "al agendar". Lo que haya que reunir se reúne durante la
espera en la cola (2 a 15 minutos,
[referencias de carga](../../referencias-de-carga.md)) o durante la
consulta.

Depende de decisiones ya fijadas:
[descomposición](descomposicion-del-sistema.md) (el PACS es un producto aparte,
`api-clinica` guarda los metadatos y el DICOM es entrada no confiable);
[plataforma](plataforma-de-infraestructura.md) (datos solo en los dos
colocation); [identidad](identidad-y-control-de-acceso.md) (DPoP, OPA,
auditoría en la transacción, URL firmadas de vida corta, Ceph RGW con *object
lock*); [despliegue](despliegue-geografico-y-continuidad.md) (lectura ≤ 60 s,
bordes sin datos);
[protección del tráfico](proteccion-del-trafico.md) (mTLS interno);
[conectividad limitada](adaptacion-a-conectividad-limitada.md) (escalera de
6 niveles, el video primero), [orquestación](orquestacion-y-despliegue.md)
(el frente de estudios es una unidad sin estado en VM del núcleo) e
[historia clínica](historia-clinica-alcance-y-persistencia.md) (bus nacional
primero, carga del paciente como respaldo, rechazo por parte del médico).

La wiki no trata DICOM ni PACS. Son **conocimiento general, a verificar**:
PS3.18 (DICOMweb), PS3.15 (seguridad), Orthanc, dcm4chee, OHIF, HTJ2K y el
protocolo tus.

### Carga (200 salas simultáneas en el pico)

- **Visores:** 200 salas × 30 % con estudios ≈ **60 visores** en el pico
  (el 30 % es un supuesto sin fuente; con atención bajo demanda,
  predominantemente aguda, probablemente sea menor). Radiografía 10–30 MB,
  TC 100–500 MB, RM 50–300 MB; promedio de 150 MB (conocimiento general).
- **Egreso:** si los 60 visores descargan 150 MB en 2 min, 60 × 150 MB × 8 /
  120 s ≈ **0,6 Gbps**. Se reserva un presupuesto agregado de 1 Gbps por
  sitio y sentido para descargas y subidas de estudios bajo carga concurrente.
- **En cuántas consultas el bus no tiene el estudio (*f*).** Se estima como
  *f* = 1 − *c* × *p*, con *c* la cobertura efectiva de la red y *p* la
  probabilidad de que ese tipo de dato viaje por el bus:
  - *c* entre 15 % y 40 % (medio 25 %): la red nació en 2019 con nodos en
    seis jurisdicciones, sobre todo del sector público
    ([lanzamiento](https://www.argentina.gob.ar/noticias/rubinstein-lanzo-la-red-nacional-de-salud-digital)),
    y el 60,9 % de la población tiene obra social, prepaga o PAMI (Censo
    2022, tomado de prensa). No hay cifra oficial actual de cobertura, por
    eso es un rango (inferencia).
  - *p* ≈ 0 para imágenes: el bus solo intercambia el resumen del
    paciente (IPS), y la guía AR Core 0.5.0 (ci-build de 2021) no tiene
    perfiles de `ImagingStudy` ni de `DiagnosticReport` y no menciona DICOM
    ([guía AR Core](https://guias.hl7.org.ar/site/index.html)). Para
    informes, *p* entre 30 % y 70 % (supuesto): un informe solo llega si el
    dominio de origen lo incluye dentro del IPS. Queda por revisar la guía
    IPS ar 0.1.0 (2026).
  - Resultado: ***f* ≈ 100 % para imágenes** y ≈ 88 % (72–95 %) para
    informes. **La subida del paciente es el caso normal para las
    imágenes.**
- **Almacenamiento:** 700.000 consultas/año × 30 % × 150 MB × *f* (100 %) ≈
  **31,5 TB/año**; con retención de 10 años, ≈ **315 TB** en régimen y
  ≈ 630 TB con la copia en los dos sitios. Los informes en PDF suman
  ≈ 0,4 TB/año. **Sensibilidad:** con 15 % de consultas con estudios y
  50 MB de promedio, ≈ 5 TB/año (≈ 100 TB en 10 años con réplica). Se usa
  la cifra conservadora.
- **Riesgo propio del caso:** una ráfaga TCP de una TC satura el enlace del
  médico, y el control de congestión del video (GCC, basado en el retardo)
  le cede (conocimiento general). Sin gobierno, el video baja del nivel 0 al
  2 o al 3. Lo mismo pasa con la subida del paciente, que comparte el enlace
  con su video.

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
  ≤ 60 s. **Descartada.**
- **O3. Federación con cada PACS y copia para consultar.** *Ventajas:* la
  consulta en vivo no depende del tercero y solo se copia lo que se usa.
  *Desventajas:* convenios, mTLS y certificados con cada institución; cada
  PACS externo entra en nuestra frontera de confianza; sin turnos, no hay
  "al agendar" para traer el estudio con tiempo.
- **O4. Bus nacional primero y subida del paciente como respaldo.**
  *Ventajas:* una sola integración con un estándar nacional (la misma de la
  [HC](historia-clinica-alcance-y-persistencia.md): federación del paciente
  y consulta del IPS a los dominios que tienen documentos suyos); lo que el
  bus no tiene
  lo aporta el paciente, que lo tiene en la mano (Wellbin, PDF del
  laboratorio, CD del hospital); no hace falta un convenio por institución.
  *Desventajas:* el bus casi nunca trae imágenes (*f* ≈ 100 %), así que la
  subida del paciente carga con casi todo; lo aportado no está verificado.

### Entrega

- **E1. OHIF en el navegador, con DICOMweb progresivo y precarga.**
  *Ventajas:* calidad diagnóstica; ventaneo, medición y desplazamiento en
  local, sin RTT por interacción; el servidor solo sirve bytes.
  *Desventajas:* los píxeles quedan en el dispositivo (en memoria), la
  descarga compite con el video si no se gobierna y el visor es una
  superficie de XSS grande.
- **E2. Render en servidor** (cuadros JPEG o un flujo). *Desventajas:* cada
  interacción paga un RTT de 150–300 ms, hace falta CPU o GPU dedicada y lo
  renderizado sigue siendo dato de salud. Solo se usa para las vistas
  previas de la ingesta.
- **E3. Compartir el visor como pista de video por el SFU.** *Desventajas:*
  es con pérdida, no diagnóstico, y gasta el presupuesto que la escalera
  reserva para la cara y el audio. No se usa.

### Etapa temporal de la subida

- **T1. Redis.** *Desventajas:* guarda en RAM (decenas de estudios de hasta
  1 GB al mismo tiempo); tope de 512 MB por valor (conocimiento general, a
  verificar); es un componente nuevo con datos de salud adentro.
- **T2. *Bucket* de tránsito en Ceph RGW, en el sitio que atiende, sin réplica
  y con borrado automático.** *Ventajas:* usa un componente que ya existe y
  guarda en disco. *Desventajas:* si cae el sitio, se pierde lo que está en
  tránsito (todavía no es HC; el paciente lo vuelve a subir).

**Producto de ingesta.** Orthanc (C++, liviano, *plugins* DICOMweb,
PostgreSQL y objetos) frente a dcm4chee-arc (IHE y ATNA sobre WildFly y
LDAP): este último suma operación que la carga no justifica, y la auditoría
ya la hace el núcleo.

## Elección

**O4 + E1 + T2**, con Orthanc como producto de ingesta. El debate había
recomendado O3 + E1 pensando en consultas agendadas; con la atención bajo
demanda, el responsable del bloque cambió el origen a O4 y dejó O3 como
evolución. Los veredictos del debate que siguen valiendo, y los ajustes:

1. **Orden de carga** (igual que los antecedentes de la HC): lo que el
   paciente ya subió en consultas anteriores y no fue rechazado; luego el
   bus durante la cola (federación con el DNI y consulta del IPS, como en
   la HC); se le muestra al paciente lo
   encontrado; sube solo lo que falta (o todo si el bus no responde); el
   médico revisa lo subido y puede rechazarlo.
2. **Lecturas (gana R):** Orthanc solo ingesta; la lectura es DICOMweb
   estático (HTJ2K progresivo sin pérdida, JSON y vistas previas) en Ceph RGW,
   servido por el frente nginx. Ingesta y frente en la DMZ; Orthanc y Ceph RGW
   en la zona de datos, sin ruta desde Internet.
3. **URL firmadas (síntesis):** todo pasa por el frente, sin URL prefirmadas
   de Ceph RGW. Alcance de serie dentro de la consulta, con una autorización y
   una auditoría por serie (R). Vida ≤ 5 min renovable y revocación inmediata
   al cierre (S).
4. **Subida del paciente:** hasta **1 GB por estudio**, **reanudable** (tus),
   antes de entrar a la cola, durante la espera o **durante la consulta**.
   Durante la consulta va con prioridad baja: la app limita la subida a lo
   que sobra después del video según la estimación de ancho de banda de
   WebRTC, y la pausa si el video empeora. Formatos: DICOM, PDF e imágenes.
5. **Subida en dos etapas.** Primero al *bucket* de tránsito (T2); el
   médico lo ve desde ahí. **Después del cierre**, en segundo plano, se copia
   al almacenamiento definitivo, confirmado en los dos sitios (RPO 0) antes
   de darlo por guardado. Lo que no terminó de subir al cierre se cancela y
   no se guarda; lo de una consulta que no ocurrió se borra a las 24 h.
6. **Cuarentena de ingesta (gana S, completa).** Si el `PatientID` o el DNI
   del DICOM no coinciden con el paciente, se muestra al médico con el aviso
   "los datos del estudio no coinciden con el paciente" y él decide si lo
   usa o lo rechaza. Reemplaza a la conciliación manual por un operador, que
   llega tarde en la atención bajo demanda.
7. **Rechazo por parte del médico:** con motivo obligatorio; el archivo se
   descarta del tránsito, nunca llega al almacenamiento definitivo y solo
   queda la auditoría (quién, cuándo, motivo y hash).
8. **Prioridad del video:** la tabla por nivel de R. En el nivel 3, solo a
   pedido explícito (ambos). Durante la cola y la reserva se preparan los
   derivados y el manifiesto en el servidor. El visor descarga datos del
   estudio únicamente después de confirmar la consulta y autorizar la serie.
9. **Paciente (R):** una imagen clave fija; ni video ni descarga.
10. **Dispositivo del médico:** caché solo en memoria y borrada al cierre
    (R); `no-store`, `no-referrer`, CSP estricta y tasa por token (S).
11. **Retención:** todo lo que el paciente aportó y no fue rechazado se
    guarda como parte de la HC por **al menos 10 años desde la última
    actuación registrada** (Ley 26.529, art. 18). Se aplica *Object Lock*
    en modo *compliance* con un plazo inicial de 10 años y se controla
    la elegibilidad por historia antes de purgar. Reemplaza al borrado a los 90 días
    de lo nunca abierto: se guarda lo que llegó a una consulta y el médico
    pudo revisar.
    Lo del bus no se copia: caché efímera, como en la HC.
12. **Residencia (S):** sin estudios ni caché en el borde ni en la IaaS.
13. **Almacenamiento de objetos: Ceph RGW en lugar de MinIO** (9/12): se
    trata en Consecuencias.

## Justificación

### Componentes

```
 DMZ (colocation A y B)
   ingesta-estudios : subidas del paciente por tus (token, límite de tasa,
                      1 GB) → bucket de tránsito → cuarentena en sandbox
   frente-estudios  : nginx sin estado, ≥ 2 VM con 10 GbE por sitio;
                      verifica HMAC y revocación, limita tasa, proxy por mTLS
 Zona de datos (colocation A y B), sin ruta desde Internet
   Orthanc (solo ingesta) ─ índice en PostgreSQL propio
   Ceph RGW: `transito` (sin réplica, borrado automático),
          `estudios-derivados` (DICOMweb estático, copia confirmada en los dos sitios)
 Núcleo: api-clinica = metadatos, estado de cada aporte, SHA-256 por instancia,
         autorización y auditoría; conector FHIR con el bus (consulta de IPS
         y servidor de dominio)
```

### Flujo de ingesta

1. **Bus:** al entrar el paciente en la cola, si dio el consentimiento, el
   conector FHIR lo federa, consulta qué dominios tienen documentos suyos y
   pide a cada uno el IPS. La red aplica además la denegación que el
   paciente haya registrado en Mi Argentina. Lo encontrado queda en la
   caché efímera de la HC; las imágenes, en la práctica, no llegan por esta
   vía.
2. **Subida:** el paciente sube por tus a `transito`. El estado del aporte
   (en tránsito, aceptado, rechazado) va en `api-clinica`.
3. **Cuarentena:** un trabajador en *sandbox* sin red (seccomp, usuario sin
   privilegios, tiempo y memoria acotados) lo procesa con DCMTK o pydicom:
   pone en cero el preámbulo de 128 B (políglota PE/DICOM, CVE-2019-11687);
   aplica listas blancas de *transfer syntax* y SOP Class y límites de
   tamaño; rasteriza o rechaza el PDF encapsulado; analiza malware. Si los
   datos de identificación no coinciden, marca el aviso para el médico.
4. **Registro:** el SHA-256 de cada instancia se registra en `api-clinica`,
   en la misma transacción que la auditoría.
5. **Conversión:** Orthanc lo recibe por la red interna; un trabajador lo
   vuelve a codificar a HTJ2K con OpenJPH y escribe el DICOMweb estático y
   las vistas previas. El navegador solo recibe lo que produjo nuestro
   codificador.
6. **Cierre:** lo rechazado se descarta; lo incompleto se cancela; el resto
   se copia al almacenamiento definitivo y se confirma en los dos sitios. El
   paciente ve primero "recibido" y después "guardado en tu historia
   clínica". Si la copia falla, se reintenta; el archivo sigue en tránsito
   hasta completarla.

### Flujo de lectura

1. El visor pide la lista de estudios con el token de consulta y la prueba
   DPoP. Se valida la firma, el vencimiento, la DPoP y la lista de
   revocadas. OPA comprueba que el `StudyInstanceUID` sea del `paciente_id`
   de la consulta, lo que impide el IDOR. Cada estudio lleva su origen:
   "Red Nacional" o "aportado por el paciente, no verificado".
2. Al abrir una serie, `api-clinica` inserta **una** fila de auditoría y
   emite una firma HMAC sobre `consulta_id` + el prefijo de la serie. Vale
   ≤ 5 min (supuesto), se renueva con la consulta activa y lleva la tasa.
3. El visor pide los cuadros al frente. nginx verifica el HMAC sin llamar a
   nadie, consulta su lista local de consultas cerradas (alimentada por el
   evento de cierre en NATS), aplica `limit_rate` y hace de *proxy* a Ceph RGW
   por mTLS. Las respuestas salen con `no-store` y `no-referrer`, y los logs
   no guardan el *query string*.
4. Al cierre, el frente rechaza esas URL y el visor purga la memoria. No hay
   botón de exportar (control de interfaz, no de seguridad).

### Prioridad del video: presupuesto ligado a la escalera

HTTP no admite DSCP desde el navegador y la red del médico no es nuestra:
la prioridad se impone en el emisor. Con el BWE que mide mediasoup, la
señalización le envía al visor un presupuesto cada 2 s, y el visor descarga
con un *token bucket* sobre `fetch` + `ReadableStream`. El `limit_rate` del
frente es el respaldo. No se agrega ningún componente. La subida del
paciente durante la consulta usa el mismo mecanismo en su app.

| Nivel | Presupuesto de estudios | Qué se descarga |
|---|---|---|
| Reservada | 0 para datos clínicos | Solo recursos estáticos del visor |
| 0 | BWE − 2,5 Mbps, tope 20 Mbps | Todo, en orden de visualización |
| 1 | BWE − 1 Mbps, sin descarga de fondo | Solo la serie abierta |
| 2 | ≤ 15 % del BWE | Vistas previas y un corte a pedido |
| 3 (solo audio) | 0; a pedido explícito del médico, un corte con aviso | Informe en texto |
| 4–5 | 0 | — |

Mientras el paciente espera en la cola, el servidor procesa sus aportes.
Desde la reserva, el dispositivo del médico puede cargar el visor y
establecer la conexión. El informe, las imágenes, los manifiestos y las URL
de acceso se entregan después de la confirmación. El visor prioriza la
primera imagen y aplica el presupuesto de descarga del nivel activo. Al paciente se le manda la
imagen clave fija (≈ 100–300 KB, por HTTP), sin pasar por el SFU.

### Continuidad y fallas

El índice vive en `api-clinica` (Patroni, RPO 0). El almacenamiento
definitivo confirma la copia en los dos sitios antes de dar el aporte por
guardado (RPO 0 desde que es HC); el tránsito no se replica. Antes de
mostrar un estudio se verifica el SHA-256; nunca se muestra un estudio
parcial sin aviso. Lo guardado se lee en ≤ 60 s tras la caída de un sitio,
con el cambio de DNS del frente.

| Falla | Respuesta |
|---|---|
| Bus caído o sin el estudio | El paciente lo sube; la consulta sigue |
| Sitio caído con un aporte en tránsito | Se pierde (no era HC) y se le pide al paciente volver a subirlo |
| Subida sin terminar al cierre | Se cancela y no se guarda; el paciente recibe un aviso |
| Frente caído en un sitio | El otro sitio sirve (RTO de nodo < 30 s); el video no comparte proceso |
| DICOM malicioso | Queda en cuarentena, nunca llega a Orthanc y dispara una alerta |
| DICOM de otra persona | Se muestra con aviso; el médico lo rechaza |
| El enlace del médico o del paciente cae al nivel ≥ 2 | El presupuesto baja o queda en 0; el video conserva su nivel |
| Token robado con su clave DPoP | Solo los estudios de esa consulta, con límite de tasa |
| URL firmada filtrada | Vale ≤ 5 min, para una serie, y muere al cerrar la consulta |

## Consecuencias

- **Positivas:** la lectura escala como servicio de archivos estáticos;
  Orthanc sale del camino crítico; el video no pierde nivel por abrir ni por
  subir un estudio; el parseo DICOM queda en un *sandbox* sin red; no hace
  falta un convenio por institución.
- **Negativas:** código propio (gobernador de descargas y subidas, generador
  DICOMweb estático, HMAC del frente); CPU de transcodificación (supuesto:
  una TC de 500 cortes en 1–2 min con 8 núcleos); almacenamiento de
  ≈ 31,5 TB/año que crece hasta ≈ 315 TB (630 TB con la copia).
- **[Despliegue](despliegue-geografico-y-continuidad.md)** distingue el
  tránsito local de los estudios incorporados a la HC. Si cae el sitio
  durante el tránsito, el paciente puede tener que repetir la subida. La
  etapa definitiva confirma la copia en ambos sitios antes de informar
  que el estudio quedó incorporado.
- **Riesgo aceptado:** un paciente con mala conexión puede no llegar a subir
  una TC antes del cierre, y en ese caso no se guarda. Se acepta para
  proteger el video y porque solo se guarda lo que el médico pudo revisar.
- **Cambio transversal: Ceph RGW en lugar de MinIO.** El repositorio de la
  edición comunitaria de MinIO fue archivado el 25 de abril de 2026, se
  declara sin mantenimiento y se distribuye solo como código fuente
  ([minio/minio](https://github.com/minio/minio)). Se adopta **Ceph RGW**
  (LGPL, API S3 y *object lock*). Su replicación entre sitios es
  asíncrona, así que la copia confirmada en los dos sitios la hace el
  trabajador de cierre de la ingesta, que escribe en el clúster de cada
  sitio. Ceph RGW aloja también los *buckets* protegidos de auditoría
  ([identidad](identidad-y-control-de-acceso.md)) y de respaldo
  ([despliegue](despliegue-geografico-y-continuidad.md)). Orthanc guarda
  en su disco local durante la ingesta, así
  que no se usa su *plugin* de almacenamiento de objetos; el cifrado del
  lado del servidor con claves en OpenBao queda por definir con RGW.
- **Evolución:** la federación con los PACS de cada institución (O3) queda
  documentada para cuando haya convenios.
- **Conflictos:** la URL con alcance de serie, emitida por `api-clinica` y
  verificada en el frente, es la forma concreta de las "URL firmadas de vida
  corta" de identidad.

## Verificación

| Qué se mide | Umbral | Origen |
|---|---|---|
| Solicitud de informe, vista previa, manifiesto o URL en estado Reservada | 403 sin datos ni URL de acceso | regla de identidad |
| Primera imagen útil, serie preparada en servidor, consulta confirmada y nivel 0 | p95 ≤ 2 s desde la apertura | supuesto |
| Primera imagen de una RX sin preparación previa, nivel 0 | p95 ≤ 5 s | supuesto |
| Serie de 150 MB con un enlace del médico ≥ 20 Mbps | p95 ≤ 60 s | supuesto |
| Descensos de la escalera causados por abrir una TC en un enlace de 6 Mbps (`tc netem`) | 0 descensos y 0 congelamientos > 200 ms | prioridad del video (fijada) |
| Descensos de la escalera del paciente causados por subir una TC durante la consulta (`tc netem`) | 0 descensos y 0 congelamientos > 200 ms | prioridad del video (fijada) |
| Subida de 1 GB cortada a la mitad | Se retoma desde donde quedó | elección |
| Estudios guardados o del bus listos al empezar la consulta, con espera ≥ 2 min | ≥ 90 % | supuesto |
| Egreso sostenido del frente por sitio | ≥ 1 Gbps con TTFB p99 ≤ 200 ms | cálculo de carga con margen |
| Aporte rechazado o sin terminar al cierre | No llega al almacenamiento definitivo | elección |
| Aporte guardado tras la caída de un sitio | Presente y con el mismo SHA-256 | RPO 0 de la HC |
| Borrado de una versión protegida o reducción de su plazo de retención | Ceph RGW rechaza ambas operaciones durante el plazo, incluso con credenciales administrativas del *bucket* | *Object Lock* en modo *compliance* |
| Puertos de Orthanc o Ceph RGW alcanzables desde Internet | 0 | elección |
| Corpus de DICOM malformados y políglotas (*fuzzing*) | 0 llegan a Orthanc; 0 caídas fuera del *sandbox* | elección |
| DICOM con otro `PatientID` | Se muestra con el aviso en el 100 % de los casos | elección |
| Estudio de otro paciente pedido con un token válido (IDOR) | 403 siempre | elección |
| URL firmada usada tras cerrar la consulta | 403 en ≤ 1 s | elección |
| Caché en memoria del visor después del cierre | vacía en el 100 % de los casos | elección |
| Lectura tras la caída de un sitio | ≤ 60 s | [despliegue](despliegue-geografico-y-continuidad.md) |
| SHA-256 servido frente al registrado en la HC | coincide en el 100 % de los casos | elección |
