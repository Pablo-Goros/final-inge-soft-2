# Recuperación de medios ante la caída de un SFU o de un núcleo

```mermaid
%% salida: recuperacion-de-medios.png
sequenceDiagram
    participant C as Clientes del paciente y del médico
    participant SFUA as SFU AMBA (principal)
    participant Sen as Señalización disponible
    participant Orq as Orquestador de salas
    participant Reg as etcd de medios
    participant SFUB as SFU Córdoba (reserva)

    Note over C,SFUB: Al admitir, el orquestador registró principal, reserva y generación de la sala
    C->>SFUA: Medios con SFrame sobre DTLS-SRTP
    Note over C,SFUA: Cae el SFU o el núcleo AMBA y cada cliente detecta 1 s sin RTP
    C->>Sen: Avisa por su WSS. Si cayó el núcleo, reconecta a Córdoba con la lista autenticada y DPoP
    Sen->>Orq: Pide la recuperación de la sala
    Note over Orq: Verifica que la reserva siga enviando su latido
    Orq->>Reg: Pasa el destino a la reserva con generación + 1 (CAS)
    alt Hay quórum: 2 de 3 votos (AMBA, Córdoba y Gran Mendoza)
        Reg-->>Orq: Confirma la nueva generación
        Orq-->>Sen: Destino vigente y generación
        Sen-->>C: Parámetros ICE y DTLS del SFU de reserva
        C->>SFUB: ICE y DTLS nuevos: UDP, después TCP, después TURN/TLS 443
        SFUB->>C: Pide un cuadro clave a cada emisor (PLI)
        Note over C,SFUB: Las claves SFrame no cambian. Video restablecido en p95 ≤ 10 s, con un máximo de 30 s
    else Falta quórum
        Reg-->>Orq: Rechaza el cambio
        Note over C,Orq: Se conservan los medios sanos y se suspenden las admisiones
    end
    Note over C,SFUB: Con 30 s sin medios la consulta pasa a pausa y se retoma con la misma identidad dentro de los 5 min
```

La reserva se elige al admitir, en el otro núcleo, y no tiene transportes
abiertos hasta que se usa. Así nadie decide el destino en plena ráfaga de
reconexiones, y el orquestador, como único escritor, cambia la generación
con 2 de los 3 votos. La señalización solo publica un destino confirmado,
por lo que el médico y el paciente nunca terminan en SFU distintos.

Las claves de cuadro viven en los dispositivos. Cambiar de SFU solo
renegocia ICE y DTLS, y el primer cuadro clave del emisor restablece la
imagen. Si se pierde el estado de cifrado o cambia un dispositivo, se
acuerdan claves nuevas antes de reanudar.

Tiempos objetivo:

| Caso | Objetivo | Origen |
|---|---|---|
| Cae un *worker* de mediasoup | < 2 s, en el mismo host | supuesto ([topología](../decisiones/propuesta/topologia-de-transmision-de-video.md)) |
| Cae un host SFU | p95 < 3 s, hacia la reserva | supuesto ([asignación](../decisiones/propuesta/asignacion-de-servidores-de-medios.md)) |
| Cae un núcleo completo | p95 ≤ 10 s y máximo de 30 s sin medios | [requisitos de producto](../requisitos-de-producto.md#carga-de-referencia-y-recuperación) |
| Sin medios durante 30 s | Pausa; se retoma dentro de 5 min | requisitos de producto (hipótesis) |

Tras la caída de un núcleo, el otro sostiene las 200 consultas activas.
Las salas recuperadas quedan sin reserva hasta que vuelva el núcleo caído.
