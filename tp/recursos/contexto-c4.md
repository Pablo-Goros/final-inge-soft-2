# Contexto C4 de la Plataforma de Telemedicina

```mermaid
C4Context
    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
    Person(paciente, "Paciente", "Solicita y participa en una teleconsulta.")
    Person(medico, "Médico", "Atiende, revisa estudios, registra observaciones y prescribe.")
    Person(farmacia, "Personal autorizado de farmacia", "Verifica la firma de una receta. Realiza y registra la dispensa en la farmacia.")
    System(plataforma, "Plataforma de Telemedicina en Tiempo Real", "Gestiona la espera y la consulta por video, el registro clínico y el portal de verificación de firmas.")
    System_Ext(redSalud, "Red Nacional de Salud Digital", "Bus de Interoperabilidad para consultar antecedentes e indexar documentos clínicos.")
    Rel(paciente, plataforma, "Solicita consulta")
    Rel(medico, plataforma, "Atiende y registra")
    Rel(farmacia, plataforma, "Verifica firma")
    Rel(plataforma, redSalud, "Consulta y publica documentos autorizados", "FHIR")
    UpdateRelStyle(farmacia, plataforma, $offsetX="-26", $offsetY="-15")
```

El diagrama incluye el Bus de Interoperabilidad que el diseño usa para
consultar antecedentes y publicar documentos. La habilitación del nodo y
la cobertura de la integración quedan por verificar.
