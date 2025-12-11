"""
build_index.py
Запустить один раз или после обновления items.json:
python3 build_index.py
"""

import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.neighbors import NearestNeighbors
import joblib
from config import ITEMS_FILE, INDEX_FILE, EMBEDDINGS_FILE, MODEL_NAME

def load_items(path):
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data

def build_embeddings(model_name, items):
    model = SentenceTransformer(model_name)
    texts = []
    for it in items:
        tags = " ".join(it.get("tags", []))
        text = f"{it.get('title','')}. {it.get('description','')} {tags}"
        texts.append(text)
    embeddings = model.encode(texts, show_progress_bar=True, convert_to_numpy=True)
    return embeddings, texts

def build_and_save(items_path=ITEMS_FILE, model_name=MODEL_NAME):
    print(f"Loading items from {items_path}...")
    items = load_items(items_path)
    if len(items) == 0:
        raise ValueError("items.json пуст или не найден")
    print(f"Building embeddings with model {model_name} ...")
    embeddings, texts = build_embeddings(model_name, items)
    n_neighbors = min(10, len(items))
    print("Fitting NearestNeighbors index...")
    nn = NearestNeighbors(n_neighbors=n_neighbors, metric='cosine', algorithm='auto')
    nn.fit(embeddings)
    print(f"Saving index to {INDEX_FILE} and embeddings to {EMBEDDINGS_FILE} ...")
    joblib.dump({
        "nn": nn,
        "items": items,
        "texts": texts,
        "model_name": model_name
    }, INDEX_FILE)
    np.save(EMBEDDINGS_FILE, embeddings)
    print("Index build complete.")

if __name__ == "__main__":
    build_and_save()
