# Secuencia de validación de firma en farmacias

```mermaid
sequenceDiagram
    participant Farma as Farmacéutico
    participant Portal as Portal de<br/>farmacias
    participant Validacion as validacion
    participant Registro as Registro<br/>de recetas
    participant JetStream

    Farma->>Portal: Ingresa con WebAuthn
    Farma->>Portal: Escanea el QR
    Portal->>Validacion: Envía CUIR y hash
    Validacion->>Registro: Busca el PDF y su estado
    Registro-->>Validacion: PDF y estado disponible
    Note over Validacion,Registro: validacion verifica el PDF con EU DSS<br/>y aplica la política
    alt Registro con escritura
        Validacion->>Registro: Guarda auditoría y aviso
        Registro-->>Validacion: Confirma el registro
    else Registro en solo lectura
        Validacion->>JetStream: Guarda la auditoría
        JetStream-->>Validacion: Acuse de dos réplicas locales
    end
    Validacion-->>Portal: Resultado y estado disponibles
    Portal-->>Farma: Muestra firma y vigencia
```

La secuencia muestra el caso en que se encuentra el PDF en el registro.
El resultado solo se muestra una vez confirmada la auditoría.
