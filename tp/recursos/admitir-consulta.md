# Admisión y expiración de una reserva de consulta

```mermaid
sequenceDiagram
    actor Medico as Médico
    participant API as Núcleo clínico
    participant Datos as PostgreSQL
    participant Control as Orquestador de salas
    participant Estado as Registro de medios
    participant Clientes as Clientes WebRTC

    Medico->>API: Toma el primer pedido elegible
    API->>Datos: Reserva atómica del pedido
    alt La reserva ya pertenece a otro médico
        Datos-->>API: Rechaza la toma
        API-->>Medico: Ofrece volver a la cola
    else Reserva vigente
        Datos-->>API: Identificador del intento
        API->>Control: Prepara medios para el intento
        Control->>Estado: Confirma principal y reserva
        Control-->>Clientes: Habilita transportes del intento
        alt Ambos clientes intercambian medios cifrados dentro de 30 s
            Clientes->>API: Reportan disponibilidad de medios
            API->>Datos: Confirma si sigue vigente la reserva
            API-->>Medico: Consulta confirmada
        else Falla la preparación o vence la reserva
            API->>Datos: Libera el intento y conserva la antigüedad
            API->>Control: Libera capacidad temporal
            API-->>Medico: Informa el resultado del intento
        end
    end
```

La ventana empieza con la reserva para el médico. El identificador
de intento se usa en las operaciones de preparación, confirmación
y liberación. Una respuesta perdida se resuelve consultando el
estado del intento. La transición tardía de un intento vencido
se rechaza aunque llegue después de una nueva reserva.
