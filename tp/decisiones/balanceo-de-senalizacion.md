# Balanceo de la señalización

**Estado:** propuesta

## Contexto

La señalización intercambia la descripción de la sesión, las direcciones de
red y los eventos de la sala ("entró X", "el médico admitió al paciente") por
una conexión WebSocket que dura toda la consulta. A diferencia de la API HTTP,
que no guarda estado, esta conexión obliga a mantener a cada cliente en el
mismo nodo (*sticky*). Además, dos participantes de la misma sala pueden quedar
en nodos distintos.

La consigna exige operación continua ante cualquier eventualidad (PR-001,
p. 2): la caída de un nodo de señalización no debe cortar la consulta.

### Cómo se balancea cada plano (conocimiento general)

| Plano | Protocolo | ¿Tiene estado? | Balanceo habitual |
|---|---|---|---|
| API | HTTPS | No | LB capa 7 (round robin / menos conexiones) |
| Señalización | WebSocket (TCP) | Sí (conexión larga) | **Esta decisión** |
| Medios (SFU) | UDP (SRTP) | Sí (sala en memoria) | Ver [asignación de servidores de medios](asignacion-de-servidores-de-medios.md) |
| TURN | UDP/TCP/TLS | Sí (asignación de relay) | Anycast o GeoDNS + DNS round robin |
| Global | DNS | — | GeoDNS por región |

```
                         ┌──────────────┐
  Cliente ──── DNS ────> │   GeoDNS     │  elige región cercana
                         └──────────────┘
     │ (1) HTTPS
     ▼
 ┌────────────────┐     ┌─────────────────────────────┐
 │ LB HTTP (L7)   │───> │ API backend (sin estado) ×N │──┐
 └────────────────┘     └─────────────────────────────┘  │
     │ (2) WebSocket                         ┌──────────────────────┐
     ▼                                       │ Orquestador de salas │
 ┌────────────────┐     ┌──────────────────┐ │ "sala X → SFU 7"     │
 │ LB TCP/WS      │───> │ Señalización ×N  │<┤ (Redis / BD)         │
 └────────────────┘     └──────────────────┘ └──────────────────────┘
     │ (3) UDP directo al SFU asignado ─────────────> ┌───────────┐
     └──────────────────────────────────────────────> │  SFU 7    │
                                                      └───────────┘
```

## Alternativas

### A. Sesión fija + bus pub/sub entre nodos

- Cada cliente cae en cualquier nodo. Los nodos se comunican por un bus de
  mensajes (por ejemplo, Redis pub/sub): el nodo 1 publica "evento de la sala
  X" y el nodo 3 lo reenvía a su cliente.
- **Ventajas:** reparto de carga parejo; agregar nodos es simple.
- **Desventajas:** un componente más (el bus), que también necesita alta
  disponibilidad; un salto extra en cada mensaje.

### B. Enrutamiento por sala (hash del identificador de sala)

- El balanceador usa el identificador de sala para que todos sus
  participantes caigan en el mismo nodo.
- **Ventajas:** sin bus intermedio; el estado de la sala vive en un solo nodo.
- **Desventajas:** reparto desparejo si hay salas muy grandes; agregar o
  quitar nodos obliga a redistribuir salas (hash consistente); el balanceador
  necesita conocer el identificador de sala antes de abrir la conexión.

En ambas alternativas, el estado de la sala se guarda fuera del nodo (Redis o
base de datos). Si un nodo cae, el cliente se reconecta a otro y recupera el
estado. El video no se corta, porque viaja por otro camino directo al SFU.

## Elección

_Pendiente de decisión del equipo._ Recomendación: **A (sesión fija + pub/sub)**,
porque las consultas son mayormente 1 a 1 (supuesto) y el reparto parejo
simplifica el escalado.

## Justificación

- Las salas son chicas, así que el costo del salto extra por el bus es bajo.
- Mantener los nodos intercambiables simplifica la recuperación ante fallas:
  cualquier nodo puede atender la reconexión.
- Restricción IaaS (PR-001, p. 1): el bus y el almacenamiento de estado se
  despliegan como software propio (por ejemplo, Redis en VMs), no como
  servicio gestionado.

## Consecuencias

- El bus pub/sub y el almacén de estado pasan a ser componentes críticos;
  requieren réplica y conmutación automática.
- Los clientes deben implementar reconexión automática del WebSocket, con
  reintentos y retroceso exponencial.

## Verificación

- Prueba de caída: apagar un nodo de señalización en plena consulta y medir
  el tiempo de reconexión. El video no debe interrumpirse.
- Prueba de carga: N salas simultáneas con participantes forzados en nodos
  distintos; verificar la entrega de eventos y su latencia.
