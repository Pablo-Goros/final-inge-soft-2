---
titulo: Cortacircuitos
alias: [Circuit Breaker]
fuentes: [EXT-001]
relacionados: [atributos-de-calidad]
prerrequisitos: []
---

# Cortacircuitos

Un cortacircuitos interrumpe temporalmente las llamadas a una dependencia
cuando la tasa de fallas supera un umbral. Luego permite algunas llamadas de
prueba para evaluar la recuperación. Busca evitar que los reintentos
acumulados aumenten la carga durante una falla.
[EXT-001, sección «Patrones a Nivel de Comunicación»]

## Criterios de diseño

Si el equipo elige este patrón, documentar qué fallas hacen abrir el
circuito, cuándo se prueba la recuperación y qué respuesta recibe el
consumidor durante la interrupción. Revisar el comportamiento junto a la
política de tiempos de espera y reintentos del flujo.
[EXT-001, sección «Patrones a Nivel de Comunicación»]
