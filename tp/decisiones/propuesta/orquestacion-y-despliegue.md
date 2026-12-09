# Orquestación y despliegue

## Contexto

Esta decisión define con qué se ejecutan, actualizan y reponen las unidades
fijadas en la ola 1, y cómo se despliega sin cortar consultas. Qué corre
dónde lo resuelve la [plataforma](plataforma-de-infraestructura.md) y qué
unidades hay, la [descomposición](descomposicion-del-sistema.md).

### Requisitos que la motivan

- **Sin interrumpir la transmisión** y **operación continua** también en
  zonas remotas (PR-001, p. 2): un despliegue o un parche no corta consultas.
- **Protección absoluta del tráfico** (PR-001, p. 2): quien despliega
  ejecuta código en todas las zonas, así que el pipeline es superficie de
  ataque.
- **Solo IaaS** (PR-001, p. 1): EKS, GKE y AKS reprueban. Un Kubernetes
  propio en IaaS con `cloud-controller-manager` crea un balanceador
  gestionado ante cualquier `Service type: LoadBalancer` (conocimiento
  general).
- **Antecedentes:** PR-005 llamó **omisión crítica** a que "el servicio
  interno de Kubernetes enruta el tráfico hacia los pods" conviviera con un
  balanceo propio de SFU sin explicar cómo llega el tráfico externo. PR-007
  criticó una vista física que no mapea sistemas a hardware. EXT-001
  («Patrones a nivel de infraestructura») presenta Kubernetes por recursos,
  *scheduling* y HPA: hay que mostrar que aplica. PR-003 (§4.2) dejó bases,
  broker y almacenamiento fuera del clúster.

### Hechos de base

- **Carga acordada:** 200 consultas activas simultáneas en el pico.
- **Sin elasticidad en colocation:** el hardware se compra para el pico más
  N+1 ([plataforma](plataforma-de-infraestructura.md)). El HPA no compra
  servidores. La única elasticidad real es el desborde de SFU/TURN en IaaS.
- **Pocas unidades sin estado propias:** unas 8 (4 roles del núcleo,
  señalización, orquestador de salas, Keycloak y el frente de estudios).
- **SFU** (conocimiento general): IP pública anunciada, rango UDP amplio
  (p. ej. 40000–49999), CPU sin vecinos y drenaje que debe validarse con la distribución de
  duración de las consultas (media acordada de 10 minutos).
- **Plataforma exige** desplegar SFU/TURN igual en bare metal y en VM de
  IaaS, con la misma automatización, y nada sensible en IaaS.

## Alternativas

### A. Kubernetes autogestionado (RKE2/kubeadm) para todo, con SFU/TURN como DaemonSet con `hostNetwork`

- **Ventajas:** modelo declarativo único, reposición automática, *rolling*,
  PodDisruptionBudgets, admisión por políticas y ecosistema amplio.
- **Desventajas:**
  - Para el SFU, Kubernetes se reduce a un pod por nodo, con red del host y
    CPU fijada: es una VM con más capas. Un rango de 10.000 puertos UDP no
    entra en un Service o NodePort. Con `hostNetwork`, el pod queda en
    general fuera de NetworkPolicy (depende del CNI).
  - Drenar exige `preStop` y ~1 h de gracia; un `kubectl drain` mal hecho
    corta consultas.
  - El borde, como worker del clúster central, pasa a `NotReady` ante una
    partición y guarda credenciales de kubelet hacia el plano de control.
  - El desborde en IaaS deja dos caminos malos: unir nodos a la API central
    desde la nube, o armar un clúster en IaaS, con Secrets en etcd y la
    tentación de los LB gestionados.
  - Un plano de control único gobierna la DMZ, la zona del HSM, el borde y
    la IaaS, y deshace la separación por zonas de la descomposición.
  - Obliga a aclarar en cada diagrama que el medio no pasa por kube-proxy
    (la ambigüedad de PR-005), y suma su ciclo de parches (menores cada ~4
    meses, CNI, etcd, *ingress*; conocimiento general).
- **Veredicto:** descartada.

### B. Mixto: Kubernetes acotado para el núcleo sin estado y VMs para el resto

- **Ventajas:** el medio nunca toca el *scheduler* (cierra PR-005); sigue
  a PR-003; reposición declarativa del núcleo.
- **Desventajas:** un segundo modelo operativo por sitio (etcd, CNI,
  *ingress*, admisión) para tres roles que no escalan en caliente;
  NetworkPolicy pasa a ser otra frontera crítica.
