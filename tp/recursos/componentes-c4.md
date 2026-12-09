# Componentes C4 de la Plataforma de Telemedicina

Se bajan a componentes los dos contenedores cuyas responsabilidades
críticas no se ven en la vista de contenedores: el control del plano de
medios y `api-clinica`.

## Plano de medios

```mermaid
%% salida: c4-componentes-medios.png
flowchart TB
    cliente["Cliente de consulta<br/>[Contenedor]"]

    subgraph senal["Señalización [Node.js/TypeScript]"]
        sala["Gestor de conexión<br/>y sala<br/>Token, DPoP, admisión"]
        ds["Secuenciador MLS<br/>Mensajes de claves<br/>en orden"]
        destino["Cliente de asignación<br/>Destino, transportes<br/>y recuperación"]
        topes["Control de topes<br/>Tope de bitrate al<br/>emisor cada 1–2 s"]
    end

    subgraph orquestador["Orquestador de salas [Node.js/TypeScript]"]
        asignador["Asignador<br/>Principal y reserva<br/>entre los SFU vivos;<br/>generación con CAS"]
        salud["Monitor de salud<br/>Latido cada 500 ms,<br/>vencido a los 2 s"]
    end

    sfu["SFU mediasoup<br/>[Contenedor]<br/>Agente y workers"]
    nats[("NATS/JetStream<br/>[Contenedor]")]
    etcdm[("etcd de medios<br/>[Contenedor]")]

    cliente -->|"WSS"| sala
    sala --> ds & destino & topes
    ds -->|"ds.sala"| nats
    destino -->|"orq.asignar"| asignador
    destino -->|"Lee"| etcdm
    destino -->|"sfu.id.ctl"| sfu
    topes -->|"Estimación<br/>por receptor"| sfu
    asignador -->|"CAS"| etcdm
    salud -->|"Escucha<br/>sfu-estado"| sfu
    cliente ==>|"SFrame sobre<br/>DTLS-SRTP"| sfu

    classDef medios fill:#edf6f3,stroke:#49756d
    classDef clinico fill:#ebf2f8,stroke:#38556f
    class sala,ds,destino,topes,asignador,salud,sfu,etcdm,nats medios
    class cliente clinico
    style senal fill:#f7f9fc,stroke:#8297a9
    style orquestador fill:#f7f9fc,stroke:#8297a9
```

Los sujetos de NATS identifican cada intercambio: `orq.asignar` para
pedir la asignación, `sfu-estado` para los latidos, `sfu.<id>.ctl` para
las órdenes al SFU y `ds.<sala>` para los mensajes MLS ordenados por
JetStream. La señalización solo lee el etcd de medios; el orquestador es
su único escritor.

## api-clinica

```mermaid
%% salida: c4-componentes-api-clinica.png
flowchart TB
    cliente["Cliente de consulta<br/>[Contenedor]"]
    keycloak["Keycloak<br/>[Contenedor]"]

    subgraph api["api-clinica [Java, Spring Boot y Spring Modulith]"]
        seguridad["Filtro de seguridad<br/>Token, DPoP y<br/>política OPA"]
        atencion["Atención<br/>Cola, reserva<br/>y confirmación"]
        hc["Historia clínica<br/>Solo inserción,<br/>aportes y<br/>consentimiento"]
        recetas["Recetas<br/>Emisión y pedido<br/>de firma"]
        estudios["Estudios<br/>Metadatos y<br/>URL firmadas"]
        transaccion["Auditoría,<br/>idempotencia y outbox<br/>En la transacción"]
    end

    pg[("PostgreSQL/Patroni<br/>[Contenedor]<br/>Esquemas por módulo")]
    firma["firma<br/>[Contenedor]"]
    relay["relay-outbox<br/>[Contenedor]"]

    cliente -->|"HTTPS con DPoP"| seguridad
    keycloak -->|"Claves públicas<br/>JWKS"| seguridad
    seguridad --> atencion & hc & recetas & estudios
    atencion & hc & recetas & estudios --> transaccion
    transaccion -->|"SQL/TLS"| pg
    recetas -->|"mTLS"| firma
    relay -->|"Lee el outbox"| pg

    classDef clinico fill:#ebf2f8,stroke:#38556f
    classDef restringida fill:#f5eef8,stroke:#715881
    class cliente,keycloak,seguridad,atencion,hc,recetas,estudios,transaccion,pg,relay clinico
    class firma restringida
    style api fill:#f7f9fc,stroke:#8297a9
```

Cada módulo de Spring Modulith tiene su esquema y su rol en PostgreSQL.
Las dependencias permitidas entre módulos se verifican en CI. La
autorización se evalúa en el proceso, sin llamadas remotas por acceso.
