"""
Centralized data store for deterministic values and AI-generated summaries.
This acts as the shared memory between agents.
"""
import json
import os
from typing import Dict, Any

class DataStore:
    """Thread-safe data store for agent communication"""
    
    def __init__(self, storage_path="output/data_store.json"):
        self.storage_path = storage_path
        self.data = {
            "deterministic_values": {},
            "ai_summaries": {},
            "metadata": {}
        }
        self._ensure_output_dir()
    
    def _ensure_output_dir(self):
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
    
    def store_deterministic_values(self, file_name: str, values: Dict[str, str]):
        """Store extracted deterministic values"""
        self.data["deterministic_values"][file_name] = values
        self._save()
    
    def store_ai_summary(self, file_name: str, summary_type: str, content: str):
        """Store AI-generated summaries"""
        if file_name not in self.data["ai_summaries"]:
            self.data["ai_summaries"][file_name] = {}
        self.data["ai_summaries"][file_name][summary_type] = content
        self._save()
    
    def get_deterministic_values(self, file_name: str) -> Dict[str, str]:
        """Retrieve stored deterministic values"""
        return self.data["deterministic_values"].get(file_name, {})
    
    def get_ai_summaries(self, file_name: str) -> Dict[str, str]:
        """Retrieve stored AI summaries"""
        return self.data["ai_summaries"].get(file_name, {})
    
    def get_all_mappings(self, file_name: str) -> Dict[str, str]:
        """Get combined deterministic values and AI summaries"""
        mappings = {}
        mappings.update(self.get_deterministic_values(file_name))
        mappings.update(self.get_ai_summaries(file_name))
        return mappings
    
    def _save(self):
        """Persist data to JSON file"""
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
    
    def load(self):
        """Load data from JSON file"""
        if os.path.exists(self.storage_path):
            with open(self.storage_path, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
        return self
    
    def list_files(self):
        """List all processed files"""
        return list(self.data["deterministic_values"].keys())