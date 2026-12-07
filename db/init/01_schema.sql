CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS unaccent;

-- Like 'simple' (no stemming, no stop words), but accent-insensitive: "practica" matches "práctica".
CREATE TEXT SEARCH CONFIGURATION simple_unaccent (COPY = simple);
ALTER TEXT SEARCH CONFIGURATION simple_unaccent
    ALTER MAPPING FOR hword, hword_part, word WITH unaccent, simple;

CREATE TABLE IF NOT EXISTS job_offers (
    id          BIGSERIAL PRIMARY KEY,
    source      TEXT NOT NULL,
    content     TEXT NOT NULL,
    embedding   vector(768),
    content_tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple_unaccent', content)) STORED
);

CREATE INDEX IF NOT EXISTS job_offers_content_tsv_idx ON job_offers USING GIN (content_tsv);
