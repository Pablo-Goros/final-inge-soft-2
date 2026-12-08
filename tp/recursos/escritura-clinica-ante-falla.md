# Confirmación de una escritura clínica ante falla de sitio

```mermaid
sequenceDiagram
    actor Medico as Médico
    participant Cliente as Cliente clínico
    participant API as API clínica
    participant DB as PostgreSQL primario
    participant Remota as Réplica del otro sitio
    participant Medios as Plano de medios

    Cliente->>Medios: Mantiene la llamada cifrada
    Medico->>Cliente: Guarda una observación
    Cliente->>API: Envía observación con identificador de operación
    API->>DB: Persiste observación, auditoría e identificador
    DB->>Remota: Replica la escritura
    alt Hay acuse remoto durable
        Remota-->>DB: Confirma persistencia
        DB-->>API: Confirma la operación
        API-->>Cliente: Devuelve resultado confirmado
    else Falta acuse o se pierde la respuesta
        Cliente->>Cliente: Conserva pendiente y el mismo identificador
        Note over Cliente,Medios: La llamada sigue por su propio canal si los medios están disponibles
        Cliente->>API: Reintenta cuando vuelve la disponibilidad
        API->>DB: Recupera el resultado o procesa una sola vez
        DB->>Remota: Espera copia remota si la operación sigue pendiente
        Remota-->>DB: Confirma persistencia
        DB-->>API: Confirma el resultado
        API-->>Cliente: Devuelve el resultado del mismo identificador
    end
```

El cliente puede observar un tiempo de espera aunque la escritura ya esté
durable. El reintento recupera el resultado por el identificador de la
operación. La promoción cambia el primario y conserva el requisito de
copia remota para nuevas confirmaciones.