- **Veredicto:** segunda opción, aceptable solo en la variante **B2**:
  - un clúster RKE2 por colocation, con perfil CIS y sin estirarlo entre
    sitios;
  - sin Kubernetes en IaaS ni en el borde, y sin `cloud-controller-manager`;
  - solo `api-clinica`, `relay-outbox` y Keycloak;
  - ningún pod con `hostNetwork`, NetworkPolicy con denegación por defecto y
    Secrets solo como referencias a OpenBao;
  - admisión de imágenes firmadas solamente.

### C. Nomad + Consul

- **Ventajas:** más simple que Kubernetes; red del host nativa; clientes
  que toleran el WAN.
- **Desventajas:** licencia BSL 1.1 desde 2023 (conocimiento general, a
  verificar), no OSI en la pieza que ejecuta todo; Consul duplica el
  descubrimiento usado por el control de medios.
- **Veredicto:** descartada.

### D. Sin orquestador de contenedores: SO inmutable común + contenedores OCI firmados bajo systemd

- **Ventajas:** un solo modelo en colocation, borde e IaaS; cada salto
  del tráfico tiene nombre; las zonas son límites físicos y de red; borde y
  desborde sin plano de control remoto; menos software crítico.
- **Desventajas:** la ubicación se fija en el inventario, sin *scheduler*
  (manejable con ~8 unidades y hardware fijo); azul-verde y drenaje son
  código propio a probar; reponer un host en colocation lleva horas (lo
  cubre N+1).

### Descartadas sin más

- **Kubernetes gestionado o serverless:** reprueban (PR-001, p. 1).
  EXT-001 además descarta serverless para procesos duraderos.
- **OpenStack:** nube privada multiinquilino innecesaria.
- **Imagen de máquina por unidad:** reconstruye la máquina por cada cambio
  de código, sin ganancia de seguridad frente a D.

## Elección

**D como base del borrador.** Contenedores OCI bajo systemd/Podman,
VMs KVM en el núcleo y servidores dedicados de medios. El sistema
operativo inmutable, Quadlet, las imágenes firmadas y el uso de
OpenTofu y Ansible son la implementación propuesta. Kubernetes
autooperado (B2) se evaluó por su reposición automática ante una
falla. Para cargas ubicadas en hosts y redes concretas, D reduce
el plano de control a costa de automatizar reposición y despliegue.

- **SO:** se construye con `mkosi` (LGPL-2.1), con raíz dm-verity y UKI
  firmado para Secure Boot, y es idéntico en colocation, borde e IaaS. Bare
  metal arranca por PXE propio; KVM e IaaS, por OpenTofu.
- **Unidades:** cada una es una imagen OCI que sale del pipeline único de la
  descomposición. Se fija por *digest* en un Quadlet versionado y corre con
  raíz de solo lectura. No hay `podman run` manual en producción.
- **Hardware:** SFU/TURN en bare metal; núcleo en VMs **libvirt/KVM**
  (Proxmox VE solo con interfaz y API en la red de administración, con MFA).

Así se resolvió el debate:

- **Por qué no Kubernetes.** Los dos arquitectos llegaron a D por razones
  independientes.
  R (operación): el SFU con `hostNetwork` es una VM con más capas, el borde
  queda `NotReady` ante una partición y el HPA no compra hardware. S
  (seguridad): un plano de control único colapsa las zonas y amplía la
  superficie en IaaS.
- **Empaquetado.** S proponía una imagen de VM por unidad. Concedió el
  esquema OCI sobre SO común: una CVE del SO se corrige reconstruyendo una
  sola imagen, una CVE de librería solo exige reconstruir una capa, y lo
  importante (nada sin firmar arranca y la raíz es inmutable) se logra en
  las dos capas.
  *Condiciones de S:* `policy.json` con `sigstoreSigned` para el registro
  propio y `reject` por defecto; registro propio en colocation, que IaaS solo
  lee por el túnel; *rootless* donde se pueda; SFU con `--network host`, sin
  `--privileged` y con capacidades mínimas.
- **Licencias.** Terraform y Packer son BSL desde 2023 (conocimiento
  general, a verificar). S aceptó OpenTofu (MPL 2.0) y `mkosi` con el mismo
  criterio con el que descartó Nomad.
- **Hosts por zona** (S): las VMs de `validacion` (DMZ) y `firma` (HSM) no
  comparten host físico con otras zonas ni entre sí, para que un escape del
  hipervisor no cruce las fronteras.
- **Modo urgente.** Ante un incidente que requiere intervenir antes
  del fin del drenaje, operaciones puede autorizar una migración al
  destino de reserva. Se registra la autorización y se miden el corte
  y la tasa de reconexión. La rama urgente se prueba aparte del despliegue
  habitual.
