import sys, uuid, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import db, services
from redis import Redis
from qdrant_client import models
from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)
status = c.get("/api/v1/status").json()
assert all(v == "opérationnel" for v in status["services"].values())
conv = c.post(
    "/api/v1/conversations", json={"method": "fixed", "title": "Test intégration"}
).json()["id"]
assert any(r["id"] == conv for r in c.get("/api/v1/conversations").json())
assert (
    c.patch(
        "/api/v1/conversations/" + conv, json={"method": "fixed", "title": "Renommé"}
    ).status_code
    == 200
)
assert c.delete("/api/v1/conversations/" + conv).status_code == 200
assert c.get("/api/v1/documents/pages/1").json()["page"] == 1
assert c.get("/api/v1/documents/pdf").status_code == 200
search=c.post('/api/v1/retrieval',json={'question':'obligations'})
assert search.status_code==(200 if any(i['method']=='fixed' and i['mode']=='baseline' and i['status']=='ready' for i in db.listing('index')) else 409)
client = services.qdrant()
name = "integration_" + uuid.uuid4().hex
try:
    client.create_collection(
        name,
        vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE),
    )
    client.upsert(
        name,
        points=[
            models.PointStruct(
                id=str(uuid.uuid4()), vector=[1.0, 0.0], payload={"part": "test"}
            )
        ],
        wait=True,
    )
    results = client.query_points(
        name,
        query=[1.0, 0.0],
        query_filter=models.Filter(
            must=[
                models.FieldCondition(key="part", match=models.MatchValue(value="test"))
            ]
        ),
    ).points
    assert len(results) == 1 and results[0].score > 0.99
finally:
    client.delete_collection(name)
assert Redis.from_url("redis://localhost:6388/0").ping()
Path("experiments/integration.json").write_text(
    json.dumps({"status": status, "checks": 10, "result": "passed"}, indent=2)
)
print("10 contrôles intégration réussis")
