# Admisión, confirmación y reconexión de una consulta

Diagramas del punto crítico «Atención bajo demanda y reconexión». La
secuencia muestra cómo un pedido pasa a consulta confirmada y qué pasa si
la reserva vence o se pierde una respuesta. El diagrama de estados muestra
los plazos de 30 segundos, 2 minutos y 5 minutos. La reconexión de los
medios se muestra en el [transporte de video](transporte-de-video.md).

## Admisión y confirmación

```mermaid
%% salida: secuencia-admision-consulta.png
sequenceDiagram
    participant Med as Médico
    participant API as api-clinica
    participant DB as PostgreSQL/Patroni
    participant Sen as Señalización
    participant Orq as Orquestador de salas
    participant JS as NATS/JetStream
    participant Pac as Cliente del paciente

    Med->>API: Toma el primer pedido elegible
    API->>DB: SELECT FOR UPDATE SKIP LOCKED por antigüedad
    alt El médico ya tiene una reserva activa
        DB-->>API: Índice único parcial: devuelve la reserva existente
    else Hay un pedido en espera
        DB-->>API: Reservada, intento nuevo, vence_en = ahora + 30 s
    end
    Note over DB: La reserva y su auditoría quedan en la misma transacción
    API-->>Med: Consulta e intento
    Med->>Sen: Admite al paciente con consulta e intento
    Sen->>Orq: orq.asignar (consulta, intento, sala)
    alt Hay autoridad de medios y margen
        Orq-->>Sen: Destino, reserva y generación
        Note over Sen,Pac: Establecimiento de medios cifrados (figura del transporte de video)
        Sen->>JS: Publica «establecida» con su hora
        JS->>API: Consumidor durable entrega el evento
        API->>DB: UPDATE condicional: reserva vigente y mismo intento
        alt La reserva sigue vigente
            DB-->>API: Confirmada
            API-->>Med: Aviso SSE: consulta confirmada y acceso a la historia clínica
            API-->>Pac: Aviso SSE: consulta en curso
        else La reserva venció o pertenece a otro intento
            DB-->>API: 0 filas: el evento tardío no confirma nada
        end
    else Sin autoridad de medios o sin margen
        Orq-->>Sen: Rechaza la asignación
        Sen-->>Med: Admisiones suspendidas momentáneamente
        Med->>API: Informa el rechazo del intento
        API->>DB: Libera la reserva y conserva la antigüedad
    end
    opt Vence la reserva sin confirmar
        Note over DB: El barrido toma lo vencido con SKIP LOCKED
        DB->>DB: El pedido vuelve a En espera con su marca de llegada
        API->>Orq: Libera la sala y la capacidad (outbox)
    end
```

Una respuesta perdida entre la señalización y el orquestador se resuelve
consultando el estado del intento antes de reintentar. Un evento tardío
queda asociado al intento vencido y no confirma la consulta.

## Estados del pedido y de la consulta

```mermaid
%% salida: estados-consulta.png
%%{init: {"layout": "elk"}}%%
stateDiagram-v2
    direction TB
    state "En espera" as Espera
    state "Desconectado" as Desconectado
    state "Reservada" as Reservada
    state "Confirmada" as Confirmada
    state "En pausa" as Pausa
    state "Cerrada" as Cerrada
    state "Cerrada por falta de conexión" as CerradaFalta

    [*] --> Espera: El paciente pide atención
    Espera --> Desconectado: Sin latido del paciente
    Desconectado --> Espera: Vuelve dentro de 2 min, con su antigüedad
    Desconectado --> Cerrada: Pasan 2 min sin latido
    Espera --> Reservada: Lo toma<br/>un médico
    Reservada --> Espera: Vence a 30 s<br/>o falla
    Reservada --> Confirmada: Medios cifrados en ambos sentidos
    Confirmada --> Pausa: 30 s<br/>sin medios
    Pausa --> Confirmada: Reconecta dentro de<br/>5 min desde el corte
    Pausa --> CerradaFalta: Pasan 5 min desde el corte
    Confirmada --> Cerrada: El médico cierra la consulta
    Espera --> Cerrada: El paciente abandona<br/>o 15 min sin capacidad de medios
    Cerrada --> [*]
    CerradaFalta --> [*]
```

## Reconexión de una consulta en pausa

```mermaid
%% salida: secuencia-reconexion-consulta.png
sequenceDiagram
    participant Pac as Cliente del paciente
    participant Sen as Señalización
    participant Reg as etcd de medios
    participant SFU as SFU mediasoup
    participant JS as NATS/JetStream
    participant API as api-clinica
    participant DB as PostgreSQL/Patroni

    Note over Pac,DB: La consulta está En pausa, con vence_en a 5 min desde el corte
    Pac->>Sen: Reabre el WSS con el mismo token y una prueba DPoP nueva
    Note over Sen: El token es de esa consulta y ese rol: el participante es el asignado
    Sen->>Reg: Lee destino y generación vigentes
    Reg-->>Sen: SFU vigente (el de reserva si hubo conmutación)
    Sen-->>Pac: Parámetros ICE y DTLS del destino vigente
    Pac->>SFU: ICE restart y medios cifrados
    Sen->>JS: Publica «reconectada» con su hora
    JS->>API: Consumidor durable entrega el evento
    API->>DB: UPDATE condicional: sigue En pausa y vence_en no pasó
    alt La consulta seguía en pausa
        DB-->>API: Confirmada, vence_en anulado
        API-->>Pac: Aviso SSE: consulta retomada
    else Ya se cerró por falta de conexión
        DB-->>API: 0 filas
        API->>JS: Pide liberar la sala (outbox)
        API-->>Pac: Aviso SSE: la consulta se cerró
    end
```

Todos los plazos se guardan en `vence_en` y se miden con el reloj del
primario de la base. Sin quórum de la base los plazos no corren y al
recuperarlo se corren por la duración del corte.
