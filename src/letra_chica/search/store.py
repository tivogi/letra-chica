"""One Postgres for words, meaning and dates."""

import os
from datetime import date
from importlib.resources import files

import psycopg

from letra_chica.corpus.history import Version
from letra_chica.law import shelf

URL = os.environ.get("LETRA_DB", "postgresql://letra_chica:letra_chica@127.0.0.1:5437/letra_chica")

FIND = """
with rules as (
  select article, title, body, act, state, note, valid_from, valid_to, words, meaning
  from version
  where article = any(%(shelf)s) and state in ('in_force', 'disputed') and valid_from <= %(day)s and (valid_to is null or valid_to > %(day)s)
),
asked as (
  select to_tsquery('ley', nullif(%(terms)s, '')) as q
),
by_words as (
  select article, row_number() over (order by ts_rank_cd(words, q, 1) desc, article) as place
  from rules, asked where words @@ q
  order by place limit %(pool)s
),
by_meaning as (
  select article, row_number() over (order by meaning <=> %(vector)s::vector, article) as place
  from rules where meaning is not null
  order by place limit %(pool)s
)
select r.article, r.title, r.body, r.act, r.state, r.note, r.valid_from, r.valid_to,
       w.place as words_place, m.place as meaning_place,
       coalesce(%(words_weight)s / (%(k)s + w.place), 0)
         + coalesce(%(meaning_weight)s / (%(k)s + m.place), 0) as score
from rules r
left join by_words w using (article)
left join by_meaning m using (article)
where w.place is not null or m.place is not null
order by score desc, r.article
limit %(limit)s
"""


def connect() -> psycopg.Connection:
    return psycopg.connect(URL, autocommit=True)


def load(
    db: psycopg.Connection, history: dict[str, list[Version]], vectors: dict[str, list]
) -> int:
    """Loading twice leaves the same rows. A failure half way leaves the old ones."""
    rows = [
        (
            v.article, v.valid_from, v.valid_to, v.title, v.text, v.act, v.state, v.note,
            v.sha256, vector_text(vectors.get(v.sha256)),
        )
        for chain in history.values()
        for v in chain
    ]  # fmt: skip
    with db.transaction(), db.cursor() as cursor:
        cursor.execute((files("letra_chica.search") / "schema.sql").read_text("utf8"))
        cursor.execute("delete from version")
        cursor.executemany(
            "insert into version (article, valid_from, valid_to, title, body, act, state, note,"
            " sha256, meaning) values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::vector)",
            rows,
        )
    return len(rows)


def find(
    db: psycopg.Connection,
    terms: str,
    vector: list[float] | None,
    day: date,
    limit: int = 6,
    words_weight: float = 1.0,
    meaning_weight: float = 1.0,
) -> list[dict]:
    with db.cursor(row_factory=psycopg.rows.dict_row) as cursor:
        cursor.execute(
            FIND,
            {
                "day": day,
                "shelf": list(shelf()),
                "terms": terms,
                "vector": vector_text(vector),
                "limit": limit,
                "pool": 50,
                "k": 60,
                "words_weight": words_weight,
                "meaning_weight": meaning_weight if vector else 0,
            },
        )
        return cursor.fetchall()


def vector_text(vector: list[float] | None) -> str | None:
    return None if vector is None else "[" + ",".join(f"{x:.6g}" for x in vector) + "]"
