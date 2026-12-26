create extension if not exists vector;
create extension if not exists unaccent;

-- "público" and "publico" must match, and so must "alquileres" and "alquiler".
do $$ begin
  if not exists (select from pg_ts_config where cfgname = 'ley') then
    create text search configuration ley (copy = spanish);
    alter text search configuration ley
      alter mapping for hword, hword_part, word with unaccent, spanish_stem;
  end if;
end $$;

-- The unit is a version of an article, never "the article".
create table if not exists version (
  article     text not null,
  valid_from  date not null,
  valid_to    date,
  title       text not null,
  body        text not null,
  act         text not null,
  state       text not null check (state in ('in_force', 'disputed', 'repealed', 'unknown')),
  note        text not null default '',
  sha256      text not null,
  words       tsvector generated always as (
                setweight(to_tsvector('ley', title), 'A') || setweight(to_tsvector('ley', body), 'B')
              ) stored,
  meaning     vector(1024),
  primary key (article, valid_from),
  check (valid_to is null or valid_to > valid_from)
);

create index if not exists version_words on version using gin (words);

-- No index for `meaning`: with 2,700 rows an exact scan takes a few
-- milliseconds and never misses. An approximate index would only lose answers.
