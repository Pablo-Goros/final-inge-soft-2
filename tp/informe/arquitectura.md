# Arquitectura candidata

El sistema incluye la atención bajo demanda, los medios de la consulta,
la historia clínica de las teleconsultas propias y el portal de
validación de firmas. El personal autorizado de una farmacia adherida
consulta el portal. La farmacia realiza y registra la dispensa.
[Requisitos de producto](../requisitos-de-producto.md) · PR-001, p. 2.

[Figura de contexto C4](../recursos/contexto-c4.md) · [Figura de contenedores C4](../recursos/contenedores-c4.md).

## Estructura candidata

El **plano de medios** gestiona la señalización y la transmisión de audio
y video. El **núcleo clínico** agrupa módulos de atención, historia
clínica, recetas y acceso a estudios. Se ejecuta en unidades separadas
por función, con permisos y acceso de red acordes a cada una. El cliente
mantiene la llamada y las operaciones clínicas por canales independientes.
Una falla o un despliegue del núcleo puede interrumpir una operación
clínica sin reiniciar el proceso que sostiene la llamada. Los módulos
pueden conservar las transacciones locales para coordinar las escrituras
del núcleo y su auditoría.

Una aplicación que también contiene la señalización comparte el ciclo
de vida con las llamadas. Separar cada módulo clínico en un microservicio
da mayor independencia, con el costo de coordinar operaciones y fallas
entre servicios. La opción modular con unidades aisladas limita los
despliegues que afectan a cada función y concentra los efectos de una
falla de módulo dentro de su unidad de ejecución. Hay que verificar que
los permisos y las dependencias de software mantengan esas fronteras.
En preproducción se debe ensayar el reinicio de la API clínica con
200 consultas activas y medir cierres y congelamientos respecto de una
línea de base, además de comprobar la denegación de accesos entre zonas.
[Propuesta de descomposición](../decisiones/propuesta/descomposicion-del-sistema.md) · PR-001, p. 2 · EXT-001, secciones «Estilos Arquitectónicos» y «Microservicios» · PR-005, devolución del informe Clases Virtuales.

### Comunicación entre componentes

Los mensajes efímeros de señalización usan NATS autooperado. Para el
trabajo que requiere reintento, el núcleo escribe una entrada de
*outbox* en la misma transacción que cambia el dato clínico. Un
publicador separado la envía a JetStream y los consumidores
deduplican por identificador. En mensajes de integración circulan
referencias opacas y cada consumidor autorizado obtiene los datos por
su canal. Una caída del broker acumula trabajo posterior sin revertir
escrituras confirmadas. La recuperación de una sala se diseña aparte
del espejo asíncrono del broker.
[Propuesta de descomposición](../decisiones/propuesta/descomposicion-del-sistema.md) · [NATS, Core y JetStream](https://docs.nats.io/concepts/jetstream).

### Desarrollo y entrega

El equipo trabaja por iteraciones que resuelven escenarios. La
integración continua comprueba las fronteras de módulos, los
contratos entre el núcleo y medios y la compatibilidad de los
cambios de almacenamiento. Las pruebas en preproducción ensayan
carga y fallas con datos sintéticos antes de publicar gradualmente.
Se elige este proceso para comprobar temprano la asignación única,
el failover y la reversión. Requiere un entorno representativo y
capacidad para ejecutar los ensayos de forma repetible.

Java y Spring Boot con Modulith son candidatos para el núcleo, por
las bibliotecas de firma y la verificación de módulos. La alternativa
Node.js/TypeScript en control de medios aprovecha la API nativa de
control de mediasoup. Se mantienen pendientes las versiones y
frameworks. La comparación del JDK recomienda evaluar Java 25 LTS
junto con las dependencias de firma.
[Propuesta de descomposición](../decisiones/propuesta/descomposicion-del-sistema.md) · [Propuesta de despliegue](../decisiones/propuesta/orquestacion-y-despliegue.md) · EXT-001, «Attribute Driven Design» · PR-001, p. 1.

## Organización de las vistas

| Vista 4+1 | Qué explica en este informe |
|---|---|
| Lógica | Responsabilidades y límites mediante el contexto y los contenedores C4. Se baja a componentes donde hace falta explicar responsabilidades críticas. |
| Procesos | Interacciones, concurrencia, reintentos y recuperación en [Puntos críticos](puntos-criticos.md). |
| Desarrollo | Módulos, artefactos y tecnologías a partir de la descomposición que se confirme. |
| Física | Sitios, servidores, plataformas, protocolos y capacidad normal y ante fallas en [Vista física](vista-fisica.md). |
| Escenarios | Casos que recorren las vistas, como la pérdida de un sitio durante la consulta y la validación de una receta. |

PR-001, p. 1 · EXT-001, secciones «Estándar 4+1» y «Estándar C4».

## Decisiones relacionadas

El estado de cada decisión se determina por su carpeta. Las propuestas reúnen
las elecciones recomendadas por el debate entre rendimiento y operación frente
a seguridad y cumplimiento, pendientes de aceptación por el equipo.

### Aceptadas

Todavía no hay decisiones aceptadas.

### Propuestas

Se listan en orden de dependencia.

#### Infraestructura y estructura

- [Plataforma de infraestructura](../decisiones/propuesta/plataforma-de-infraestructura.md)
- [Descomposición del sistema](../decisiones/propuesta/descomposicion-del-sistema.md)
- [Despliegue geográfico y continuidad](../decisiones/propuesta/despliegue-geografico-y-continuidad.md)
- [Orquestación y despliegue](../decisiones/propuesta/orquestacion-y-despliegue.md)
- [Monitoreo y verificación operativa](../decisiones/propuesta/monitoreo-y-verificacion-operativa.md)

#### Seguridad

- [Identidad y control de acceso](../decisiones/propuesta/identidad-y-control-de-acceso.md)
- [Custodia de claves y firma de recetas](../decisiones/propuesta/custodia-de-claves-y-firma-de-recetas.md)
- [Protección del tráfico](../decisiones/propuesta/proteccion-del-trafico.md)

#### Videollamada

- [Topología de transmisión de video](../decisiones/propuesta/topologia-de-transmision-de-video.md)
- [Admisión y recuperación de consultas](../decisiones/propuesta/admision-y-recuperacion-de-consultas.md)
- [Asignación de servidores de medios](../decisiones/propuesta/asignacion-de-servidores-de-medios.md)
- [Balanceo de la señalización](../decisiones/propuesta/balanceo-de-senalizacion.md)
- [Adaptación a conectividad limitada](../decisiones/propuesta/adaptacion-a-conectividad-limitada.md)

#### Datos clínicos, recetas y estudios

- [Historia clínica: alcance y persistencia](../decisiones/propuesta/historia-clinica-alcance-y-persistencia.md)
- [Registro y validación de recetas](../decisiones/propuesta/registro-y-validacion-de-recetas.md)
- [Acceso y visualización de estudios](../decisiones/propuesta/acceso-y-visualizacion-de-estudios.md)
