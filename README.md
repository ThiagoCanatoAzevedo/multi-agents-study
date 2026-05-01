# Multi-Agents Study

A sophisticated **Retrieval-Augmented Generation (RAG)** system that leverages multiple LLM providers and hybrid search strategies to answer questions with contextual awareness. This project combines graph-based and vector-based retrieval to deliver intelligent, context-aware responses.

---

## Features

- **Multi-Strategy Retrieval**: Vector search, Graph search, and Hybrid approaches
- **Multiple LLM Providers**: Support for OpenAI and local LLM models
- **Graph Database Integration**: Neo4j for knowledge graph storage and traversal
- **Vector Search**: PostgreSQL with pgvector extension for semantic similarity
- **Async API**: FastAPI-based REST API with async/await support
- **Scalable Architecture**: Containerized with Docker Compose for easy deployment

---

## Architecture

### Project Structure

```
multi-agents-study/
├── Domain/
│   └── UseCases/
│       └── AskQuestion.py           # Core use case logic
├── Infrastructure/
│   ├── Graph/
│   │   ├── GraphBuilder.py          # Neo4j graph construction
│   │   ├── Neo4jGraphRepository.py  # Graph data access
│   │   └── Prompt.py                # Prompt management
│   ├── LLM/
│   │   ├── LLMFactory.py            # LLM provider factory
│   │   ├── LocalClient.py           # Local LLM integration
│   │   └── OpenAIClient.py          # OpenAI API integration
│   ├── Vector/
│   │   └── PostgresVectorRepository.py  # Vector search repository
│   └── Ingestion/
│       ├── seed_embeddings.py       # Embedding generation
│       └── seed_graph.py            # Graph data seeding
├── ZAPI/
│   ├── main.py                      # FastAPI application
│   ├── Controllers/
│   │   └── AskController.py         # API endpoint handlers
│   └── DTOs/
│       └── AskRequest.py            # Request DTOs
├── docker-compose.yaml
├── requirements.txt
└── README.md
```

### Component Overview

| Component | Purpose | Technology |
|-----------|---------|-----------|
| **Domain** | Business logic and use cases | Python |
| **Infrastructure.Graph** | Knowledge graph management | Neo4j |
| **Infrastructure.LLM** | Language model integration | OpenAI, Local LLMs |
| **Infrastructure.Vector** | Semantic search backend | PostgreSQL + pgvector |
| **Infrastructure.Ingestion** | Data ingestion pipeline | LlamaIndex |
| **ZAPI** | REST API layer | FastAPI |

---

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.8+
- Neo4j instance (or use Docker)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/ThiagoCanatoAzevedo/multi-agents-study.git
   cd multi-agents-study
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   ```
   Configure the following variables:
   ```env
   POSTGRES_CONNECTION_STRING=postgresql://postgres:root@localhost:5432/multi_agents_db
   NEO4J_URI=bolt://localhost:7687
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=password
   OPENAI_API_KEY=your_openai_key_here
   LLM_PROVIDER=openai  # or 'local'
   ```

3. **Start the infrastructure**
   ```bash
   docker-compose up -d
   ```

   This will start:
   - PostgreSQL with pgvector (port 5432)
   - PgAdmin (port 80)

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Start the API server**
   ```bash
   uvicorn ZAPI.main:app --reload
   ```

   The API will be available at `http://localhost:8000`

---

## Usage

### API Endpoints

#### Ask Question
```http
POST /ask
Content-Type: application/json

{
  "query": "What is the capital of France?",
  "strategy": "hybrid",
  "provider": "openai"
}
```

**Parameters:**
- `query` (string, required): The question to answer
- `strategy` (string, required): Retrieval strategy - `vector`, `graph`, or `hybrid`
- `provider` (string, required): LLM provider - `openai` or `local`

**Response:**
```json
{
  "answer": "The capital of France is Paris...",
  "sources": [
    {
      "text": "Source text snippet",
      "metadata": {
        "source": "document_name",
        "page": 1
      }
    }
  ]
}
```