- **Credenciales del desborde.** R señaló que el SFU/TURN en IaaS necesita
  algún secreto. S propuso que ninguna credencial sirva más allá del propio
  nodo (ver Consecuencias):
  OpenTofu pasa por cloud-init un **token de arranque de un solo uso** que
  vence en minutos; el nodo lo canjea ante el orquestador de salas por el
  túnel, sin hablar con OpenBao, y recibe un **JWT NATS por nodo** limitado a
  `medios.sfu.<nodo>.>` (vida de horas) y un **secreto HMAC de TURN propio**.
  El certificado DTLS se genera localmente. Todo se revoca al dar el nodo de
  baja; el mecanismo criptográfico queda en
  [protección del tráfico](proteccion-del-trafico.md).

### Condiciones para actualizar

La entrevista eligió para el borrador el drenaje de medios, el cambio
gradual del núcleo y el aplazamiento del mantenimiento que reduzca la
reserva. El control de capacidad y la
[verificación por flujo](monitoreo-y-verificacion-operativa.md) deciden
si el lote puede avanzar. Las migraciones de datos deben conservar la
compatibilidad con la versión anterior durante el cambio y la reversión.

Para cada nodo de medios se aplican los
[plazos de drenaje aceptados](../aceptado/plazos-de-drenaje-de-medios.md).

El desarrollo se organiza por iteraciones que resuelven escenarios
observables. El pipeline comprueba fronteras de módulos, compatibilidad
de contratos y políticas de acceso, y emite imágenes versionadas para
preproducción. Antes de promover un cambio se ensayan cargas y fallas
que afectan sus atributos. Así se ejercitan los caminos de recuperación
antes del despliegue real, a costa de mantener un entorno representativo
y datos sintéticos (EXT-001, «Attribute Driven Design» · PR-001, p. 1).

### Estrategia por unidad

| Unidad | Despliegue | Reposición ante falla |
|---|---|---|
| SFU mediasoup / coturn | **Drenaje:** las salas activas pueden terminar en su nodo y las nuevas van a destinos elegibles. Solo se retira el lote si cada núcleo todavía puede cubrir 200 consultas por sí solo. Se comprueba primero el canario y se aplican los [plazos de alerta y reprogramación](../aceptado/plazos-de-drenaje-de-medios.md) | El orquestador reasigna y el cliente hace ICE restart ([asignación](asignacion-de-servidores-de-medios.md)); OpenTofu repone la VM en IaaS |
| Señalización, orquestador de salas | *Rolling* por lotes; el cliente reconecta el WebSocket y la asignación sigue en el etcd de medios | Instancias N+1; HAProxy saca la caída |
| `api-clinica`, `relay-outbox`, Keycloak | **Azul-verde** detrás de HAProxy (par con keepalived); migraciones de esquema *expand/contract* | N+1 por sitio; para volver atrás se mueve el peso en HAProxy |
| `validacion` (DMZ) | Azul-verde detrás de su propio HAProxy, con credenciales de pipeline de la DMZ | Igual |
| `firma` (zona del HSM) | **Una instancia por vez** (son dos), con aprobación de dos personas | La otra instancia atiende |
| PostgreSQL/Patroni, etcd, NATS, OpenBao | Una réplica por vez; `switchover` antes de tocar el primario; nunca se pierde el quórum | Mecanismos propios de cada producto |
| Ceph RGW | Actualizar por lotes, comprobando la salud de Ceph y el acceso a los *buckets* de estudios, auditoría y respaldos antes de avanzar | Retirar la instancia afectada del servicio y verificar que las demás sigan atendiendo la API S3 |

### Unidad → vista física

| Unidad | Tipo de nodo | Sitio | Zona |
|---|---|---|---|
| SFU + coturn | bare metal (desborde: VM IaaS) | 2 colocation, borde provincial, IaaS nacional | medios |
| Señalización, orquestador | VM libvirt | 2 colocation | medios |
| `api-clinica`, `relay-outbox`, Keycloak, frente de estudios | VM libvirt | 2 colocation | núcleo |
| `validacion` + HAProxy de la DMZ | VM libvirt en hosts propios | 2 colocation | DMZ |
| `firma` + HSM | VM libvirt en hosts propios + HSM físico | 2 colocation | HSM |
| PostgreSQL, NATS, Ceph RGW, OpenBao, registro de imágenes | bare metal o VM libvirt | AMBA y Córdoba | datos |
| etcd clínico y etcd de medios | VMs separadas por clúster | Un votante por clúster en AMBA, Córdoba y [Gran Mendoza](../aceptado/ubicacion-del-testigo-de-quorum.md) | coordinación |
| *Leaf node* NATS (cuenta de medios) | contenedor en el nodo SFU | borde | medios |

## Justificación

- **Cero fluctuación:** no hay kube-proxy, *overlay* ni NAT de pod entre el
  paquete y el SFU, y la CPU del SFU no tiene vecinos.
