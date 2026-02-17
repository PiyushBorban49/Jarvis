import os
import chromadb
import uuid
import datetime
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent.parent
DB_PATH = str(BASE_DIR / "jarvis_memory")

class MemoryService:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=DB_PATH)
        # Collection for explicit facts (e.g., "I like pizza")
        self.facts = self.client.get_or_create_collection(name="jarvis_facts")
        # Collection for full conversation history (auto-indexed)
        self.conversations = self.client.get_or_create_collection(name="jarvis_conversations")

    def store_fact(self, fact, metadata=None):
        if not metadata:
            metadata = {"timestamp": str(datetime.datetime.now())}
        self.facts.add(
            documents=[fact],
            ids=[f"fact_{uuid.uuid4().hex}"],
            metadatas=[metadata]
        )

    def retrieve_facts(self, query, n=3):
        results = self.facts.query(
            query_texts=[query],
            n_results=n
        )
        return results.get("documents", [[]])[0]

    def index_interaction(self, query, response, metadata=None):
        if not metadata:
            metadata = {"timestamp": str(datetime.datetime.now())}
        
        doc = f"User: {query}\nJarvis: {response}"
        self.conversations.add(
            documents=[doc],
            ids=[f"chat_{uuid.uuid4().hex}"],
            metadatas=[metadata]
        )

    def search_history(self, query, n=5):
        results = self.conversations.query(
            query_texts=[query],
            n_results=n
        )
        return results.get("documents", [[]])[0]

# Singleton
memory_service = MemoryService()
