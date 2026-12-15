# System Architecture

## Extended AgriVibe

```mermaid
flowchart TD
    U[Farmer] --> F[Gradio Frontend]
    F --> B[FastAPI Backend /chat]
    B --> L[Language Detection]
    L --> T[Input Translation if Sinhala]
    T --> G[Existing Guardrails]
    G --> C[Ask First Middleware]
    C <--> M[Farmer Store and Conversation State]
    C -->|Missing information| Q[Clarification Question]
    C -->|Sufficient information| O[Orchestrator]
    O --> W[Weather Agent]
    O --> FC[Farm Context Agent]
    O --> K[Knowledge Agent]
    O --> A[Advisory Agent]
    W --> S[FieldSat MCP Server]
    FC --> S
    S --> OM[Open-Meteo]
    S --> CP[Copernicus]
    K --> P[Pinecone Vector Database]
    W --> O
    FC --> O
    K --> O
    A --> O
    O --> R[Final English Answer]
    Q --> V[Output Language Layer]
    R --> V
    V --> X[Validate Numbers and Field IDs]
    X --> F
    B -. Observability .-> LF[Langfuse]
```

The language layer also performs moderation and personal
information redaction before translating Sinhala input.

The diagram represents logical information flow rather than
a mandatory sequence of all specialist calls.

## Specialist responsibilities

| Agent | Responsibility |
|---|---|
| Orchestrator | Classifies requests and coordinates specialists |
| Weather | Weather observations and forecasts |
| Farm Context | Satellite and field condition analysis |
| Knowledge | Retrieval of agricultural documents |
| Advisory | Evidence-based agricultural recommendations |

Knowledge requests generally use the knowledge specialist.
Field-state requests use the relevant field or weather
specialists. Decision requests gather relevant evidence
before advisory recommendations.

## Memory

InMemorySaver maintains conversation state by thread ID.

InMemoryStore maintains saved farmer information by user ID.

Requirements contain relevant field, crop, problem and timeframe
information.

Findings contain specialist evidence used by the orchestrator.

The memory is process-local and does not survive backend restarts.

## Production deployment

```mermaid
flowchart LR
    U[Browser] -->|HTTP 7860| F[Frontend Container]
    subgraph AWS[EC2 Docker Compose]
        F -->|HTTP 8000| B[Backend Container]
        B -->|MCP HTTP 8001| S[FieldSat Container]
    end
    B --> AI[OpenAI]
    B --> P[Pinecone]
    B --> L[Langfuse]
    S --> W[Open-Meteo]
    S --> C[Copernicus]
```

Only frontend port 7860 is published to the internet.

Backend port 8000 and FieldSat port 8001 are internal to
the Docker Compose network.

Administrative SSH access uses port 22 restricted to the
administrator's current public IP address.
