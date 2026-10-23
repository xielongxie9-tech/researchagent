from transformers import AutoTokenizer, AutoModelForSequenceClassification

from app.config.setting import get_settings
import torch

settings = get_settings()
class Reranker:
    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained(settings.RERANK_MODEL_NAME)
        self.model = AutoModelForSequenceClassification.from_pretrained(settings.RERANK_MODEL_NAME)
        self.device = ("cuda" if torch.cuda.is_available() else "cpu")
        self.model.to(self.device)
        self.model.eval()

    def rerank(self, query: str, candidates: list[dict], top_k: int) ->list[dict]:
        if not candidates:
            return []
        documents = [candidate.get("content", "") for candidate in candidates ]
        inputs = self.tokenizer(
            [query] * len(documents),
            documents,
            padding=True,
            truncation=True,
            max_length=settings.RERANK_MAX_LENGTH,
            return_tensors="pt",
        )
        # 将输入注入到自身的设备上
        inputs = {
            key : value.to(self.device) for key, value in inputs.items()
        }
        with torch.inference_mode():
            outputs = self.model(**inputs)
            logits = outputs.logits.view(-1)
            scores = torch.sigmoid(logits)
            reranked = []
            for index, candidate in enumerate(candidates):
                item = dict(candidate)
                item["rerank_score"] = float(scores[index].item())
                reranked.append(item)
            reranked.sort(key=lambda item: item["rerank_score"], reverse=True)
            return reranked[:top_k]
