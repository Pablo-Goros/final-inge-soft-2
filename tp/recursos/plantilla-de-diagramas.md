# Plantilla común de diagramas

Todas las figuras del informe usan la misma herramienta, el mismo tema y
los nombres de componentes y estados definidos en las propuestas. Así el
texto, las tablas y los diagramas C4 y 4+1 dicen lo mismo.

## Herramienta y exportación

- **Mermaid.** Cada figura vive en un archivo Markdown de `tp/recursos/`,
  dentro de un bloque `mermaid`. El nombre del archivo va en minúsculas
  y con guiones.
- **Salida.** La primera línea del bloque declara el PNG que genera:

  ```text
  %% salida: c4-contexto.png
  ```

- **Exportación.** Desde la raíz del repositorio:

  ```sh
  python3 herramientas/renderizar_diagramas.py tp/recursos/archivo.md
  ```

  El script aplica [tema-mermaid.json](tema-mermaid.json) con escala 2 y
  fondo blanco. Usa `mmdc` si está instalado o, si no,
  `npx -y @mermaid-js/mermaid-cli`. Sin argumentos exporta todos los
  bloques marcados de `tp/recursos/`. Los bloques sin la línea `salida`
  se omiten, así que las figuras anteriores no se regeneran solas.
- **LaTeX.** El PNG se incluye por su nombre, porque `informe.tex` busca
  en `tp/recursos/`:

  ```latex
  \begin{figure}[H]
    \centering
    \includegraphics[width=\textwidth,height=0.60\textheight,keepaspectratio]{c4-contexto.png}
    \caption{Qué muestra la figura, en una oración.}
    \label{fig:c4-contexto}
  \end{figure}
  ```

  El párrafo que precede o sigue a la figura explica qué decisión refleja.

## Estilo

El tema parte de la paleta de las vistas 4+1: letra sin serifa, bordes
azul pizarra y rellenos claros. Los colores indican la zona o el plano,
nunca el estado.

| Clase | Uso | Definición |
|---|---|---|
| `persona` | Personas que usan el sistema | `fill:#fbf4e8,stroke:#8a6d3b` |
| `sistema` | La plataforma en el diagrama de contexto | `fill:#ebf2f8,stroke:#38556f,stroke-width:2px` |
| `externo` | Sistemas de terceros | `fill:#f2f2f2,stroke:#7a7a7a,stroke-dasharray:4 3` |
| `clinico` | Núcleo clínico y sus datos | `fill:#ebf2f8,stroke:#38556f` |
| `medios` | Plano de medios | `fill:#edf6f3,stroke:#49756d` |
| `restringida` | DMZ de farmacias, zona de firma y HSM | `fill:#f5eef8,stroke:#715881` |

Bloque para copiar al final de cada diagrama de flujo:

```text
classDef persona fill:#fbf4e8,stroke:#8a6d3b
classDef sistema fill:#ebf2f8,stroke:#38556f,stroke-width:2px
classDef externo fill:#f2f2f2,stroke:#7a7a7a,stroke-dasharray:4 3
classDef clinico fill:#ebf2f8,stroke:#38556f
classDef medios fill:#edf6f3,stroke:#49756d
classDef restringida fill:#f5eef8,stroke:#715881
```

- **Formas.** Persona: `("Nombre")`, rectángulo redondeado. Aplicación, proceso o servicio:
  `[Nombre]`. Base de datos o almacén: `[(Nombre)]`. Límite del sistema,
  sitio o zona: `subgraph` con `fill:#f7f9fc,stroke:#8297a9`.
- **Etiquetas C4.** Nombre, tecnología entre corchetes y responsabilidad
  breve: `Señalización<br/>[Node.js/TypeScript]<br/>Ingreso y mensajes de sala`.
- **Flechas.** Verbo en presente y protocolo:
  `-->|"Pide la asignación · NATS"|`. La línea punteada (`-.->`) indica un
  camino condicional o asíncrono, por ejemplo el relay TURN.
- **Secuencias.** `participant` para todos, también para las personas. `->>`
  es un pedido, `-->>` una respuesta y `--x` una respuesta perdida. Las
  condiciones de `alt`, `opt` y `loop` se escriben en español. Las notas
  muestran estados o garantías, no código.
- **Estados.** `stateDiagram-v2` con `state "Nombre visible" as Id`. Cada
  transición lleva su condición.
- **Idioma.** Español. Los nombres de productos y los términos técnicos
  (SFU, ICE, DTLS-SRTP, SFrame, MLS) se mantienen.