### Retrieval Strategies

| Strategy | Description | Best For |
|----------|-------------|----------|
| **vector** | Semantic similarity search in PostgreSQL | General knowledge queries |
| **graph** | Knowledge graph traversal in Neo4j | Relationship-based queries |
| **hybrid** | Combines vector and graph results | Complex, multi-faceted questions |

### Example Requests

**Vector Search**
```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Explain machine learning",
    "strategy": "vector",
    "provider": "openai"
  }'
```

**Graph Search**
```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the relationships between concepts?",
    "strategy": "graph",
    "provider": "openai"
  }'
```

**Hybrid Search (Recommended)**
```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Complex question requiring both context and relationships",
    "strategy": "hybrid",
    "provider": "openai"
  }'
```

---

## Configuration

### Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `POSTGRES_CONNECTION_STRING` | PostgreSQL connection URL | `postgresql://user:pass@host:5432/db` |
| `NEO4J_URI` | Neo4j database URI | `bolt://localhost:7687` |
| `NEO4J_USER` | Neo4j username | `neo4j` |
| `NEO4J_PASSWORD` | Neo4j password | `password` |
| `OPENAI_API_KEY` | OpenAI API key | `sk-...` |
| `LLM_PROVIDER` | Default LLM provider | `openai` or `local` |

### Docker Services

The `docker-compose.yaml` includes:

- **PostgreSQL with pgvector**: Vector database for embeddings
- **PgAdmin**: Web interface for PostgreSQL management

To extend with Neo4j:
```yaml
neo4j:
  image: neo4j:latest
  environment:
    NEO4J_AUTH: neo4j/password
  ports:
    - "7687:7687"
    - "7474:7474"
```

---

## Data Ingestion

### Seed Vector Embeddings
```bash
python Infrastructure/Ingestion/seed_embeddings.py
```

### Seed Graph Database
```bash
python Infrastructure/Ingestion/seed_graph.py
```

---

## Key Components

### AskQuestion Use Case
Located in `Domain/UseCases/AskQuestion.py`, this is the core business logic that:
1. Embeds the user query
2. Searches the appropriate data source (vector, graph, or both)
3. Deduplicates results
4. Generates an answer using the selected LLM provider

### LLMFactory
Handles dynamic LLM provider selection and initialization:
- **OpenAI**: Uses official OpenAI API
- **Local**: Integrates local LLM models via LlamaIndex

### Repositories
- **Neo4jGraphRepository**: Manages knowledge graph operations
- **PostgresVectorRepository**: Handles vector similarity search

---

## Dependencies

Key packages:
- **FastAPI**: Modern Python web framework
- **Uvicorn**: ASGI web server
- **Neo4j**: Graph database driver
- **asyncpg**: Async PostgreSQL driver
- **OpenAI**: OpenAI API client
- **LlamaIndex**: LLM framework and tools
- **python-dotenv**: Environment variable management

See `requirements.txt` for the complete list.

---

## Testing

```bash
# Run tests (if available)
pytest tests/

# Check code quality
black . --check
pylint .
```

---

## API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Monitoring

### PgAdmin
Access the PostgreSQL management interface:
- URL: http://localhost
- Email: `admin@example.com`
- Password: `admin123`

### Neo4j Browser
If Neo4j is deployed via Docker, access the graph browser at:
- URL: http://localhost:7474

---

## Development

### Project Structure Conventions

- **Domain**: Business logic (use cases, entities)
- **Infrastructure**: Technical implementations (databases, external services)
- **ZAPI**: API layer (routes, controllers, DTOs)

### Adding New Strategies

To add a new retrieval strategy:

1. Update `_VALID_STRATEGIES` in `Domain/UseCases/AskQuestion.py`
2. Implement strategy logic in the `AskQuestion.execute()` method
3. Update documentation

### Adding New LLM Providers

To support additional LLM providers:

1. Create a new client class in `Infrastructure/LLM/`
2. Register it in `LLMFactory.create_async()`
3. Update environment configuration