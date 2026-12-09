# Vistas lógica, de desarrollo y física de la Plataforma de Telemedicina

## Vista lógica

La vista muestra responsabilidades y dependencias. El cliente usa conexiones
independientes para las operaciones clínicas, la señalización y los medios.

```mermaid
flowchart TB
    cliente["Cliente de consulta"]
    portal["Portal de farmacias"]
    api["api-clinica<br/>Acceso y consentimiento"]
    modulos["Módulos clínicos<br/>Atención e historia clínica<br/>Recetas y estudios"]
    firma["firma<br/>Firma remota del médico"]
    validacion["validacion<br/>Firma y vigencia"]
    registro["Registro de recetas<br/>PDF firmado y estado"]
    senal["Señalización<br/>Ingreso y reconexión"]
    orq["Orquestador de salas<br/>Destino y reserva"]
    sfu["SFU y TURN<br/>Reenvío cifrado"]

    cliente -->|Consulta clínica| api
    cliente -->|Control de la llamada| senal
    senal --> orq --> sfu
    api --> modulos
    modulos -->|Solicita firma| firma
    modulos -->|Registra emisión| registro
    portal --> validacion
    validacion -->|Consulta la receta| registro

    classDef clinico fill:#ebf2f8,stroke:#38556f
    classDef medios fill:#edf6f3,stroke:#49756d
    class api,modulos,firma,registro,validacion clinico
    class senal,orq,sfu medios
```

## Vista de desarrollo

El núcleo comparte una versión. Cada unidad se empaqueta como una imagen OCI
y las imágenes de `validacion` y `firma` incluyen los módulos de su función.

```mermaid
flowchart TB
    repo["Repositorio único<br/>Código, políticas y configuración"]
    ci["Integración continua<br/>Fronteras de módulos, contratos y pruebas"]
    empaquetado["Una versión del núcleo<br/>Imágenes OCI por rol o unidad"]
    api["api-clinica y relay-outbox<br/>Una imagen por rol"]
    reducido["validacion y firma<br/>Una imagen reducida por rol"]
    medios["Plano de medios<br/>Imágenes por unidad"]
    registro["Registro propio de imágenes<br/>Firma y digest por imagen"]
    pre["Preproducción<br/>Escenarios de carga, fallas y permisos"]
    destino["Despliegue por zona<br/>Quadlet, Podman y systemd"]
    repo --> ci --> empaquetado
    empaquetado --> api & reducido & medios
    api & reducido & medios --> registro
    registro --> pre --> destino
```

## Vista física. Dominios de despliegue

AMBA y Córdoba tienen operadores distintos. Cada núcleo tiene capacidad
propia para sostener hasta 200 consultas activas al caer el otro.
El testigo de quórum se ubica en Gran Mendoza (Cuyo). El establecimiento
debe acreditar independencia de rutas físicas, operadores, tránsito,
energía y acceso operativo respecto de ambos núcleos.

```mermaid
%% salida: vista-fisica-sitios.png
flowchart TB
    cliente["Pacientes y médicos"]
    subgraph nucleos[" "]
        direction LR
        amba["AMBA · Operador 1<br/>Capacidad propia<br/>Hasta 200 consultas"]
        cba["Córdoba · Operador 2<br/>Capacidad propia<br/>Hasta 200 consultas"]
        amba <-->|"Dos rutas WireGuard<br/>WAL/TLS y espejo JetStream"| cba
    end
    testigo["Testigo de quórum<br/>Gran Mendoza (Cuyo)<br/>Un voto por clúster etcd"]
    extra["Medios adicionales en Argentina<br/>Bordes con SFU y TURN<br/>Desborde opcional en VMs IaaS"]

    cliente -->|HTTPS/WSS y medios| nucleos
    cliente -.->|"WebRTC/TURN<br/>si se asigna"| extra
    nucleos <-->|etcd por mTLS desde ambos sitios| testigo
    style nucleos fill:#f7f9fc,stroke:#8297a9
    classDef adicional fill:#edf6f3,stroke:#49756d
    class extra,testigo adicional
```

El testigo aloja dos VMs con redes y credenciales separadas, una por
clúster etcd. Cada clúster tiene un voto en cada sitio y requiere dos
de sus tres votos. El testigo conserva estado de coordinación. Las
réplicas clínicas se alojan en los núcleos.

[Decisión de ubicación del testigo](../decisiones/aceptado/ubicacion-del-testigo-de-quorum.md).

## Vista física. Zonas y conexiones de un núcleo

El esquema de zonas se repite en AMBA y Córdoba. El ingreso HTTPS y WSS
y el destino asignado de WebRTC son trayectos distintos.

```mermaid
%% salida: vista-fisica-nucleo.png
flowchart TB
    publico["Accesos públicos<br/>Consultas y farmacias"]
    ingreso["Ingreso clínico<br/>HAProxy · VMs KVM"]
    dmz["DMZ · hosts propios<br/>HAProxy, portal y validacion<br/>VMs KVM"]
    app["Aplicaciones · VMs KVM<br/>api-clinica y relay-outbox<br/>Keycloak, conector FHIR y estudios"]
    control["Control de salas · VMs KVM<br/>Señalización y orquestador"]
    sfus["Hosts de medios<br/>SFU mediasoup y coturn"]
    datos["Datos · hosts o VMs KVM<br/>PostgreSQL/Patroni, Ceph RGW<br/>NATS/JetStream, etcd, OpenBao"]
    hsm["Firma · hosts propios<br/>VMs de firma y dos HSM físicos"]

    publico -->|"Consulta<br/>HTTPS/WSS 443/TCP"| ingreso
    publico -->|"Farmacia<br/>HTTPS 443/TCP"| dmz
    publico -.->|"WebRTC por UDP<br/>o relay TURN"| sfus
    ingreso -->|HTTPS| app
    ingreso -->|WSS| control
    control -->|Control de sala| sfus
    app ---->|"SQL/TLS<br/>S3 sobre TLS"| datos
    dmz ---->|SQL/TLS limitado| datos
    app -->|mTLS| hsm
    classDef medios fill:#edf6f3,stroke:#49756d
    classDef restringida fill:#f5eef8,stroke:#715881
    class control,sfus medios
    class dmz,hsm restringida
```

Los clientes se conectan al SFU anunciado o a coturn si necesitan relay.
El enlace entre núcleos protege la replicación y la coordinación. La
confirmación de una escritura clínica exige acuse durable en el otro sitio.
