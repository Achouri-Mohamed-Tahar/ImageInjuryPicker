# Swift Triage Body Mapper

A FastAPI microservice that translates 2D SVG body-part interactions into clinical starting points for the **Triage Engine**.

## Architecture

```
┌──────────────┐        POST /map-injury         ┌───────────────────┐
│   Frontend   │ ──────────────────────────────►  │  Body Mapper      │
│  (SVG Body)  │  { body_part_id, session_id }    │  :8002             │
└──────────────┘                                  └────────┬──────────┘
                                                           │
                                     4× POST /next-question│
                                     (sex → age → chief    │
                                      complaint → done)    │
                                                           ▼
                                                  ┌───────────────────┐
                                                  │  Triage Engine    │
                                                  │  :8001             │
                                                  └───────────────────┘
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/map-injury` | Map a body-part SVG ID to a triage session. Returns the first clinical question. |
| `GET` | `/metadata/body-parts` | List all valid SVG IDs the frontend should support. |
| `GET` | `/health` | Liveness probe. |
| `GET` | `/docs` | Interactive Swagger UI (auto-generated). |

## SVG ID Mapping

The service maps **31 body regions** across 4 anatomical zones to 6 chief complaints:

| Zone | Example SVG IDs | Chief Complaint |
|------|-----------------|-----------------|
| Head | `head_top`, `head_front`, `neck_front` | `neurological` / `respiratory` |
| Torso | `chest_front`, `stomach_lower`, `pelvis_front` | `chest_pain` / `abdominal` |
| Arms | `arm_left`, `hand_right`, `shoulder_left` | `injury` |
| Legs | `thigh_left`, `knee_right`, `foot_left` | `injury` |

Unknown SVG IDs fall back to a **General Assessment** pathway (`chest_pain`).

## Quick Start

### Local Development

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002
```

### Docker

```bash
docker build -t swift-triage-body-mapper .
docker run -p 8002:8002 \
  -e BODY_MAPPER_TRIAGE_ENGINE_URL=http://triage-engine:8001 \
  swift-triage-body-mapper
```

## Configuration

All settings are configurable via environment variables prefixed with `BODY_MAPPER_`:

| Variable | Default | Description |
|----------|---------|-------------|
| `BODY_MAPPER_TRIAGE_ENGINE_URL` | `http://triage-engine:8001` | Triage Engine base URL |
| `BODY_MAPPER_DEFAULT_SEX` | `male` | Default sex for session bootstrap |
| `BODY_MAPPER_DEFAULT_AGE_GROUP` | `adult` | Default age group for session bootstrap |

## Example Request

```bash
curl -X POST http://localhost:8002/map-injury \
  -H "Content-Type: application/json" \
  -d '{"body_part_id": "chest_front", "session_id": "sess-001"}'
```

**Response:**

```json
{
  "session_id": "sess-001",
  "body_part_id": "chest_front",
  "chief_complaint": "chest_pain",
  "first_question": {
    "session_id": "sess-001",
    "question": "Is the chest pain heavy, crushing, or pressure-like?",
    "expected_input": "BINARY",
    "current_branch": "Chest Pain",
    "is_final": false,
    "progress": 0.40
  }
}
```
