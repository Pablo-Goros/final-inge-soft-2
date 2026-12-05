---
titulo: Modelo C4
alias: [Context Containers Components Code]
fuentes: [EXT-001]
relacionados: [modelo-de-vistas-4-mas-1]
prerrequisitos: []
---

# Modelo C4

C4 documenta la estructura del software en niveles de detalle. El contexto
muestra el sistema y sus interacciones con personas y sistemas externos. El
nivel de contenedores muestra aplicaciones y almacenes de datos. El de
componentes muestra cómo se organiza un contenedor internamente. El nivel de
código detalla la implementación de un componente.
[EXT-001, sección «Estándar C4»]

## Criterios de diseño

Usar el nivel que responde la pregunta del lector. Para mostrar el límite
con sistemas externos, utilizar el contexto. Para explicar la distribución
de responsabilidades entre partes ejecutables, usar el nivel de
contenedores. Para una interacción en tiempo de ejecución que requiera más
detalle, complementar con una vista de procesos.
[EXT-001, sección «Estándar C4»]
