# Introducción

La Plataforma de Telemedicina en Tiempo Real permite solicitar y
atender consultas médicas virtuales bajo demanda en Argentina.
Durante la llamada, el médico puede consultar la historia de las
teleconsultas de la plataforma, revisar estudios, registrar
observaciones y prescribir. El personal autorizado de una farmacia
adherida verifica la firma digital de la receta en el portal de la
plataforma. La farmacia realiza y registra la dispensa.
[Consigna vigente](../consigna.md) · PR-001, p. 2 · [Requisitos de producto](../requisitos-de-producto.md).

La arquitectura prioriza la continuidad del video, la confidencialidad
del contenido y la conservación de operaciones clínicas confirmadas.
La carga de diseño es de 200 consultas activas simultáneas. La espera
tiene un perfil propio. El informe desarrolla las responsabilidades,
su implementación candidata, su despliegue y las pruebas propuestas
para operación normal, degradación de red y pérdida de un sitio.
[Supuestos](supuestos.md) · [Vista física](vista-fisica.md).
