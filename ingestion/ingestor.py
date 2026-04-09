import os
import sys
import torch
from tqdm import tqdm
from dotenv import load_dotenv

sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.dirname(__file__))))

from ingestion.extractor import Extractor
from src.exception import CustomException
from src.utils import neo4j_client_connect, get_embedding_model

load_dotenv()

class GraphIngestor:
    def __init__(self):
        self.extractor = Extractor()
        self.driver = neo4j_client_connect()
        self.db_name = os.getenv("DATABASE_NAME", "neo4j")
        
        self.tokenizer, self.emb_model = get_embedding_model()

    def get_esm2_embedding(self, sequence):
        """Generates a numerical vector representing the protein's structure/function."""
        if not sequence: return None
        try:
            inputs = self.tokenizer(sequence, return_tensors="pt", padding=True, truncation=True, max_length=1024)
            with torch.no_grad():
                outputs = self.emb_model(**inputs)
            # Mean pooling of the hidden states to get a single 320-dim vector
            return outputs.last_hidden_state.mean(dim=1).squeeze().tolist()
        except Exception as e:
            print(f"Embedding error: {e}")
            return None

    def fetch_uniprot_sequence(self, ec_number):
        """Helper to get a representative sequence for an EC number."""
        import requests
        try:
            url = f"https://rest.uniprot.org/uniprotkb/search?query=ec:{ec_number}&format=json&limit=1"
            r = requests.get(url)
            if r.status_code == 200:
                data = r.json()
                if data['results']:
                    return data['results'][0]['sequence']['value']
        except: pass
        return None

    def ingest(self, data):
        if not data:
            print("No data collected to ingest.")
            return

        query = """
        MERGE (r:Reaction {id: $rid})
        SET r.equation = $equation
        
        WITH r
        FOREACH (sub IN $substrates | 
            MERGE (s:Compound {id: sub.id})
            SET s.name = sub.name
            MERGE (s)-[:SUBSTRATE_OF]->(r))
            
        FOREACH (prod IN $products | 
            MERGE (p:Compound {id: prod.id})
            SET p.name = prod.name
            MERGE (r)-[:HAS_PRODUCT]->(p))
            
        WITH r
        WHERE $ec IS NOT NULL
        MERGE (e:Enzyme {ec_number: $ec})
        SET e.sequence = $seq, e.embedding = $embedding
        MERGE (r)-[:CATALYZED_BY]->(e)
        """

        try:
            for reaction in tqdm(data, desc="Ingesting to Neo4j with AI Embeddings"):
                # AI Logic: Fetch sequence and generate embedding for the enzyme
                ec = reaction.get("ec_number")
                sequence = self.fetch_uniprot_sequence(ec) if ec else None
                embedding = self.get_esm2_embedding(sequence) if sequence else None

                self.driver.execute_query(
                    query,
                    rid=reaction["reaction_id"],
                    equation=reaction.get("equation", ""),
                    substrates=reaction["substrates"],
                    products=reaction["products"],
                    ec=ec,
                    seq=sequence,
                    embedding=embedding,
                    database_=self.db_name
                )
        except Exception as e:
            raise CustomException(e, sys)

    def __call__(self, compound_name):
        print(f"Starting AI-Powered extraction for: {compound_name}")
        data = self.extractor.get_data(compound_name)
        self.ingest(data)
        print("Ingestion and AI Embedding complete.")



if __name__ == "__main__":
    product = os.getenv("PRODUCT_NAME")
    ingestor = GraphIngestor()
    ingestor(product)