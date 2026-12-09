# Contingencia de firma digital de recetas

## Secuencia ante una respuesta perdida

```mermaid
sequenceDiagram
    participant Medico as Médico
    participant API as api-clinica
    participant Firma as firma
    participant Principal as Certificador<br/>principal
    participant Respaldo as Certificador<br/>de respaldo

    Medico->>API: Confirma el PDF
    Note over API,Firma: Pedido y auditoría guardados en ambos sitios
    API->>Firma: Solicita la firma
    Firma->>Principal: Envía la huella
    Principal--xFirma: Respuesta perdida
    Firma->>Principal: Consulta el pedido
    alt Firma confirmada
        Principal-->>Firma: Firma existente
    else Sin firma y con respaldo habilitado en plazo
        Principal-->>Firma: Confirma que no firmó
        Firma->>Respaldo: Envía la misma huella
        Medico->>Respaldo: Autoriza la firma
        Respaldo-->>Firma: Devuelve la firma
    else Resultado incierto o respaldo indisponible
        Firma-->>API: Receta pendiente
        API-->>Medico: Informa el estado
    end
    opt Firma válida
        Firma-->>API: PDF firmado
        Note over API,Firma: Guarda la emisión en ambos sitios<br/>y entrega la receta
    end
```

## Estados de la receta durante la contingencia

```mermaid
stateDiagram-v2
    state "Redactada" as Redactada
    state "Pendiente de firma" as Pendiente
    state "Firma en verificación" as Verificacion
    state "Vencida sin emitir" as Vencida
    state "Emitida" as Emitida
    Emitida: Firma válida guardada en ambos sitios

    [*] --> Redactada
    Redactada --> Pendiente: Pedido guardado en ambos sitios
    Pendiente --> Verificacion: Vence el plazo con resultado o copia sin confirmar
    Pendiente --> Vencida: Vence el plazo y consta que no hubo firma
    Pendiente --> Emitida
    Verificacion --> Vencida: Se confirma que terminó sin firma
    Verificacion --> Emitida
```

El plazo vence a las 24 horas del cierre. La emisión se confirma cuando
la firma es válida y queda guardada en ambos sitios.
