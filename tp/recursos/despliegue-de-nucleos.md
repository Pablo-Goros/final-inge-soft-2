# Despliegue de los núcleos y camino de medios

## Servidores, ingreso y transportes de un núcleo

El mismo esquema se aplica a AMBA y Córdoba. Los hosts y VMs de la
figura representan grupos que se dimensionan para el pico completo.

```mermaid
flowchart LR
    usuarios["Pacientes y médicos"]
    farmacia["Personal autorizado de farmacia"]
    sondas["Sondas externas"]
    subgraph nucleo["Núcleo · Colocation"]
        ingreso["HAProxy clínico<br/>VMs de ingreso"]
        dmz["HAProxy y portal de farmacia<br/>VMs en zona de ingreso"]
        app["API clínica y control de salas<br/>VMs KVM · OCI sobre Podman/systemd"]
        sfus["mediasoup<br/>Hosts dedicados"]
        turn["coturn<br/>Hosts de medios"]
        datos[("PostgreSQL y Patroni<br/>Zona de datos")]
        ingreso -->|"HTTPS / WSS"| app
        app -->|"Control de sala"| sfus
        turn -->|"Relay UDP"| sfus
        app -->|"SQL/TLS"| datos
        dmz -->|"SQL/TLS limitado a recetas"| datos
    end
    usuarios -->|"HTTPS / WSS"| ingreso
    usuarios -.->|"WebRTC directo al SFU asignado"| sfus
    usuarios -.->|"TURN si ICE necesita relay"| turn
    farmacia -->|"HTTPS"| dmz
    sondas -.-> ingreso
```

Los clientes conocen el ingreso de los dos núcleos. Para cada
consulta se elige un SFU principal y uno de reserva. La señalización
revela solo los parámetros de conexión autorizados. Si cae el
principal, la aplicación usa el sitio alternativo y los clientes
negocian transportes al SFU de reserva. El navegador de farmacia usa
su propio ingreso HTTPS. Las operaciones que necesitan el primario
clínico se enrutan al sitio que lo tiene.

## Persistencia y votos entre sitios

```mermaid
flowchart LR
    subgraph amba["AMBA · Operador 1"]
        da[("PostgreSQL + Patroni")]
        qa["Votantes etcd<br/>Clínico y medios"]
    end
    subgraph cordoba["Córdoba · Operador 2"]
        db[("PostgreSQL + Patroni")]
        qb["Votantes etcd<br/>Clínico y medios"]
    end
    subgraph cuyo["Cuyo · Sitio candidato"]
        qc["VMs · Votantes de los dos clústeres<br/>Estado de coordinación"]
    end
    da <-->|"WAL sobre TLS · acuse remoto"| db
    qa <-->|"mTLS"| qb
    qa <-->|"mTLS"| qc
    qb <-->|"mTLS"| qc
```

El enlace de datos se usa desde el primario hacia la réplica. La
dirección se invierte si se promueve al otro núcleo. Cada clúster tiene un voto por sitio, con instancias y credenciales
separadas. Su quórum requiere dos de los tres votos. Los votantes de
Cuyo dependen de probar la independencia del sitio. El votante mantiene estado de
coordinación. Los datos clínicos residen en AMBA y Córdoba.
Los medios fuera de los núcleos se muestran en
[Sitios y reserva](sitios-y-reserva.md).
