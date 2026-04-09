import os
import sys
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.dirname(__file__))))

import re
import requests
from src.exception import CustomException

class Extractor:
    def __init__(self):
        self.kegg_api = "https://rest.kegg.jp"

    def get_kegg_id(self, name):
        """Translates 'Astaxanthin' -> 'cpd:C08587'"""
        try:
            r = requests.get(f"{self.kegg_api}/find/compound/{name}")
            if r.status_code == 200 and r.text.strip():
                return r.text.split('\n')[0].split('\t')[0]
        except Exception:
            pass
        return None

    def get_compound_details(self, cpd_id):
        """Fetches the human-readable name for a compound ID"""
        try:
            # Strip 'cpd:' if present for the API call
            clean_id = cpd_id.replace("cpd:", "")
            r = requests.get(f"{self.kegg_api}/get/cpd:{clean_id}")
            if r.status_code == 200:
                match = re.search(r"NAME\s+(.+?)(?:;|$)", r.text)
                return match.group(1).strip() if match else clean_id
        except Exception:
            pass
        return cpd_id

    def get_data(self, compound_input, depth=3, visited=None):
        """
        Recursively crawls KEGG reactions. 
        compound_input can be a name ('Glucose') or an ID ('cpd:C00031').
        """
        if visited is None:
            visited = set()

        # 1. Resolve ID once
        if re.match(r"cpd:C\d{5}|C\d{5}", compound_input):
            compound_id = compound_input if compound_input.startswith("cpd:") else f"cpd:{compound_input}"
        else:
            compound_id = self.get_kegg_id(compound_input)

        if not compound_id or depth == 0 or compound_id in visited:
            return []

        visited.add(compound_id)
        data = []
        
        try:
            r = requests.get(f"{self.kegg_api}/link/reaction/{compound_id}")
            if r.status_code != 200:
                return []

            rids = [line.split('\t')[1] for line in r.text.strip().split('\n') if line]

            for rid in rids[:5]:  # Breadth limit
                details = requests.get(f"{self.kegg_api}/get/{rid}").text
                ec_match = re.search(r"ENZYME\s+([\d\.\s]+)", details)
                ec = ec_match.group(1).strip().split()[0] if ec_match else None

                if "EQUATION" in details:
                    eq_line = [l for l in details.split('\n') if "EQUATION" in l][0]
                    cpds = re.findall(r"C\d{5}", eq_line)

                    if len(cpds) >= 2:
                        # Split equation into substrates and products
                        mid = len(cpds) // 2
                        substrates = cpds[:mid]
                        products = cpds[mid:]

                        current_reaction = {
                            "reaction_id": rid,
                            "ec_number": ec,
                            "equation": eq_line.replace("EQUATION", "").strip(),
                            "substrates": [
                                {"id": s, "name": self.get_compound_details(s)} for s in substrates
                            ],
                            "products": [
                                {"id": p, "name": self.get_compound_details(p)} for p in products
                            ]
                        }
                        data.append(current_reaction)

                        # Recursive dive into substrates
                        for s_node in current_reaction["substrates"]:
                            data.extend(self.get_data(s_node["id"], depth - 1, visited))
        except Exception as e:
            print(f"Error extracting {compound_id}: {e}")

        return data