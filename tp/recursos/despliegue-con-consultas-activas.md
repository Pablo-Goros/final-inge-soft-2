# Despliegue con consultas activas

```mermaid
%% salida: despliegue-con-consultas-activas.png
%%{init: {"sequence": {"messageMargin": 16}}}%%
sequenceDiagram
    participant Ops as Equipo de operación
    participant Orq as Orquestador de salas
    participant Medios as SFU y TURN
    participant Ingreso as HAProxy
    participant API as api-clinica

    Ops->>Orq: Comprueba la reserva al retirar el lote
    alt Algún núcleo queda por debajo de 200 consultas
        Orq-->>Ops: Aplazar el lote
    else Ambos núcleos conservan el pico
        Ops->>Orq: Pone el canario en drenaje
        Note over Orq,Medios: Las llamadas y relays activos<br/>siguen hasta su cierre
        Medios-->>Ops: Drenaje completo
        Ops->>Orq: Revalida la reserva
        alt Se conserva la reserva
            Ops->>Medios: Instala la versión y prueba una llamada
            alt Canario sano
                Ops->>Orq: Habilita el nodo y evalúa el siguiente lote
            else Regresión en la prueba
                Ops->>Medios: Repone y verifica la versión anterior
                Ops->>Orq: Detiene el avance
            end
        else Se pierde la reserva
            Ops->>Orq: Suspende el retiro y habilita el nodo si está sano
        end
    end

    Note over Ops,API: La API se actualiza por separado
    Ops->>API: Prepara la nueva versión con esquema compatible
    Ops->>Ingreso: Desvía una fracción hacia la nueva versión
    alt Pruebas y métricas dentro de los objetivos
        Ops->>Ingreso: Aumenta el tráfico gradualmente
    else Regresión
        Ops->>Ingreso: Devuelve el tráfico a la versión anterior
        Note over Ingreso,API: Los reintentos conservan<br/>el ID de operación
    end
```

Si se pierde la reserva durante el drenaje, se detiene el retiro y se
rehabilita el nodo si está sano. Con salas o relays todavía activos,
se avisa a operaciones a los 30 minutos y se suspende el lote
planificado a los 60 minutos. Los
[plazos acordados](../decisiones/aceptado/plazos-de-drenaje-de-medios.md)
se cuentan desde que el nodo entra en drenaje. Un parche urgente puede requerir
migrar salas a su reserva mediante el
[flujo de recuperación de medios](recuperacion-de-medios.md).
