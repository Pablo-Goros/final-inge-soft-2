# Riesgos, no riesgos y trade-offs

## Riesgos identificados

- Una misma receta puede presentarse en más de una farmacia. El portal
  audita las validaciones y cada farmacia conserva la evidencia de
  sus dispensas. Quedan por evaluar las medidas frente a presentaciones
  repetidas. [Requisitos de producto](../requisitos-de-producto.md#3-validación-en-farmacias).
- El desborde nacional puede tardar en habilitarse o quedar indisponible.
  La recuperación acordada se dimensiona con capacidad nacional propia.
  El efecto sobre los pedidos nuevos depende de la política de admisión
  y del perfil de espera. [Propuesta de infraestructura](../decisiones/propuesta/plataforma-de-infraestructura.md#capacidad-de-medios-y-admisión-en-picos).
- Una ruta, instalación o dependencia operativa compartida puede dejar
  inaccesibles un núcleo y el testigo de quórum en el mismo incidente.
  Se comprueba la independencia física y se ensaya una pérdida
  simultánea antes de dar por cubierta la promoción automática.
  [Vista física](vista-fisica.md#persistencia-quórum-y-respaldo).
- Un drenaje largo puede demorar un parche. Se comprueba la reserva
  antes de retirar el nodo y se ensaya por separado la migración a la
  reserva para intervenciones urgentes.
  [Despliegue con consultas activas](puntos-criticos.md#despliegue-con-consultas-activas).

## Compromisos del diseño

- Dimensionar AMBA y Córdoba para 200 consultas cada uno conserva
  la capacidad nominal al perder un sitio. Con los dos núcleos sanos,
  parte de la capacidad queda reservada. El mantenimiento se aplaza
  si consumiría esa reserva.
- Confirmar escrituras en ambos sitios protege las operaciones ya
  confirmadas ante una pérdida de sitio. Pagar el viaje entre núcleos
  en cada confirmación aumenta su latencia. Si se pierde la copia
  remota, el médico debe poder distinguir lo pendiente de lo guardado.
- Para la lectura degradada del historial, el quórum de JetStream del
  sitio sobreviviente confirma la auditoría antes de entregar los datos.
  Si se pierde también ese sitio antes de la réplica asíncrona, se puede
  perder el evento de auditoría. [Regla de lectura degradada](../decisiones/propuesta/identidad-y-control-de-acceso.md#lectura-degradada-del-historial).
- El cifrado de extremo a extremo se mantiene con ruta directa, SFU
  o relay TURN. Los equipos incompatibles quedan fuera de la llamada
  y una pérdida total de conectividad IP obliga a pausarla.

## Escenarios cubiertos por el diseño

- Una caída aislada del núcleo clínico deja la llamada en su plano de
  medios. Mantener el audio y el video depende de que el SFU, el cliente
  y su enlace sigan disponibles.
- La caída del firmador deja visible un pendiente de receta y permite
  cerrar la consulta si el registro clínico sigue operativo. La firma
  queda sujeta al restablecimiento del circuito de emisión.
