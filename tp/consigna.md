# Consigna vigente

La consigna completa figura en el [PDF original de PR-001](../fuentes/practica-procesada/originales/final-inge-soft-2-consigna.pdf) y en su [extracto](../fuentes/practica-procesada/extractos/PR-001.md).

## Sistema 2 - Plataforma de Telemedicina en Tiempo Real

El Sistema 2 es el tema asignado al equipo (PR-001, p. 2).

> Se solicita desarrollar una plataforma nacional de consulta médica virtual
> que soporte videollamadas en alta definición entre profesionales de la salud
> y pacientes. Durante las consultas, los médicos deben poder visualizar
> estudios de alta resolución, prescribir medicamentos con firma digital
> validada al instante por farmacias adheridas y registrar observaciones en
> la historia clínica del paciente sin interrumpir la transmisión.
>
> Dada la naturaleza crítica de las emergencias médicas y las regulaciones
> sanitarias sobre datos sensibles de los pacientes, la plataforma debe
> asegurar cero fluctuación en las transmisiones de video, protección
> absoluta del tráfico contra intercepciones y operación continua
> ininterrumpida ante cualquier eventualidad o fallas en zonas remotas.

## Entrega y defensa

> El final consiste en la elaboración de un informe escrito grupal definiendo
> la arquitectura a utilizarse para el sistema planteado.

La entrega se limita al diseño y su justificación. El informe describe cómo se
implementaría y desplegaría la plataforma con el nivel de detalle indicado abajo
(PR-001, p. 1).

La defensa oral es virtual y comienza el día 10 a las 19 h. El informe se
entrega por correo electrónico a más tardar a la medianoche del día anterior
(PR-001, p. 1). Queda por confirmar el mes y el año de la defensa.

## Contenido mínimo del informe

Según PR-001 (p. 1), el informe debe incluir lo siguiente.

- Carátula e índice.
- Funcionalidades requeridas, ordenadas por importancia.
- Atributos de calidad, ordenados por importancia y justificados.
- Arquitectura candidata de alto nivel, con una explicación de cómo responde
  a cada atributo de calidad. Para cada capa o componente, detallar la
  implementación elegida, sus razones y debilidades. Cuando corresponda,
  documentar las alternativas analizadas y justificar la elección con referencias.
- Resolución detallada y justificada de los puntos críticos, con UML de
  implementación cuando haga falta.
- Vista física con diagramas de servidores, protocolos y plataformas.
- Supuestos, riesgos, no riesgos y trade-offs, justificados desde el negocio.

Se espera un nivel de detalle superior al del parcial, especialmente en los
puntos críticos y la vista física. La documentación debe tener en cuenta 4+1
y C4 y justificar las decisiones de implementación, incluidos lenguajes,
frameworks, librerías, metodologías y procesos (PR-001, p. 1).

## Restricción de nube pública

Si se elige un proveedor de nube pública, solo se pueden usar servicios de
infraestructura (IaaS). La consigna establece que el uso de servicios
gestionados o privativos del proveedor implica la reprobación automática
(PR-001, p. 1).

## Preguntas abiertas

- Los [atributos de calidad](latex/secciones/atributos-de-calidad.tex) proponen
  umbrales para estabilidad, ingreso y validación de recetas. Queda
  por verificar el perfil de red, el universo de clientes y la carga
  de farmacia que cubrirán los ensayos.
- La [vista física](latex/secciones/vista-fisica.tex) define la caída de un
  sitio como caso de recuperación. Queda por medir las rutas de zonas
  remotas y la capacidad disponible en los sitios candidatos.
- La [protección de tráfico](decisiones/propuesta/proteccion-del-trafico.md)
  propone cifrado de extremo a extremo para medios. Quedan por verificar
  los clientes, el manejo de claves y el comportamiento en la reconexión.
