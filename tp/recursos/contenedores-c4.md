# Contenedores C4 de la Plataforma de Telemedicina

```mermaid
flowchart TB
    paciente["Paciente y médico · Personas"]
    farmacia["Personal de farmacia · Persona"]
    redSalud["Red Nacional de Salud Digital · Sistema externo"]
    subgraph plataforma["Plataforma de Telemedicina · Sistema"]
        cliente["Cliente de consulta · Aplicación"]
        portal["Portal de farmacia · Aplicación web"]
        val["Validación · Rol del núcleo clínico"]
        api["Núcleo clínico modular · API"]
        control["Señalización y control de salas · Aplicaciones"]
        medios["SFU y TURN · Procesos de medios"]
        pg[("PostgreSQL · Datos clínicos y outbox")]
        estado[("etcd de medios · Asignación de salas")]
        eventos["NATS y JetStream · Mensajería"]
        relay["Publicador del outbox · Proceso"]
        conector["Conector FHIR · Integración clínica"]
        cliente -->|"HTTPS"| api
        cliente -->|"WSS"| control
        cliente -->|"WebRTC con cifrado por cuadro"| medios
        api -->|"Autorización de consulta"| cliente
        portal -->|"HTTPS"| val
        val -->|"Lectura de evidencia y auditoría"| pg
        api -->|"Transacción clínica"| pg
        control -->|"Lee y actualiza la asignación por generación"| estado
        control -->|"Administra transportes"| medios
        control -->|"Publica y recibe mensajes de señalización"| eventos
        relay -->|"Lee eventos confirmados"| pg
        relay -->|"Publica referencias de eventos"| eventos
        eventos -->|"Tareas de publicación"| conector
        conector -->|"Resultados de publicación"| eventos
        eventos -->|"Resultados de publicación"| api
        conector -->|"Lee documentos por vista de exportación"| pg
    end
    paciente --> cliente
    farmacia --> portal
    conector -->|"FHIR"| redSalud
```

La señalización y el orquestador comparten funciones de control, con
permisos de lectura y escritura distintos sobre la asignación. El
portal se despliega mediante un frontend y un rol de validación en su
propia zona. La protección del tráfico y las dependencias de datos,
firma y estudios completan esta vista a medida que se validen. Las
unidades se ubican en la [vista de despliegue](despliegue-de-nucleos.md).
