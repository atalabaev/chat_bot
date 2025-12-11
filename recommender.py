"""
recommender.py
Возвращает candidates (top CANDIDATE_K) с полями id,title,description,tags,type,score,year,creator,rating
"""
import joblib
from sentence_transformers import SentenceTransformer
from config import INDEX_FILE, MODEL_NAME, CANDIDATE_K
import logging

logger = logging.getLogger(__name__)

class Recommender:
    def __init__(self, index_file=INDEX_FILE, model_name=MODEL_NAME):
        self.index_file = index_file
        self._load_index()
        self.model = SentenceTransformer(model_name)

    def _load_index(self):
        data = joblib.load(self.index_file)
        self.nn = data["nn"]
        self.items = data["items"]
        self.texts = data["texts"]
        self.model_name = data.get("model_name", MODEL_NAME)
        logger.info(f"Loaded index from {self.index_file}, items={len(self.items)}")

    def recommend_candidates(self, query: str, top_k=CANDIDATE_K, filter_type: str = None, filter_tags=None):
        q_emb = self.model.encode([query], convert_to_numpy=True)
        n_neighbors = min(len(self.items), max(top_k, CANDIDATE_K))
        distances, indices = self.nn.kneighbors(q_emb, n_neighbors=n_neighbors)
        distances = distances[0]
        indices = indices[0]
        sims = 1 - distances
        candidates = []
        for idx, sim in zip(indices, sims):
            item = self.items[idx]
            c = {
                "id": item["id"],
                "title": item.get("title"),
                "description": item.get("description"),
                "tags": item.get("tags", []),
                "type": item.get("type", None),
                "year": item.get("year"),
                "creator": item.get("creator"),
                "rating": item.get("rating"),
                "score": float(sim)
            }
            candidates.append(c)
        if filter_type:
            candidates = [c for c in candidates if c.get("type") == filter_type]
        if filter_tags:
            tags_set = set([t.lower() for t in filter_tags])
            candidates = [c for c in candidates if tags_set & set([t.lower() for t in c.get("tags", [])])]
        candidates = sorted(candidates, key=lambda x: x["score"], reverse=True)
        return candidates[:top_k]

if __name__ == "__main__":
    r = Recommender()
    res = r.recommend_candidates("посоветуй фильм про космос", top_k=3)
    for e in res:
        print(e["title"], e["score"])
