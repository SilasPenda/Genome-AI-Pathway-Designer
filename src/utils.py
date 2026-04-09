import os
import re
import sys
import yaml
import torch
import platform
from dotenv import load_dotenv

from neo4j import GraphDatabase
from transformers import AutoTokenizer, EsmModel


# from langchain_qdrant import QdrantVectorStore

from src.exception import CustomException


load_dotenv()

# Get the absolute path to the root of the project
project_root = os.path.abspath(os.path.join(os.getcwd(), '..'))

# Add src to Python path
if project_root not in sys.path:
    sys.path.insert(0, project_root)

neo4j_url = os.getenv("NEO4J_URL")
neo4j_username = os.getenv("NEO4J_USERNAME")
neo4j_password = os.getenv("NEO4J_PASSWORD")

embedding_model_name = os.getenv("EMBEDDING_MODEL_NAME")


def read_yaml(file_path):
    """
    Reads a YAML file and returns the content as a Python dictionary.

    Args:
        file_path (str): Path to the YAML file.

    Returns:
        dict: Parsed YAML content.
    """

    try:
        with open(file_path, 'r') as f:
            content = yaml.safe_load(f)
        return content
    except Exception as e:
        print(f"Error reading YAML file: {e}")
        return None


def get_device():
    """
    Get the device to be used for tensor operations.
    Returns:
        device: The device to be used (CPU, CUDA, or MPS).
    """
    # if torch.backends.mps.is_available():
    #     return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"
        

def get_embedding_model(model=embedding_model_name):
    tokenizer = AutoTokenizer.from_pretrained("facebook/esm2_t6_8M_UR50D")
    model = EsmModel.from_pretrained("facebook/esm2_t6_8M_UR50D")
    return tokenizer, model


def neo4j_client_connect(username=neo4j_username, password=neo4j_password, url=neo4j_url):
    """
    Connect to a Neo4j database and return the driver instance.

    Args:
        username (str): Neo4j username.
        password (str): Neo4j password.
        url (str): Neo4j connection URL.

    Returns:
        GraphDatabase.driver: A Neo4j driver instance connected to the specified database.
    """
    try:
        driver = GraphDatabase.driver(url, auth=(username, password))
        driver.verify_connectivity()
        return driver
    except Exception as e:
        print(f"Error connecting to Neo4j: {e}")
        return None

def get_config(config_filepath: str) -> dict:
    try:
        with open(config_filepath) as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        return {}
    
def get_device():
    """
    Get the device to be used for tensor operations.
    Returns:
        torch.device: The device to be used (CPU, CUDA, or MPS).
    """

    if platform.system() == "Darwin":
        if torch.backends.mps.is_available():
            return "mps"
        
    else:
        if torch.cuda.is_available():
            return "cuda"
        else:
            return "cpu"
        