- **Sin interrumpir:** azul-verde en el núcleo y drenaje en medios; ninguna
  sala viva se toca sin ICE restart controlado.
- **Continuidad y zonas remotas:** un nodo de borde aislado sigue sirviendo
  sus salas, y el desborde arranca de imagen sin unirse a ningún clúster.
- **PR-005 y PR-007:** cada salto tiene nombre. El núcleo pasa por DNS
  propio → HAProxy → instancia, y el medio por cliente → IP:puerto del SFU
  asignado. La tabla anterior mapea cada unidad a un nodo y a una zona.
- **Seguridad:** zonas como límites físicos y de red con credenciales de
  despliegue separadas; ningún plano de control abre todas las zonas.
- **Costo y operación:** un solo modelo en los tres tipos de sitio, sin
  plano de control por sitio; el HPA no aporta con hardware fijo (EXT-001).
- **PR-001, p. 1:** todo es OSI y autoalojado: OpenTofu, Ansible, Podman,
  `mkosi`, libvirt, HAProxy y PowerDNS.

## Consecuencias

- **Controles obligatorios:**
  - Credenciales de despliegue por zona (medios, núcleo, DMZ, HSM), de vida
    corta, emitidas por OpenBao.
  - SSH solo con certificados cortos de OpenBao (por defecto, ninguno a
    producción; emergencia auditada).
  - Borde con LUKS + TPM sobre la imagen `mkosi` verificada; si falla la
    atestación no arranca y lo cubre el N+1 regional.
  - Ningún secreto en imágenes OCI ni de SO (escaneo).
  - La política del plan de OpenTofu rechaza clústeres, LB y DNS gestionados.
- **Código y hardware propios:** *playbooks* de azul-verde y drenaje (este
  existiría con cualquier alternativa), canje del token de arranque, y un
  par de hosts por zona (DMZ y HSM) en cada sitio.
- **Conflicto con [plataforma](plataforma-de-infraestructura.md),** que
  corrige el moderador sin cambiar su elección:
  - debe nombrar **OpenTofu** en lugar de Terraform, y `mkosi` en lugar de
    Packer;
  - su regla y su verificación de "ningún secreto en IaaS" deben decir
    "**ninguna credencial de larga vida ni de alcance mayor que el propio
    nodo**".
- **[Protección del tráfico](proteccion-del-trafico.md)** fija emisión,
  rotación y revocación de las credenciales por nodo. **Revisión:** se
  reevalúa B2 si el núcleo supera ~20 unidades o hay elasticidad en
  colocation.

## Verificación

| Qué | Umbral | Origen |
|---|---|---|
| Despliegue azul-verde del núcleo con 200 consultas activas | 0 consultas cortadas; 0 respuestas 5xx en el cambio | PR-001, p. 2 |
| Drenaje planificado de un SFU en hora pico, con una sala que supera 60 min de drenaje | Alerta a los 30 min, lote suspendido a los 60 min y 0 salas cortadas | [decisión de drenaje](../aceptado/plazos-de-drenaje-de-medios.md) |
| Migración anticipada por intervención urgente | Registrar autorización y medir el tiempo de recuperación contra el objetivo de la topología | [topología](topologia-de-transmision-de-video.md) |
| Rotación completa de los SFU de una región por drenaje | ≤ 12 h | supuesto, consistente con el parche de CVE |
| Parche de una CVE crítica, del aviso a producción | ≤ 72 h en modo normal; ≤ 4 h en modo de emergencia | supuesto |
| Vuelta atrás del núcleo | ≤ 5 min | supuesto |
| Desborde: de la imagen a la sala asignable | ≤ 5 min | [plataforma](plataforma-de-infraestructura.md) |
| Nodo de borde aislado del centro durante 1 h | sus salas en curso siguen sin cortes | PR-001, p. 2 |
| Imagen OCI o de SO sin firma válida | no arranca (100 %) | regla de la elección |
| Credencial del pipeline de medios usada contra la DMZ o la zona del HSM | 0 éxitos | [descomposición](descomposicion-del-sistema.md) |
| JWT o HMAC de un nodo de desborde usado contra otro SFU, otra sala o un sujeto clínico | 0 éxitos | regla de la elección |
| Token de arranque reutilizado o vencido | rechazado (100 %) | regla de la elección |
| VMs de `validacion` o `firma` en un host compartido con otra zona | 0 | regla de la elección |
| Escaneo de imágenes en busca de secretos | 0 hallazgos | [plataforma](plataforma-de-infraestructura.md) |
| Deriva de configuración (`ansible --check`, `tofu plan`) | 0 diferencias en producción | supuesto |
| Plan de OpenTofu con un recurso IaaS fuera de la lista blanca | rechazado (100 %) | PR-001, p. 1 |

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
