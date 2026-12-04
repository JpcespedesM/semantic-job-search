from job_search.embeddings import embed_documents
from job_search.loader import load_offers
from job_search.config import OFFERS_DIR

def main():
    offers = load_offers(OFFERS_DIR)
    embeddings = embed_documents(offers)
    print(len(embeddings), len(embeddings[0]))

if __name__ == "__main__":
    main()