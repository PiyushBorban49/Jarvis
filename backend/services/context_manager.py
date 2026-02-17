"""
Context management for long conversations
"""
from typing import List, Dict
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_groq import ChatGroq
import os
from utils.logging_config import logger

class ContextManager:
    def __init__(self, max_tokens: int = 6000):
        self.max_tokens = max_tokens
        self.llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100
        )
    
    def summarize_conversation(self, messages: List[Dict]) -> str:
        """Summarize long conversation history"""
        if len(messages) <= 6:
            return ""  # No need to summarize short conversations
        
        # Convert messages to text
        conversation_text = "\n".join([
            f"{msg['role']}: {msg['content']}"
            for msg in messages
        ])
        
        # Summarize
        prompt = f"""
        Summarize the following conversation, keeping key facts, decisions, and context:
        
        {conversation_text}
        
        Provide a concise summary (max 200 words):
        """
        
        try:
            summary = self.llm.invoke(prompt).content
            logger.info("Conversation summarized")
            return summary
        except Exception as e:
            logger.error(f"Summarization error: {e}")
            return ""
    
    def manage_context_window(self, messages: List[Dict], current_query: str) -> List[Dict]:
        """
        Manage context window to stay within token limits
        
        Returns: Optimized message list
        """
        # Estimate tokens (rough: 1 token ≈ 4 characters)
        total_chars = sum(len(msg.get("content", "")) for msg in messages)
        estimated_tokens = total_chars // 4
        
        if estimated_tokens < self.max_tokens:
            return messages  # No optimization needed
        
        # Keep system message and recent messages
        system_msgs = [msg for msg in messages if msg.get("role") == "system"]
        recent_msgs = messages[-6:]  # Last 6 messages
        
        # Summarize older messages
        older_msgs = messages[len(system_msgs):-6]
        if older_msgs:
            summary = self.summarize_conversation(older_msgs)
            summary_msg = {
                "role": "system",
                "content": f"Previous conversation summary: {summary}"
            }
            return system_msgs + [summary_msg] + recent_msgs
        
        return system_msgs + recent_msgs
    
    def extract_key_entities(self, text: str) -> Dict:
        """Extract key entities from text"""
        prompt = f"""
        Extract key entities from this text:
        {text}
        
        Return JSON with: names, dates, locations, topics
        """
        
        try:
            result = self.llm.invoke(prompt).content
            import json
            return json.loads(result)
        except:
            return {}

# Singleton
context_manager = ContextManager()
