SELECT id, source, content, embedding <=> %(query)s AS distance
FROM job_offers
WHERE embedding <=> %(query)s <= %(max_distance)s
ORDER BY embedding <=> %(query)s
LIMIT %(limit)s;
