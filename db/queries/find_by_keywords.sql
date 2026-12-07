SELECT id, source, content, ts_rank_cd(content_tsv, query) AS rank
FROM job_offers, websearch_to_tsquery('simple_unaccent', %(query)s) AS query
WHERE content_tsv @@ query
ORDER BY rank DESC, id
LIMIT %(limit)s;
