# Escrituras clínicas ante la caída de un sitio

Diagramas del punto crítico «Escrituras clínicas durante la caída de un
sitio». La secuencia muestra cuándo una observación se da por confirmada y
qué pasa si se pierde la respuesta antes o después del `COMMIT`, o si cae
un sitio. El diagrama de clases muestra las tablas principales de la
historia clínica.

## Guardado de una observación

```mermaid
%% salida: secuencia-escritura-clinica.png
sequenceDiagram
    participant Med as Médico
    participant Cli as Cliente de consulta
    participant API as api-clinica
    participant PA as PostgreSQL/Patroni primario (AMBA)
    participant PB as Réplica síncrona (Córdoba)

    Med->>Cli: Guarda una observación
    Note over Cli: Queda Pendiente en la bandeja cifrada, con su clave de idempotencia
    Cli->>API: Envía la observación con la clave (HTTPS, fuera del camino de los medios)
    API->>PA: INSERT de entrada, auditoría, clave y outbox en una transacción
    PA->>PB: WAL del COMMIT
    alt Copia remota disponible
        PB-->>PA: Acuse de persistencia
        PA-->>API: COMMIT confirmado
        API-->>Cli: Confirmada
        Note over Cli: Se borra de la bandeja
    else Se pierde la respuesta antes del COMMIT
        API--xCli: Sin respuesta
        Note over PA: La transacción se revierte: no quedó nada
        Cli->>API: Reintenta con la misma clave
        API->>PA: Procesa la observación por primera vez
    else Se pierde la respuesta después del COMMIT
        API--xCli: Sin respuesta
        Cli->>API: Reintenta con la misma clave
        API->>PA: INSERT choca con UNIQUE de la clave
        PA-->>API: Devuelve la entrada existente
        API-->>Cli: Confirmada, una sola vez
    else Cae Córdoba: no hay copia remota
        Note over PA: El COMMIT espera el acuse y no se confirma
        API-->>Cli: 503 con Retry-After
        Note over Cli: Sigue Pendiente y la llamada no se corta
        Cli->>API: Reintenta con la misma clave cuando vuelve la copia remota
        API-->>Cli: Confirmada o entrada existente
    else Cae AMBA: cae el primario
        Note over PA,PB: Patroni promueve la réplica de Córdoba en 60 s o menos (supuesto)
        Note over PB: Conserva todo lo confirmado, pero no tiene copia remota
        Cli->>API: Reintenta con la misma clave
        API-->>Cli: 503 con Retry-After hasta que vuelva una réplica en AMBA
        Note over Cli: Lectura degradada del historial para el médico asignado
    end
```

## Modelo de la historia clínica

```mermaid
%% salida: clases-historia-clinica.png
classDiagram
    direction LR
    class Consulta["Consulta (atención)"] {
        id : UUID
        paciente_id : UUID
        profesional_id : UUID
        estado
        cerrada_en : timestamptz
    }
    class Entrada["hc.entrada"] {
        id : UUIDv7
        paciente_id : UUID
        consulta_id : UUID
        profesional_id : UUID
        tipo : recurso FHIR R4
        cuerpo : jsonb
        hash_contenido : SHA-256
        idempotency_key : UNIQUE
        reemplaza_a : UUIDv7
        motivo_correccion
        diferida : boolean
        hora_autoria : timestamptz
        hora_recepcion : timestamptz
    }
    class Aporte["hc.aporte_paciente"] {
        id : UUID
        paciente_id : UUID
        consulta_id : UUID
        tipo : documento o estudio
        estado : en tránsito, aceptado, rechazado
        clave_objeto : Ceph RGW
        sha256
    }
    class Perfil["hc.perfil_declarado"] {
        paciente_id : UUID
        version : int
        datos : jsonb
        vigente_desde : timestamptz
    }
    class Auditoria["Evento de auditoría"] {
        actor
        accion
        recurso
        hora : timestamptz
        hash_encadenado
    }
    class Raiz["Raíz Merkle sellada (WORM)"] {
        intervalo : 60 s
        raiz : SHA-256
    }
    class Outbox["outbox"] {
        id : UUID
        tipo_evento : entrada.confirmada
        referencia : id, consulta, profesional, hash
    }

    Consulta "1" --> "0..*" Entrada : registra
    Consulta "1" --> "0..*" Aporte : recibe
    Entrada "0..1" --> "0..1" Entrada
    Entrada "1" --> "1" Auditoria : misma transacción
    Entrada "1" --> "1" Outbox : misma transacción
    Auditoria "1..*" --> "1" Raiz : se sella cada 60 s
```

`hc.entrada` es de solo inserción: el rol de la aplicación solo tiene
`INSERT` y `SELECT`, y un *trigger* rechaza `UPDATE` y `DELETE`. Una
corrección es una fila nueva con `reemplaza_a` y motivo.
