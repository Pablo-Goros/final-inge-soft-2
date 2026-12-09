# Apertura de un estudio durante la consulta

Diagrama del punto crítico «Estudios durante la consulta». Muestra cómo se
autoriza una serie, cómo la descarga respeta el presupuesto que fija la
señalización según el nivel del video y qué pasa al cerrar la consulta.
La subida del paciente se describe en la
[propuesta de estudios](../decisiones/propuesta/acceso-y-visualizacion-de-estudios.md).

```mermaid
%% salida: secuencia-apertura-estudio.png
sequenceDiagram
    participant Vis as Visor OHIF del médico
    participant API as api-clinica
    participant Fre as Frente de estudios (nginx)
    participant RGW as Ceph RGW
    participant Sen as Señalización
    participant SFU as SFU mediasoup

    Note over Vis,API: Desde la reserva, el visor ya precargó informe, vistas previas y serie principal
    Vis->>API: Abre una serie de la consulta (token y DPoP)
    Note over API: OPA comprueba que el estudio es del paciente de la consulta y se registra la auditoría
    API-->>Vis: URL firmada con HMAC (consulta y serie, 5 min) y manifiesto con SHA-256
    loop Cada 2 s
        SFU->>Sen: Ancho de banda estimado hacia el médico
        Sen-->>Vis: Presupuesto de descarga según el nivel del video
    end
    Vis->>Fre: GET DICOMweb, con token bucket según el presupuesto
    Note over Fre: Verifica la firma y la lista de consultas cerradas, y limita la tasa
    Fre->>RGW: Lee los objetos (mTLS)
    RGW-->>Fre: HTJ2K progresivo
    Fre-->>Vis: Cortes con no-store
    Note over Vis: Primera imagen útil en baja resolución, luego el detalle
    alt El video baja al nivel 2
        Sen-->>Vis: Presupuesto de 15 % del ancho de banda estimado
        Note over Vis: Deja de leer el stream y TCP frena al frente. El video conserva su nivel
    else Nivel 3 (solo audio) o reconexión
        Sen-->>Vis: Presupuesto 0
        Note over Vis: Solo el informe en texto. Un corte a pedido del médico, con aviso
    end
    opt La firma está por vencer y la consulta sigue activa
        Vis->>API: Renueva la firma de la serie
        API-->>Vis: Nueva URL firmada
    end
    API->>Fre: Evento de cierre de la consulta (NATS)
    Vis->>Fre: GET con la firma anterior
    Fre-->>Vis: 403 en 1 s o menos
    Note over Vis: Se borra la caché en memoria
```
