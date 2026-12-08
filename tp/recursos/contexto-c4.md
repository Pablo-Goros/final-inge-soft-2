# Contexto C4 de la Plataforma de Telemedicina

```mermaid
C4Context
    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
    Person(paciente, "Paciente", "Solicita y participa en una teleconsulta.")
    Person(medico, "Médico", "Atiende, revisa estudios, registra observaciones y prescribe.")
    Person(farmacia, "Personal autorizado de farmacia", "Verifica la firma de una receta. Realiza y registra la dispensa en la farmacia.")
    System(plataforma, "Plataforma de Telemedicina en Tiempo Real", "Gestiona la espera y la consulta por video, el registro clínico y el portal de verificación de firmas.")
    Rel(paciente, plataforma, "Solicita consulta")
    Rel(medico, plataforma, "Atiende y registra")
    Rel(farmacia, plataforma, "Verifica firma")
    UpdateRelStyle(farmacia, plataforma, $offsetX="-26", $offsetY="-15")
```

El diagrama muestra los actores del alcance vigente. Las integraciones
de firma y estudios se incorporan a esta vista cuando se confirme el
límite de cada una.
