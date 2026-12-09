# Análisis de requisitos funcionales

| Requisito | Solución candidata y escenario que la comprueba |
|---|---|
| Solicitar y realizar consulta por video HD | El núcleo controla la cola y la asignación única. El plano de medios prepara la sala, señaliza a los participantes y reenvía video cifrado. Se prueba la reconexión de la misma consulta, el perfil nominal de 720p30 y la degradación asimétrica. [Admisión](puntos-criticos.md#atención-bajo-demanda-y-reconexión) · [Medios](vista-fisica.md#presupuesto-inicial-de-video). |
| Consultar y registrar historia clínica durante la videollamada | APIs independientes del transporte de medios. Una escritura clínica conserva el identificador de reintento y se confirma con acuse del otro sitio. Se prueba la pérdida de respuesta antes y después de confirmar. [Escrituras clínicas](puntos-criticos.md#escrituras-clínicas-durante-la-caída-de-un-sitio). |
| Emitir receta con firma digital | El núcleo conserva el estado del pedido de firma. Una falla externa puede dejar la receta pendiente, con aviso y finalización por el prescriptor autorizado. Se prueba falla del prestador y recuperación del mismo pedido. [Firma](puntos-criticos.md#caída-del-prestador-de-firma-digital). |
| Verificar una firma en una farmacia adherida | El portal autoriza al usuario de farmacia, recupera evidencia de la receta y audita el resultado. Se ensayan firmas válidas, inválidas y evidencia insuficiente. El bloque de datos debe acordar el presupuesto de latencia. [Validación](puntos-criticos.md#validación-de-firma-en-farmacias). |
| Acceder a estudios de alta resolución | La propuesta de datos prefiere reutilizar aportes y admite subir estudios en tránsito. Se evalúa la capacidad de visualizar una serie de alta resolución mientras los medios tienen prioridad. La integración de origen condiciona el almacenamiento definitivo. [Estudios](puntos-criticos.md#estudios-durante-la-consulta). |
| Identificar y autorizar a los participantes | Identidades y permisos diferenciados por función. La propuesta de identidad vincula el acceso a la consulta o a la función autorizada de farmacia. Se comprueban las denegaciones fuera de alcance y el acceso durante la reconexión. [Identidad y control de acceso](../decisiones/propuesta/identidad-y-control-de-acceso.md). |

El orden y la funcionalidad se derivan de PR-001, p. 2, y de los
[requisitos de producto](../requisitos-de-producto.md).
