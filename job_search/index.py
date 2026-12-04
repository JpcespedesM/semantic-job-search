from job_search.embeddings import embed_documents
from loader import load_offers
from config import OFFERS_DIR

def main():
    offers = load_offers(OFFERS_DIR)
    embeddings = embed_documents(offers)
    for offer, embedding in zip(offers, embeddings):
        print(f"Offer: {offer}\nEmbedding: {embedding}\n")

if __name__ == "__main__":
    main()