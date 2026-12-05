---
titulo: Estilos arquitectónicos
alias: [Architectural styles]
fuentes: [EXT-001]
relacionados: [diseno-dirigido-por-atributos]
prerrequisitos: [atributos-de-calidad]
---

# Estilos arquitectónicos

Un estilo describe una forma de organizar elementos de un sistema y sus
interacciones. Un sistema puede combinar estilos para subsistemas o flujos con
necesidades distintas. [EXT-001, sección «Estilos Arquitectónicos»]

## Criterios de diseño

Para un flujo de datos en etapas, el procesamiento por lotes completa una
etapa antes de pasar a la siguiente. Si falla una etapa, el diseño debe
definir si revierte todo el lote, guarda un punto de reanudación o aparta el
registro problemático para reprocesarlo. En un flujo de tuberías y filtros
las etapas pueden procesar datos a medida que llegan. Allí importa qué ocurre
con los datos en tránsito al fallar una etapa.
[EXT-001, sección «Estilos Arquitectónicos»]

En una arquitectura por capas, cada capa ofrece servicios a la superior y
usa los de la inferior. El esfuerzo de separar capas se justifica cuando
expresan responsabilidades o niveles de abstracción que el diseño necesita.
[EXT-001, sección «Estilos Arquitectónicos»]
