#!/usr/bin/env python3
import json
import random
import os
import argparse
from datetime import datetime

random.seed(42)

MOVIE_GENRES = [
    "sci-fi","thriller","drama","comedy","action","adventure","fantasy",
    "romance","horror","mystery","crime","noir","historical","war","animation",
    "family","musical","biopic","documentary","psychological","space","epic"
]

BOOK_GENRES = [
    "fiction","non-fiction","dystopia","fantasy","sci-fi","classic","history",
    "philosophical","mystery","thriller","romance","young-adult","self-help",
    "business","popular-science","biography","horror","adventure","poetry"
]

FIRST_NAMES = ["Алексей","Иван","Дмитрий","Сергей","Андрей","Ольга","Екатерина","Мария","Наталья","Анна",
               "Michael","James","John","David","Robert","Emily","Emma","Olivia","Liam","Noah"]
LAST_NAMES = ["Иванов","Петров","Сидоров","Кузнецов","Smirnov","Johnson","Williams","Brown","Jones","Miller",
              "Garcia","Rodriguez","Martinez","Hernandez","Lopez"]
ADJECTIVES = ["Тёмный","Светлый","Забытый","Последний","Первый","Секретный","Вечный","Скрытый","Далекий","Ближайший",
              "Звёздный","Ночной","Дневной","Красный","Синий","Таинственный","Дикий","Безмолвный"]
NOUNS = ["путь","мгновение","мир","город","одинокий","прыжок","порядок","память","судьба","предел",
         "врата","океан","машина","эксперимент","игра","страж","легенда","письмо","хроники","тропа"]

BOOK_SUBTITLES = [
    "история, изменившая всё",
    "рассказ о любви и потере",
    "руководство для начинающих",
    "очерк о будущем человечества",
    "повесть о дружбе и предательстве",
    "анализ эпохи перемен",
    "путеводитель по неизведанному"
]

MOVIE_SUBTITLES = [
    "эпическая история о выборе",
    "путешествие сквозь время",
    "битва за правду",
    "тайна, которую никто не ожидал",
    "в поисках смысла",
    "борьба за выживание"
]

def rand_name():
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"

def make_title(item_type: str):
    # Сгенерировать заголовок: сочетание прилагательного и существительного + возможно субтитр
    title = f"{random.choice(ADJECTIVES)} {random.choice(NOUNS)}"
    if random.random() < 0.35:
        if item_type == "book":
            title = f"{title}. {random.choice(BOOK_SUBTITLES).capitalize()}"
        else:
            title = f"{title}. {random.choice(MOVIE_SUBTITLES).capitalize()}"
    return title

def make_description(item_type: str, tags):
    base = []
    if item_type == "movie":
        base.append("Киноистория, сочетающая сильные эмоции и визуальные решения.")
    else:
        base.append("Книга, затрагивающая важные темы и показывающая глубокие персонажи.")
    base.append(f"Жанры: {', '.join(tags[:3])}.")
    if random.random() < 0.6:
        motif = random.choice([
            "Исследует человеческую природу и моральные дилеммы.",
            "Полна неожиданных поворотов и напряжённых сцен.",
            "Сильная эмоциональная линия и колоритные персонажи.",
            "Содержит философские размышления о будущем и памяти.",
            "Динамичный сюжет с акцентом на действия и приключения."
        ])
        base.append(motif)
    desc = " ".join(base)
    return desc
def make_tags(item_type: str):
    tags = set()
    pool = MOVIE_GENRES if item_type == "movie" else BOOK_GENRES
    k = random.choices([2,3,4], weights=[0.5,0.35,0.15])[0]
    while len(tags) < k:
        tags.add(random.choice(pool))
    return list(tags)

def make_item(item_type: str, idx: int):
    id_prefix = "m" if item_type == "movie" else "b"
    item_id = f"{id_prefix}{idx:04d}"
    title = make_title(item_type)
    tags = make_tags(item_type)
    desc = make_description(item_type, tags)
    year = random.randint(1950, datetime.now().year)
    creator = rand_name()
    rating = round(random.uniform(4.0, 9.8), 1) if item_type == "movie" else round(random.uniform(2.5, 9.6), 1)
    cover_url = f"https://example.com/covers/{item_id}.jpg"
    return {
        "id": item_id,
        "title": title,
        "description": desc,
        "tags": tags,
        "type": item_type,
        "year": year,
        "creator": creator,
        "rating": rating,
        "cover_url": cover_url
    }

def generate(count=200, movie_fraction=0.6, out_file="items.json", genres_dir="genres"):
    os.makedirs(genres_dir, exist_ok=True)
    items = []
    # количество фильмов и книг
    movies_n = int(count * movie_fraction)
    books_n = count - movies_n
    idx = 1
    for i in range(movies_n):
        items.append(make_item("movie", idx))
        idx += 1
    for i in range(books_n):
        items.append(make_item("book", idx))
        idx += 1
    random.shuffle(items)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    genre_map = {}
    for it in items:
        for g in it.get("tags", []):
            genre_map.setdefault(g, []).append(it)
    for g, lst in genre_map.items():
        safe_name = g.replace(" ", "_")
        path = os.path.join(genres_dir, f"{safe_name}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(lst, f, ensure_ascii=False, indent=2)
    print(f"Saved {len(items)} items to {out_file} and {len(genre_map)} genre files to {genres_dir}/")
    return items

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate items.json catalog")
    parser.add_argument("--count", type=int, default=200, help="Total number of items to generate (default 200)")
    parser.add_argument("--out", type=str, default="items.json", help="Output items json file")
    parser.add_argument("--genres-dir", type=str, default="genres", help="Directory to store per-genre files")
    parser.add_argument("--movie-fraction", type=float, default=0.6, help="Fraction of items that are movies (default 0.6)")
    args = parser.parse_args()
    generate(count=args.count, movie_fraction=args.movie_fraction, out_file=args.out, genres_dir=args.genres_dir)
