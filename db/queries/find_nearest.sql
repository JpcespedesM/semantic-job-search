SELECT id, source, content, embedding <=> %(query)s AS distance
FROM job_offers
ORDER BY embedding <=> %(query)s
LIMIT %(k)s;
