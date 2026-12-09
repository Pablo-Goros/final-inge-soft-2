# Contenedores C4 de la Plataforma de Telemedicina

La vista de contenedores se divide en dos figuras para que se pueda leer
en una página: la consulta con el plano de medios, y el núcleo clínico
con recetas, estudios e integraciones. Las dos comparten el Cliente de
consulta, `api-clinica`, PostgreSQL/Patroni y NATS/JetStream.

## Consulta y plano de medios

```mermaid
%% salida: c4-contenedores-consulta.png
flowchart TB
    personas("Paciente y médico<br/>[Personas]")
    cliente["Cliente de consulta<br/>[Web o app nativa]<br/>WebRTC con<br/>SFrame y MLS"]

    subgraph plataforma["Plataforma de Telemedicina"]
        keycloak["Keycloak<br/>[Identidad]<br/>Cuentas y tokens"]
        api["api-clinica<br/>[Java, Spring]<br/>Atención y<br/>datos clínicos"]
        senal["Señalización<br/>[Node.js/TS]<br/>Ingreso, sala<br/>y mensajes MLS"]
        turn["coturn<br/>[TURN]<br/>Relay por<br/>UDP y TLS 443"]
        pg[("PostgreSQL/<br/>Patroni<br/>Datos clínicos")]
        nats[("NATS/JetStream<br/>Mensajes de sala<br/>y eventos")]
        orq["Orquestador<br/>de salas<br/>[Node.js/TS]<br/>Principal y reserva"]
        sfu["SFU mediasoup<br/>[C++ y Node.js]<br/>Reenvía medios<br/>cifrados"]
        etcdm[("etcd de medios<br/>[3 votos]<br/>Asignación")]
    end

    personas --> cliente
    cliente -->|"OIDC"| keycloak
    cliente -->|"HTTPS<br/>con DPoP"| api
    cliente -->|"WSS<br/>con DPoP"| senal
    cliente -.->|"TURN/TLS 443<br/>si hace falta"| turn
    cliente ==>|"SFrame sobre<br/>DTLS-SRTP"| sfu
    turn -.->|"UDP"| sfu
    api -->|"SQL/TLS"| pg
    senal -->|"MLS ordenado"| nats
    senal -->|"Asignación<br/>NATS"| orq
    senal -->|"Transportes<br/>NATS"| sfu
    senal -->|"Lee"| etcdm
    orq -->|"Escribe<br/>con quórum"| etcdm
    orq -->|"Escucha latidos<br/>NATS"| sfu

    classDef persona fill:#fbf4e8,stroke:#8a6d3b
    classDef clinico fill:#ebf2f8,stroke:#38556f
    classDef medios fill:#edf6f3,stroke:#49756d
    class personas persona
    class cliente,keycloak,api,pg clinico
    class senal,orq,sfu,turn,etcdm,nats medios
    style plataforma fill:#f7f9fc,stroke:#8297a9
```

## Núcleo clínico, recetas, estudios e integraciones

```mermaid
%% salida: c4-contenedores-nucleo.png
flowchart TB
    cliente["Cliente de consulta<br/>[Web o app nativa]"]
    farmaceutico("Farmacéutico<br/>[Persona]")

    subgraph plataforma["Plataforma de Telemedicina"]
        portal["Portal de farmacias<br/>[Aplicación web]<br/>Escaneo del QR"]
        api["api-clinica<br/>[Java, Spring]<br/>Atención, HC,<br/>recetas y estudios"]
        estudios["Ingesta y frente<br/>de estudios<br/>[tus, nginx]<br/>Subida y DICOMweb"]
        validacion["validacion<br/>[Java, EU DSS]<br/>DMZ de farmacias"]
        pg[("PostgreSQL/<br/>Patroni<br/>HC, recetas,<br/>auditoría, outbox")]
        orthanc["Orthanc<br/>Ingesta DICOM"]
        rgw[("Ceph RGW<br/>Objetos clínicos<br/>Clúster en cada núcleo")]
        firma["firma<br/>[Java, EU DSS]<br/>Zona de firma"]
        relay["relay-outbox<br/>[Java]<br/>Publica eventos"]
        hsm[("HSM y OpenBao<br/>Claves y PKI")]
        nats[("NATS/JetStream<br/>Eventos durables")]
        conector["Conector FHIR<br/>[Java]<br/>Integración"]
    end

    certificadores["Certificadores<br/>[Externos]"]
    registros["REFEPS<br/>[Externo]"]
    red["Red Nacional de<br/>Salud Digital<br/>[Externo]"]

    farmaceutico --> portal
    cliente -->|"HTTPS<br/>con DPoP"| api
    cliente -->|"tus y<br/>DICOMweb"| estudios
    portal -->|"CUIR y hash<br/>HTTPS"| validacion
    api -->|"SQL/TLS"| pg
    validacion -->|"Funciones<br/>de recetas"| pg
    estudios -->|"DICOM"| orthanc
    estudios -->|"S3 sobre mTLS"| rgw
    api -->|"Pide la firma<br/>mTLS"| firma
    relay -->|"Lee el outbox"| pg
    firma -->|"PKCS#11"| hsm
    relay -->|"Publica"| nats
    nats -->|"Tareas"| conector
    firma -->|"HTTPS"| certificadores
    firma -->|"Matrícula"| registros
    conector -->|"FHIR"| red

    classDef persona fill:#fbf4e8,stroke:#8a6d3b
    classDef externo fill:#f2f2f2,stroke:#7a7a7a,stroke-dasharray:4 3
    classDef clinico fill:#ebf2f8,stroke:#38556f
    classDef medios fill:#edf6f3,stroke:#49756d
    classDef restringida fill:#f5eef8,stroke:#715881
    class farmaceutico persona
    class certificadores,registros,red externo
    class cliente,portal,api,estudios,pg,orthanc,rgw,relay,conector clinico
    class nats medios
    class validacion,firma,hsm restringida
    style plataforma fill:#f7f9fc,stroke:#8297a9
```

Los colores separan el núcleo clínico, el plano de medios y las zonas
restringidas. La línea gruesa es el camino del audio y el video; la
punteada, el relay TURN cuando falta la ruta directa. Todos los
servicios obtienen sus certificados mTLS de OpenBao; esas flechas se
omiten para que la figura sea legible. HAProxy y PowerDNS forman parte
del ingreso y se ubican en la [vista física](vistas-4-mas-1.md).
Señalización, orquestador y SFU se comunican por NATS con permisos por
sujeto. Keycloak verifica la identidad en el alta contra RENAPER o Mi
Argentina, como muestra el [contexto](contexto-c4.md).
