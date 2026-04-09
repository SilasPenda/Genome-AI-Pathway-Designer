import os
import streamlit as st
import streamlit.components.v1 as components
from pyvis.network import Network
import requests
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(layout="wide", page_title="Genome AI Designer")

st.title("🧬 Genome AI Pathway Designer")
st.sidebar.header("Pathway Query")

start_comp = st.sidebar.text_input("Source Compound", value="beta-Carotene")
end_comp = st.sidebar.text_input("Target Compound", value="Astaxanthin")
api_url = os.getenv("API_URL")

if st.sidebar.button("Generate Pathway"):
    with st.spinner("Requesting data from API..."):
        try:
            response = requests.post(api_url, json={"start": start_comp, "end": end_comp})
            
            if response.status_code == 200:
                data = response.json()
                
                net = Network(height="600px", width="100%", bgcolor="#ffffff", font_color="black", directed=True)
                
                for node in data['nodes']:
                    label = node['labels'][0]
                    name = node['properties'].get('name', node['id'])
                    color = "#f3cc95" if label == "Compound" else "#60b4ff"
                    net.add_node(node['id'], label=name, color=color, title=f"Type: {label}")
                
                for edge in data['edges']:
                    net.add_edge(edge['start'], edge['end'], title=edge['type'])

                net.toggle_physics(True)
                net.save_graph("pathway.html")
                
                with open("pathway.html", 'r', encoding='utf-8') as f:
                    components.html(f.read(), height=650)
                st.success(f"Path visualized via API for {end_comp}")
                
            else:
                st.error(f"API Error: {response.json().get('detail', 'Unknown error')}")
        except Exception as e:
            st.error(f"Could not connect to API: {e}")

# Legend (Same as before)
st.sidebar.markdown("---")
st.sidebar.write("**Legend:**")
st.sidebar.markdown("🟠 Compound | 🔵 Reaction/Enzyme")