## Nombres de componentes

| Nombre en diagramas | Qué es | Propuesta |
|---|---|---|
| Paciente, Médico | Personas que participan en la consulta | [Requisitos de producto](../requisitos-de-producto.md) |
| Farmacéutico | Personal autorizado de una farmacia adherida | [Recetas](../decisiones/propuesta/registro-y-validacion-de-recetas.md) |
| Equipo de operación | Opera y despliega la plataforma | [Despliegue](../decisiones/propuesta/orquestacion-y-despliegue.md) |
| Cliente de consulta | Aplicación web o nativa del paciente y del médico | [Topología](../decisiones/propuesta/topologia-de-transmision-de-video.md) |
| Portal de farmacias | Aplicación web de validación | [Recetas](../decisiones/propuesta/registro-y-validacion-de-recetas.md) |
| `api-clinica` | Rol del núcleo: atención, historia clínica, recetas, metadatos de estudios, autorización y auditoría | [Descomposición](../decisiones/propuesta/descomposicion-del-sistema.md) |
| `relay-outbox` | Rol que publica en JetStream los eventos del *outbox* | Descomposición |
| `validacion` | Rol de la DMZ que verifica firma y vigencia | Recetas |
| `firma` | Rol de la zona de firma que integra al certificador | [Custodia y firma](../decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md) |
| Conector FHIR | Integración con el Bus de Interoperabilidad | [Historia clínica](../decisiones/propuesta/historia-clinica-alcance-y-persistencia.md) |
| Keycloak | Proveedor de identidad autooperado | [Identidad](../decisiones/propuesta/identidad-y-control-de-acceso.md) |
| OpenBao, HSM | Secretos, PKI interna y claves de la plataforma | Custodia y firma |
| PostgreSQL/Patroni | Base clínica, registro de recetas y *outbox* | Descomposición |
| Ingesta de estudios, Frente de estudios | Subida por tus y entrega DICOMweb con nginx | [Estudios](../decisiones/propuesta/acceso-y-visualizacion-de-estudios.md) |
| Orthanc, Ceph RGW | Ingesta DICOM y almacenamiento de objetos | Estudios |
| HAProxy, PowerDNS | Ingreso HTTPS y WSS, y DNS autoritativo propio | [Balanceo](../decisiones/propuesta/balanceo-de-senalizacion.md) |
| Señalización | Nodos WSS intercambiables: ingreso, sala y mensajes MLS | Balanceo |
| Orquestador de salas | Único escritor de la asignación de cada sala | [Asignación](../decisiones/propuesta/asignacion-de-servidores-de-medios.md) |
| SFU mediasoup | Reenvía los medios cifrados de la sala | Topología |
| Agente del SFU | Publica la salud del host y ejecuta las órdenes de la sala | Asignación |
| coturn | Relay TURN para redes que bloquean la ruta directa | Topología |
| etcd de medios | Registro con quórum de principal, reserva y generación | Asignación |
| NATS/JetStream | Mensajería efímera y durable | Descomposición |
| Red Nacional de Salud Digital | Bus de Interoperabilidad FHIR | Historia clínica |
| Certificador principal, Certificador de respaldo | Firma digital remota | Custodia y firma |
| RENAPER, Mi Argentina, REFEPS, REFES | Identidad de personas, matrícula y establecimientos | Identidad |
| AMBA, Córdoba, Gran Mendoza | Núcleos nacionales y zona del testigo de quórum | [Ubicación del testigo](../decisiones/aceptado/ubicacion-del-testigo-de-quorum.md) |

## Nombres de estados

| Elemento | Estados | Propuesta |
|---|---|---|
| Pedido y consulta | En espera, Desconectado, Reservada, Confirmada, En pausa, Cerrada, Cerrada por falta de conexión | [Admisión](../decisiones/propuesta/admision-y-recuperacion-de-consultas.md) |
| Receta | Redactada, Pendiente de firma, Firma en verificación, Vencida sin emitir, Emitida | Custodia y firma |
| Receta en el registro | Emitida, Anulada, Vencida, Suspendida | Recetas |
| Nivel de la llamada | Nivel 0 (video nominal) a Nivel 5 (pausa) | [Adaptación](../decisiones/propuesta/adaptacion-a-conectividad-limitada.md) |
| Asignación de sala | Principal, Reserva, Generación | Asignación |
| Autoridad de asignación de medios | Con autoridad, Sin autoridad, Recuperando | Asignación |
