# Sitios y reserva de medios

```mermaid
flowchart LR
    clientes["Pacientes y médicos"]
    subgraph amba["AMBA · Colocation · Operador 1"]
        a["Medios · Hasta 200 consultas activas"]
        ca["Procesamiento y copia de datos clínicos"]
    end
    subgraph cordoba["Córdoba · Colocation · Operador 2"]
        b["Medios · Hasta 200 consultas activas"]
        cb["Procesamiento y copia de datos clínicos"]
    end
    bordes["Bordes nacionales · Según rutas y demanda"]
    iaas["Desborde nacional opcional · IaaS por verificar"]
    clientes -->|"Señalización y medios"| a
    clientes -->|"Señalización y medios"| b
    clientes -.->|"Medios cuando se asigna un borde"| bordes
    clientes -.->|"Medios si hay desborde habilitado"| iaas
    ca <-->|"Persistencia intersitio antes de confirmar"| cb
```

Con ambos núcleos disponibles, AMBA y Córdoba cursan video. Al perder
cualquiera de ellos, el sobreviviente debe sostener hasta 200 consultas
activas a 720p30 en total. Los bordes y el desborde opcional quedan fuera
del cálculo de reserva. La figura muestra dominios de falla.
El mapeo a servidores, protocolos específicos y el testigo de quórum
se incorporan cuando se elijan sus mecanismos.
