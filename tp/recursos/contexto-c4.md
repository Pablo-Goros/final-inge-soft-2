# Contexto C4 de la Plataforma de Telemedicina

```mermaid
%% salida: c4-contexto.png
flowchart TB
    paciente("Paciente<br/>[Persona]<br/>Pide y realiza<br/>la consulta")
    medico("Médico<br/>[Persona]<br/>Atiende, registra<br/>y prescribe")
    farmaceutico("Farmacéutico<br/>[Persona]<br/>Verifica recetas<br/>en el mostrador")
    operacion("Equipo de operación<br/>[Persona]<br/>Despliega<br/>y monitorea")

    plataforma["Plataforma de Telemedicina<br/>en Tiempo Real<br/>[Sistema]<br/>Video bajo demanda, historia<br/>clínica, recetas y validación"]

    red["Red Nacional de<br/>Salud Digital<br/>[Sistema externo]<br/>Bus de Interoperabilidad"]
    estado["RENAPER, Mi Argentina,<br/>REFEPS y REFES<br/>[Sistemas externos]<br/>Identidad y registros"]
    certificadores["Certificadores de<br/>firma digital<br/>[Sistemas externos]<br/>Principal y respaldo"]
    recetas["Repositorios e índice<br/>de recetas electrónicas<br/>[Sistemas externos]"]

    paciente -->|"HTTPS, WSS<br/>y WebRTC"| plataforma
    medico -->|"HTTPS, WSS<br/>y WebRTC"| plataforma
    farmaceutico -->|"Escanea el QR<br/>HTTPS"| plataforma
    operacion -->|"Red de<br/>administración"| plataforma
    plataforma -->|"Antecedentes y<br/>documentos · FHIR"| red
    plataforma -->|"Alta y matrícula<br/>HTTPS"| estado
    plataforma -->|"Firma remota<br/>HTTPS"| certificadores
    plataforma -.->|"Intercambio de recetas<br/>para producción"| recetas
    medico -.->|"Autoriza<br/>cada firma"| certificadores

    classDef persona fill:#fbf4e8,stroke:#8a6d3b
    classDef sistema fill:#ebf2f8,stroke:#38556f,stroke-width:2px
    classDef externo fill:#f2f2f2,stroke:#7a7a7a,stroke-dasharray:4 3
    class paciente,medico,farmaceutico,operacion persona
    class plataforma sistema
    class red,certificadores,estado,recetas externo
```

La plataforma es el único sistema propio. El Bus de Interoperabilidad
aporta antecedentes y recibe los documentos que el paciente autoriza
publicar. La habilitación del nodo y la cobertura de la integración
quedan por verificar. El médico autoriza cada firma ante el
certificador, que custodia su clave. La farmacia realiza y registra la
dispensa en su propio sistema, fuera del alcance.

El enlace punteado a los repositorios y al índice de recetas identifica
la integración prevista para la puesta en producción.
