# Transporte de video y adaptación de la llamada

Diagramas del punto crítico de video: cómo se establece la llamada, cómo
se adapta cada sentido a la red y cómo se reconecta un paciente que
pierde la conexión. La caída de un SFU o de un núcleo se muestra en la
[recuperación de medios](recuperacion-de-medios.md).

## Establecimiento de la llamada

```mermaid
%% salida: secuencia-establecimiento-llamada.png
sequenceDiagram
    participant P as Cliente del paciente
    participant M as Cliente del médico
    participant Sen as Señalización
    participant Orq as Orquestador de salas
    participant Reg as etcd de medios
    participant SFU as SFU mediasoup

    Note over P,M: Prueba previa: cifrado por cuadro disponible y RTT por STUN contra coturn de AMBA y Córdoba
    P->>Sen: Abre el WSS con token y DPoP, y envía sus RTT
    Note over P,Sen: Espera sin recibir la IP de ningún SFU
    M->>Sen: Admite al paciente y envía sus RTT
    Sen->>Orq: Pide la asignación (NATS)
    Note over Orq: Filtra SFU con latido vigente y carga menor al 70 %, y elige por RTT
    Orq->>Reg: Crea principal, reserva y generación (CAS)
    Reg-->>Orq: Confirma con 2 de 3 votos
    Orq-->>Sen: Destino y generación
    Sen->>SFU: Crea los transportes de la sala
    SFU-->>Sen: Parámetros ICE y huella DTLS
    Sen-->>P: Parámetros del SFU y credencial TURN efímera (igual al médico)
    P->>SFU: ICE y DTLS-SRTP: UDP, después TCP, después TURN/TLS 443
    M->>SFU: ICE y DTLS-SRTP
    M->>Sen: Crea el grupo MLS y envía el Welcome
    Sen->>P: Entrega el Welcome en orden (JetStream)
    Note over P,M: Cada extremo verifica la credencial del otro contra la asignación del núcleo y deriva su clave SFrame
    P->>SFU: Audio y video cifrados con SFrame
    SFU->>M: Reenvía los cuadros sin descifrarlos (igual en el otro sentido)
    Note over P,SFU: api-clinica confirma la consulta al comprobar medios cifrados en ambos sentidos, dentro de los 30 s desde la reserva
```

## Escalera de adaptación de cada sentido

```mermaid
%% salida: estados-adaptacion-llamada.png
stateDiagram-v2
    direction TB
    state "Con medios" as ConMedios {
        state "Nivel 0 · 720p30 (1080p con margen)" as N0
        state "Nivel 1 · 360p" as N1
        state "Nivel 2 · 180p15 y RED de audio" as N2
        state "Nivel 3 · Solo audio" as N3
        [*] --> N0
        N0 --> N1: < 2,5 Mbps
        N1 --> N2: < 400 kbps o pérdida > 5 %
        N2 --> N3: < 150 kbps o<br/>pérdida > 10 % por 5 s
        N3 --> N2: 10 s estable
        N2 --> N1: 10 s estable
        N1 --> N0: 10 s estable
    }
    state "Sin medios" as SinMedios {
        direction LR
        state "Nivel 4 · ICE restart" as N4
        state "Nivel 5 · En pausa" as N5
        [*] --> N4
        N4 --> N5: 30 s sin medios
        N5 --> N4: Vuelve la red
    }
    state "Cerrada por falta de conexión" as Cerrada

    [*] --> ConMedios
    ConMedios --> SinMedios: > 2 s sin medios
    SinMedios --> ConMedios: Medios restablecidos
    SinMedios --> Cerrada: 5 min desde el corte
    Cerrada --> [*]
```

Cada emisor recorre su propia escalera: baja en cuanto se cumple la
condición y sube después de 10 s estables. Si se degrada la bajada del
receptor, la señalización le envía al emisor un tope de bitrate según la
estimación del SFU. Ninguna transición desactiva el cifrado por cuadro.

## Reconexión del paciente tras un corte de red

```mermaid
%% salida: secuencia-reconexion-paciente.png
sequenceDiagram
    participant P as Cliente del paciente
    participant Sen as Señalización
    participant Reg as etcd de medios
    participant SFU as SFU asignado
    participant M as Cliente del médico

    Note over P,M: Llamada en curso con SFrame sobre DTLS-SRTP
    P--xSFU: Se corta la red del paciente
    Note over M: Ve que el paciente se está reconectando. Su transporte sigue activo
    Note over P: Más de 2 s sin medios: nivel 4
    loop Hasta recuperar la red o vencer los 5 min
        P->>Sen: Reabre el WSS con el mismo token y una prueba DPoP nueva
    end
    Note over P,M: Con 30 s sin medios la consulta queda en pausa y conserva su asignación
    Sen->>Reg: Lee el destino vigente de la sala
    Reg-->>Sen: El mismo SFU, que sigue enviando su latido
    Sen-->>P: Parámetros para el ICE restart
    P->>SFU: ICE restart: UDP, después TCP, después TURN/TLS 443
    alt Conserva el estado de cifrado
        Note over P,SFU: Mantiene las claves SFrame
    else Reinició la aplicación o cambió de dispositivo
        P->>Sen: Vuelve a validarse y acuerda claves nuevas por MLS
    end
    SFU->>M: Pide un cuadro clave para el paciente (PLI)
    SFU->>P: Pide un cuadro clave para el médico (PLI)
    Note over P,M: Medios restablecidos. Si vencen los 5 min, el núcleo registra el cierre por falta de conexión
```

La sala solo cambia de SFU si el SFU deja de enviar su latido o si la
pérdida se corrobora con los dos clientes o con las estadísticas del SFU.
Así, la mala red de un participante no mueve al otro.
