---
titulo: Selección de persistencia
alias: [Elección de base de datos]
fuentes: [EXT-001]
relacionados: [atributos-de-calidad]
prerrequisitos: []
---

# Selección de persistencia

La selección depende de quién accede a los datos, qué operaciones realiza,
qué forma y volumen tienen los datos y qué garantías necesita el sistema.
[EXT-001, sección «Bases No Relacionales»]

## Criterios de diseño

Identificar las reglas de integridad, las escrituras que requieren
transacciones y las consultas representativas. Una base relacional
transaccional ofrece restricciones de integridad y acceso concurrente. Los
modelos de documentos y clave-valor pueden acomodar otros patrones de acceso,
como recuperar estructuras variables o consultar por clave. Comparar las
alternativas sobre las operaciones reales del caso.
[EXT-001, secciones «Bases de Datos» y «Bases No Relacionales»]

Distinguir cuellos de botella de lectura y escritura. En un esquema con
primario y réplicas de lectura, las escrituras siguen concentradas en el
primario. Si la carga dominante es de escritura, evaluar el costo de
coordinar escrituras antes de elegir una estrategia con varios primarios.
[EXT-001, sección «Escalamiento de Bases Relacionales»]
