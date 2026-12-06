# Atributos de calidad

Los atributos se presentan de mayor a menor importancia. Para cada uno se
propone un escenario con medidas observables (EXT-001, sección «Calidad»).

## 1. Disponibilidad

La consigna exige una «operación continua ininterrumpida» y destaca el carácter
crítico de las emergencias médicas. Una caída de la plataforma puede impedir que
un paciente reciba atención cuando la necesita (PR-001, p. 2).

Durante una ventana de observación, se mide la proporción de intentos válidos de
consulta que logran establecer una videollamada en el tiempo de espera acordado
y bajo las condiciones de red cubiertas.

## 2. Seguridad

La consigna exige «protección absoluta del tráfico contra intercepciones» por la
sensibilidad de los datos de los pacientes. También exige firmar digitalmente las
recetas para que las farmacias adheridas puedan verificar su firma y detectar
alteraciones del contenido firmado (PR-001, p. 2).

En una consulta de prueba, se comprueba que el tráfico observado en los tramos
evaluados no exponga datos clínicos legibles, que una cuenta sin los permisos
correspondientes reciba una denegación al solicitar la historia clínica y que
la validación detecte una receta alterada.

## 3. Rendimiento

La consigna pide videollamadas en alta definición con «cero fluctuación», la
visualización de estudios de alta resolución durante la consulta y la validación
de recetas «al instante». La consulta depende de que la conversación siga
fluida mientras el profesional accede a la información clínica (PR-001, p. 2).

Con una videollamada activa, se miden la resolución efectiva, la latencia, la
variación del retardo (*jitter*) y la duración de los congelamientos mientras el
profesional abre un estudio o registra una observación. También se mide cuánto
tarda en visualizarse el estudio y cuánto transcurre desde que la farmacia
inicia la validación de la firma hasta que obtiene el resultado.

## 4. Tolerancia a fallas

La exigencia de continuidad incluye las fallas en zonas remotas. Una consulta
en curso debe poder continuar ante las fallas cubiertas por el diseño, como la
caída de un componente o la degradación de la conexión de un participante
(PR-001, p. 2).

Durante una videollamada se simulan por separado la caída de un nodo de
señalización y la degradación del enlace de un participante en una zona remota.
En cada caso se observa si la consulta continúa y se mide cuánto se interrumpe
la transmisión y cuánto tarda en recuperarse la función afectada.

## 5. Confiabilidad

Del requisito de registrar observaciones en la historia clínica se deriva que
cada observación confirmada debe quedar asociada al paciente correcto y seguir
disponible en consultas posteriores. Perder o duplicar una observación afecta la
información con la que el profesional continúa la atención (PR-001, p. 2).

En una prueba prolongada con consultas sucesivas bajo carga habitual, se mide la
proporción de observaciones confirmadas que se recuperan completas y que figuran
una sola vez en la historia clínica correspondiente.

## 6. Interoperabilidad

La consigna pide que las farmacias adheridas validen la firma digital de las
recetas al instante (PR-001, p. 2). Si la validación se hace desde los sistemas de
las farmacias, la plataforma debe entregar la receta firmada en un formato que
esos sistemas puedan interpretar y verificar. El canal de validación queda por
confirmar.

Si se confirma la integración, se comprueba que un sistema de farmacia pueda
interpretar una receta de prueba y obtener el resultado esperado para firmas
válidas e inválidas.

## 7. Escalabilidad

El alcance nacional de la plataforma y el uso de videollamadas en alta
definición justifican prever aumentos en la cantidad de consultas simultáneas.
La capacidad debe poder crecer con la demanda y sostener los objetivos de
rendimiento (PR-001, p. 2).

En una prueba de carga, se compara cuántas consultas simultáneas cumplen los
objetivos de rendimiento antes y después de aumentar la capacidad disponible.
El perfil de demanda queda por estimar.

## 8. Auditabilidad

De la sensibilidad de los datos clínicos y del uso de recetas firmadas se
infiere la necesidad de reconstruir, ante una revisión o un incidente, quién
accedió a una historia clínica, registró una observación o emitió una receta
(PR-001, p. 2).

Al revisar una consulta de prueba, se mide qué proporción de esas operaciones
puede reconstruirse identificando al actor, la acción, el recurso afectado y el
momento en que ocurrió.

## 9. Usabilidad

La consigna pide que el profesional pueda revisar estudios y registrar
observaciones mientras atiende la videollamada. De ese flujo se infiere que el
profesional debe poder completar esas tareas con pocos errores y mantener la
conversación con el paciente (PR-001, p. 2).

En consultas simuladas con usuarios representativos, se mide el tiempo y la
tasa de errores al ingresar a la videollamada, abrir un estudio y guardar una
observación.

## 10. Mantenibilidad

La exigencia de operación continua también condiciona las tareas de
mantenimiento. Se infiere que el equipo técnico debe poder corregir y actualizar
la plataforma con un esfuerzo acotado y con el menor impacto posible sobre las
consultas en curso (PR-001, p. 2).

Ante una corrección de prueba en la emisión de recetas, se mide el tiempo
necesario para aplicar y verificar el cambio y se cuenta cuántas consultas se
ven afectadas durante el despliegue.

## Criterios de evaluación pendientes

Quedan por acordar las condiciones de red, los perfiles de carga, las ventanas
de observación y los umbrales de aceptación de las medidas propuestas. También
falta precisar el alcance de la protección del tráfico y las fallas que debe
cubrir el diseño. [Preguntas abiertas de la consigna](../consigna.md#preguntas-abiertas).
