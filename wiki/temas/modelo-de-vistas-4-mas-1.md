---
titulo: Modelo de vistas 4+1
alias: ["4+1 architectural view model", "Kruchten"]
fuentes: [EXT-001]
relacionados: [modelo-c4]
prerrequisitos: []
---

# Modelo de vistas 4+1

El modelo de Kruchten documenta una arquitectura mediante cuatro vistas y
escenarios que muestran cómo se relacionan. [EXT-001, sección «Estándar 4+1»]

| Vista | Pregunta que responde |
|---|---|
| Lógica | ¿Cómo se organizan las responsabilidades y los modelos del sistema? |
| Procesos | ¿Cómo colaboran y se sincronizan los procesos durante la ejecución? |
| Desarrollo | ¿Cómo se organiza el software en módulos, repositorios y bibliotecas? |
| Física | ¿Dónde se ejecuta el software y cómo se distribuye la infraestructura? |

## Criterios de diseño

Recorrer los escenarios importantes entre vistas. Por ejemplo, para explicar
un trabajo concurrente, mostrar quién lo ejecuta en la vista de procesos y
dónde se ejecuta en la vista física. Mantener coherentes las vistas y elegir
su nivel de detalle según las preguntas de sus lectores.
[EXT-001, sección «Estándar 4+1»]
