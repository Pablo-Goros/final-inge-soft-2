# Secuencia de validación de firma en farmacias

```mermaid
%% salida: validacion-farmacias-secuencia.png
%%{init: {"sequence": {"messageMargin": 22, "noteMargin": 6, "boxMargin": 6, "height": 54}}}%%
sequenceDiagram
    participant Farma as Farmacéutico
    participant Portal as Portal de<br/>farmacias
    participant Validacion as validacion
    participant Replica as Réplica
    participant Primario as Primario de recetas
    participant JetStream

    Farma->>Portal: WebAuthn y QR
    Portal->>Validacion: Envía CUIR y hash
    Validacion->>Replica: Busca PDF registrado
    opt La réplica no tiene el documento
        Validacion->>Primario: Busca el PDF
    end
    Note over Validacion,Replica: Si hay PDF, verifica firma y política.
    Validacion->>Primario: Comprueba estado, audita y avisa
    alt El primario confirma la transacción
        Primario-->>Validacion: Estado y auditoría confirmados
    else El primario no confirma
        Validacion->>JetStream: Registra resultado degradado y auditoría
        JetStream-->>Validacion: Resultado del acuse local
        Note over Validacion,JetStream: Con dos acuses informa vigencia sin confirmar.<br/>Si falta auditoría, rechaza.
    end
    Validacion-->>Portal: Resultado
    Portal-->>Farma: Muestra el resultado
```

La réplica puede suministrar el documento. Para afirmar su vigencia se
requiere el resultado del primario autorizado con la auditoría confirmada.
