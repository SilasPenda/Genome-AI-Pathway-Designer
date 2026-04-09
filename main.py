import requests
import re
import torch
import networkx as nx
import matplotlib.pyplot as plt
from io import StringIO
from Bio import SeqIO
from transformers import AutoTokenizer, EsmModel

class AutomatedAIDesigner:
    def __init__(self):
        # 1. Setup Graph & AI
        self.metabolism = nx.DiGraph()
        self.kegg_api = "https://rest.kegg.jp"
        
        print("Loading ESM-2 Transformer...")
        self.tokenizer = AutoTokenizer.from_pretrained("facebook/esm2_t6_8M_UR50D")
        self.model = EsmModel.from_pretrained("facebook/esm2_t6_8M_UR50D")
        print("System Ready.")

    def get_kegg_id(self, name):
        """Translates 'Astaxanthin' -> 'cpd:C08587'"""
        try:
            r = requests.get(f"{self.kegg_api}/find/compound/{name}")
            return r.text.split('\n')[0].split('\t')[0] if r.text.strip() else None
        except: return None

    def discover_pathways(self, compound_id, depth=3):
        """
        AUTOMATION: Crawls KEGG to build the knowledge base dynamically.
        It follows reactions backward from the target.
        """
        if depth == 0 or not compound_id: return
        
        # Link compound to reactions
        r = requests.get(f"{self.kegg_api}/link/reaction/{compound_id}")
        if r.status_code != 200: return
        
        rids = [line.split('\t')[1] for line in r.text.strip().split('\n') if line]
        
        for rid in rids[:5]: # Limit to top 5 reactions per node to avoid 'hairballs'
            details = requests.get(f"{self.kegg_api}/get/{rid}").text
            
            # Extract EC Numbers using Regex
            ec_match = re.search(r"ENZYME\s+([\d\.\s]+)", details)
            ec = ec_match.group(1).strip().split()[0] if ec_match else None
            
            # Extract Substrates and Products
            if "EQUATION" in details:
                eq = [l for l in details.split('\n') if "EQUATION" in l][0]
                # Find all Compound IDs (CXXXXX)
                cpds = re.findall(r"C\d{5}", eq)
                if len(cpds) >= 2:
                    # Simplified: assume first half are substrates, last half are products
                    mid = len(cpds) // 2
                    for s in cpds[:mid]:
                        for p in cpds[mid:]:
                            self.metabolism.add_edge(s, p, rid=rid, ec=ec)
                            # Recursively find where the substrates come from
                            self.discover_pathways(f"cpd:{s}", depth - 1)

    def get_esm2_embedding(self, sequence):
        """TRANSFORMER: Generates the AI fingerprint for a protein"""
        inputs = self.tokenizer(sequence, return_tensors="pt", padding=True, truncation=True, max_length=1024)
        with torch.no_grad():
            outputs = self.model(**inputs)
        return outputs.last_hidden_state.mean(dim=1).squeeze().numpy()

    def fetch_and_rank_enzymes(self, ec):
        """UniProt retrieval + Transformer Ranking"""
        if not ec or ec == "None": return None
        
        url = "https://rest.uniprot.org/uniprotkb/search"
        params = {'query': f'ec:{ec}', 'format': 'fasta', 'size': 3}
        r = requests.get(url, params=params)
        
        if r.status_code == 200 and r.text.strip():
            records = list(SeqIO.parse(StringIO(r.text), "fasta"))
            candidates = []
            for rec in records:
                seq = str(rec.seq)
                # Apply Transformer logic here
                embedding = self.get_esm2_embedding(seq)
                candidates.append({"id": rec.id, "embedding": embedding, "seq_len": len(seq)})
            
            # Return the first one as 'top choice' (could be refined with cosine similarity)
            return candidates[0]
        return None

    def design_pathway(self, start_name, target_name):
        """The Master Function"""
        start_id = self.get_kegg_id(start_name).replace("cpd:", "")
        target_id = self.get_kegg_id(target_name).replace("cpd:", "")

        print(f"Building knowledge base for {target_name}...")
        self.discover_pathways(f"cpd:{target_id}")

        print(f"Searching for optimal path...")
        try:
            path = nx.shortest_path(self.metabolism, source=start_id, target=target_id)
        except nx.NetworkXNoPath:
            return "No path found in crawled data. Try increasing depth."

        final_report = []
        for i in range(len(path)-1):
            u, v = path[i], path[i+1]
            data = self.metabolism.get_edge_data(u, v)
            print(f"  Analyzing Step {i+1}: {u} -> {v} (EC: {data['ec']})")
            
            enzyme = self.fetch_and_rank_enzymes(data['ec'])
            final_report.append({"step": f"{u}->{v}", "ec": data['ec'], "enzyme": enzyme})

        return final_report

    def visualize_result(self, path):
        """Plots the predicted pathway with real chemical names and AI-ranked enzymes"""
        G = nx.DiGraph()
        labels = {}
        
        print("Resolving chemical names for visualization...")
        for i, node in enumerate(path):
            # Fetch name from KEGG (e.g., C08587 -> Astaxanthin)
            try:
                r = requests.get(f"{self.kegg_api}/get/cpd:{node}")
                name = re.search(r"NAME\s+(.+);", r.text).group(1) if "NAME" in r.text else node
                labels[node] = name
            except:
                labels[node] = node
            
            if i < len(path) - 1:
                u, v = path[i], path[i+1]
                ec = self.metabolism.get_edge_data(u, v)['ec']
                G.add_edge(u, v, label=f"EC {ec}")

        plt.figure(figsize=(14, 6))
        pos = nx.spring_layout(G, k=0.5)
        
        # Draw Metabolites
        nx.draw_networkx_nodes(G, pos, node_color='gold', node_size=4000, alpha=0.8)
        nx.draw_networkx_labels(G, pos, labels=labels, font_size=9, font_weight='bold')
        
        # Draw Reactions
        nx.draw_networkx_edges(G, pos, width=2, edge_color='navy', arrowsize=30)
        edge_labels = nx.get_edge_attributes(G, 'label')
        nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_color='red')

        plt.title("AI-Crawl: Discovered Biosynthetic Pathway", pad=20)
        plt.axis('off')
        plt.show()

# Run it
# designer = AutomatedAIDesigner()
# result = designer.design_pathway("Glucose", "Astaxanthin")