# Apertura de un estudio durante la consulta

Diagrama del punto crítico «Estudios durante la consulta». Muestra cómo se
autoriza una serie, cómo la descarga respeta el presupuesto que fija la
señalización según el nivel del video y qué pasa al cerrar la consulta.
La subida del paciente se describe en la
[propuesta de estudios](../decisiones/propuesta/acceso-y-visualizacion-de-estudios.md).

```mermaid
%% salida: secuencia-apertura-estudio.png
%%{init: {"sequence": {"messageMargin": 22, "noteMargin": 6, "boxMargin": 6, "height": 54}}}%%
sequenceDiagram
    participant Vis as Visor OHIF del médico
    participant API as api-clinica
    participant Fre as Frente de estudios (nginx)
    participant RGW as Ceph RGW
    participant Sen as Señalización
    participant SFU as SFU mediasoup

    Note over Vis,RGW: Durante la reserva, el servidor prepara los derivados.<br/>El visor solo carga recursos estáticos.
    Vis->>API: Intenta abrir en reserva
    API-->>Vis: 403, sin datos ni URL
    Note over Vis,API: Consulta confirmada
    Vis->>API: Abre la serie (token y DPoP)
    Note over API,Fre: OPA valida el permiso.<br/>La API audita la apertura.
    API-->>Vis: URL (5 min) y manifiesto
    loop Cada 2 s
        SFU->>Sen: Estimación de enlace
        Sen-->>Vis: Presupuesto por nivel de video
    end
    Vis->>Fre: GET DICOMweb según presupuesto
    Note over Fre,RGW: Verifica HMAC, cierre y límite de tasa
    Fre->>RGW: Lee los objetos (mTLS)
    RGW-->>Fre: HTJ2K progresivo
    Fre-->>Vis: Primera imagen y detalle, con no-store
    Note over Vis,Fre: Nivel 2 limita la tasa, nivel 3 deja texto o un corte a pedido.<br/>En reconexión o pausa se suspenden las descargas.
    opt Consulta activa y URL próxima a vencer
        Vis->>API: Renueva la firma de la serie
        API-->>Vis: Nueva URL firmada
    end
    API->>Fre: Evento de cierre (NATS)
    Vis->>Fre: GET con la firma anterior
    Fre-->>Vis: 403 en 1 s o menos
    Note over Vis: Se borra la caché en memoria
```
