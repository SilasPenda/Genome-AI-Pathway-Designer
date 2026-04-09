import gradio as gr
import requests
import os
import uuid
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
CODEBASE_URL = os.getenv("CODEBASE_URL")

# Function to query the codebase API
def process_query(query, session_id):
    try:
        payload = {"session_id": session_id, "query": query}
        response = requests.post(CODEBASE_URL, json=payload)

        if response.status_code != 200:
            return f"⚠️ API Error [{response.status_code}]: {response.text}"

        response = response.json()
        # print("response: ", result)
        return response["result"]

    except Exception as e:
        return f"⚠️ Error contacting API: {e}"

# Gradio chat interface
with gr.Blocks() as chat_app:
    gr.Markdown("## 💬 Codebase RAG Chatbot")

    query_input = gr.Textbox(
        label="Ask your question",
        placeholder="Type your question here...",
        lines=2
    )
    session_id_state = gr.State(value=str(uuid.uuid4()))
    chat_output = gr.Chatbot()
    submit_btn = gr.Button("Submit")  # Add a submit button

    # Handle each user message
    def chat_step(query, session_id, chat_history):
        response = process_query(query, session_id)
        chat_history = chat_history or []
        # Each message must be a dict with 'role' and 'content'
        chat_history.append({"role": "user", "content": query})
        chat_history.append({"role": "assistant", "content": response})
        return chat_history, ""  # return updated history and clear input box

    # Connect Enter key and submit button
    query_input.submit(chat_step, inputs=[query_input, session_id_state, chat_output], outputs=[chat_output, query_input])
    submit_btn.click(chat_step, inputs=[query_input, session_id_state, chat_output], outputs=[chat_output, query_input])
chat_app.launch(pwa=True, server_name="0.0.0.0", server_port=8501)