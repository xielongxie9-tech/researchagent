from pathlib import Path

from pymilvus import DataType, MilvusClient

from app.config.setting import settings


class MilvusResearchMemory:
    """长期记忆存储，优先使用 Milvus 服务，缺失时使用 Milvus Lite。"""

    def __init__(
            self,
            host: str | None = None,
            port: int | None = None,
            collection_name: str = 'research_memory',
    ):
        self.collection_name = collection_name
        self.client = self._connect(
            host or settings.milvus_host,
            port or settings.milvus_port,
        )
        self._init_collection()

    def _connect(self, host: str, port: int) -> MilvusClient:
        try:
            return MilvusClient(
                uri=f"http://{host}:{port}",
                timeout=2,
            )
        except Exception:
            db_path = Path(settings.MILVUS_LITE_PATH).expanduser()
            if not db_path.is_absolute():
                db_path = Path(__file__).resolve().parents[2] / db_path
            db_path.parent.mkdir(parents=True, exist_ok=True)
            return MilvusClient(uri=str(db_path))

    def _init_collection(self):
        if self.client.has_collection(self.collection_name):
            self.client.load_collection(self.collection_name)
            return

        schema = MilvusClient.create_schema(
            auto_id=True,
            enable_dynamic_field=False,
        )
        schema.add_field("id", DataType.INT64, is_primary=True)
        schema.add_field("vector", DataType.FLOAT_VECTOR, dim=1024)
        schema.add_field("claim", DataType.VARCHAR, max_length=1000)
        schema.add_field("evidence", DataType.VARCHAR, max_length=5000)
        schema.add_field("source_title", DataType.VARCHAR, max_length=1000)
        schema.add_field("source_type", DataType.VARCHAR, max_length=1000)
        schema.add_field("source_url", DataType.VARCHAR, max_length=5000)
        schema.add_field("confidence", DataType.FLOAT)
        schema.add_field("topic", DataType.VARCHAR, max_length=500)

        index_params = self.client.prepare_index_params()
        index_params.add_index(
            field_name="vector",
            index_type="AUTOINDEX",
            metric_type="COSINE",
            params={},
        )
        self.client.create_collection(
            collection_name=self.collection_name,
            schema=schema,
            index_params=index_params,
        )

    def insert_evidences(self, vectors: list, evidences: list):
        rows = []
        for vector, evidence in zip(vectors, evidences):
            source_title = getattr(evidence, "source_title", "")
            source_url = getattr(evidence, "source_url", "")
            if isinstance(source_title, (list, tuple)):
                source_title = "; ".join(source_title)
            if isinstance(source_url, (list, tuple)):
                source_url = "; ".join(source_url)
            rows.append({
                "vector": vector,
                "claim": evidence.claim,
                "evidence": getattr(
                    evidence,
                    "support_evidence",
                    getattr(evidence, "evidence", ""),
                ),
                "source_title": source_title or "",
                "source_type": getattr(evidence, "source_type", "web"),
                "source_url": source_url or "",
                "confidence": float(evidence.confidence),
                "topic": getattr(evidence, "topic", evidence.claim),
            })
        if rows:
            self.client.insert(
                collection_name=self.collection_name,
                data=rows,
            )

    def search(self, query_vector: list, top_n: int = 5) -> list[dict]:
        results = self.client.search(
            collection_name=self.collection_name,
            data=[query_vector],
            anns_field="vector",
            search_params={
                "metric_type": "COSINE",
                "params": {},
            },
            limit=top_n,
            output_fields=[
                "claim",
                "evidence",
                "source_title",
                "source_url",
                "source_type",
                "confidence",
                "topic",
            ],
        )
        if not results:
            return []
        return [
            {
                **hit.get("entity", {}),
                "similarity": float(hit.get("distance", 0.0)),
            }
            for hit in results[0]
        ]

    def close(self):
        self.client.close()
