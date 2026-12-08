# Recuperación de medios ante la caída de un SFU o de un núcleo

```mermaid
sequenceDiagram
    actor Paciente
    actor Medico as Médico
    participant SFUA as SFU AMBA (principal)
    participant Sen as Señalización disponible
    participant Orq as Orquestador de salas
    participant Reg as etcd de medios (AMBA, Córdoba y Cuyo)
    participant SFUB as SFU Córdoba (reserva)

    Note over Paciente,SFUB: Al admitir, el orquestador registró principal, reserva y generación de la sala
    Paciente->>SFUA: Medios con SFrame sobre DTLS-SRTP
    Medico->>SFUA: Medios con SFrame sobre DTLS-SRTP
    Note over SFUA: Cae el SFU o todo el núcleo AMBA
    Paciente->>Paciente: Detecta 1 s sin RTP
    Medico->>Medico: Detecta 1 s sin RTP
    alt Cae solo el SFU
        Paciente->>Sen: Informa la pérdida por su WSS a la señalización de AMBA
        Medico->>Sen: Informa la pérdida por su WSS a la señalización de AMBA
    else Cae todo el núcleo AMBA
        Paciente->>Sen: Reconecta el WSS a Córdoba con la lista autenticada y prueba DPoP
        Medico->>Sen: Reconecta el WSS a Córdoba con la lista autenticada y prueba DPoP
    end
    Sen->>Orq: Pide la recuperación de la sala
    Orq->>SFUB: Comprueba que la reserva sigue disponible
    Orq->>Reg: Cambia el destino a la reserva con generación + 1
    alt Hay quórum (2 de 3 votos)
        Reg-->>Orq: Confirma la nueva generación
        Orq-->>Sen: Destino vigente y generación
        Sen-->>Paciente: Parámetros ICE y DTLS del SFU de reserva
        Sen-->>Medico: Parámetros ICE y DTLS del SFU de reserva
        Paciente->>SFUB: ICE y DTLS nuevos, UDP → TCP → TURN/TLS 443
        Medico->>SFUB: ICE y DTLS nuevos, UDP → TCP → TURN/TLS 443
        Note over Paciente,Medico: Las claves SFrame siguen en los clientes, así que no se renegocia el cifrado
        SFUB->>Paciente: Pide un cuadro clave (PLI)
        SFUB->>Medico: Pide un cuadro clave (PLI)
        Note over Paciente,SFUB: Video restablecido en p95 ≤ 10 s, con un máximo de 30 s
    else Falta quórum
        Reg-->>Orq: Rechaza el cambio
        Note over Paciente,Medico: Se conservan los medios sanos y se suspenden las admisiones
    end
    opt Sin medios durante 30 s
        Paciente->>Paciente: La consulta pasa a pausa
        Note over Paciente,Medico: Se retoma con la misma identidad dentro del plazo de 5 min (hipótesis)
    end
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
