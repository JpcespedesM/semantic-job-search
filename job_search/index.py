from job_search.embeddings import embed_documents
from job_search.loader import load_offers
from job_search.config import OFFERS_DIR
from job_search.db import save_offers

def main():
    offers = load_offers(OFFERS_DIR)
    embeddings = embed_documents([content for _, content in offers])
    print(len(embeddings), len(embeddings[0]))
    save_offers(offers, embeddings)
    print(f"Saved {len(offers)} offers to job_offers.")

if __name__ == "__main__":
    main()