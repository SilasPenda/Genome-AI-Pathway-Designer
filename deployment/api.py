import os
from fastapi import FastAPI, HTTPException
import uvicorn
from dotenv import load_dotenv
from src.utils import neo4j_client_connect
from deployment.schemas import PathwayRequest

load_dotenv()

app = FastAPI(title="Genome AI Pathway API")


class Neo4jHandler:
    def __init__(self):
        self.driver = neo4j_client_connect()
        self.db_name = os.getenv("DATABASE_NAME")

    def get_pathway_data(self, start, end):
        query = """
        MATCH p = shortestPath(
            (start:Compound {name: $start})-[:SUBSTRATE_OF|HAS_PRODUCT*..15]-(end:Compound {name: $end})
        )
        RETURN p
        """

        # query = """
        # MATCH (start:Compound {name: "beta-Carotene"}), (end:Compound {name: "Astaxanthin"})
        # MATCH p = shortestPath((start)-[:SUBSTRATE_OF|HAS_PRODUCT*..15]-(end))
        # WHERE ALL(n IN nodes(p) WHERE NOT n.name IN ['H2O', 'CO2', 'O2', 'H+', 'ATP'])
        # RETURN p
        # """

        result = self.driver.execute_query(
            query,
            start=start,
            end=end,
            database_=self.db_name
        )
        
        # EagerResult stores records in a list called .records
        if not result.records:
            return None
        
        # Get the first record from the list
        record = result.records[0]
        path = record['p']
        
        # Serialize the path
        nodes = [
            {"id": str(n.id), "labels": list(n.labels), "properties": dict(n)} 
            for n in path.nodes
        ]
        edges = [
            {"start": str(r.start_node.id), "end": str(r.end_node.id), "type": r.type} 
            for r in path.relationships
        ]
        
        return {"nodes": nodes, "edges": edges}

@app.post("/query-pathway")
async def query_pathway(req: PathwayRequest):
    handler = Neo4jHandler()
    data = handler.get_pathway_data(req.start, req.end)
    if not data:
        raise HTTPException(status_code=404, detail="Pathway not found")
    return data


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)