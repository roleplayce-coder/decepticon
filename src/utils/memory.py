"""
LangGraph Persistence Configuration - Gemini Only
Centralized Checkpoint and Store configuration
"""

import os
import logging
from typing import Optional
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

logger = logging.getLogger(__name__)

# Global instances
_checkpointer: Optional[InMemorySaver] = None
_store: Optional[InMemoryStore] = None


def get_checkpointer() -> InMemorySaver:
    """
    Centralized Checkpointer instance (Gemini only)
    
    Returns:
        InMemorySaver: Memory-based checkpointer
    """
    global _checkpointer
    
    if _checkpointer is None:
        _checkpointer = InMemorySaver()
        logger.info("InMemorySaver checkpointer initialized")
    
    return _checkpointer


def get_store() -> InMemoryStore:
    """
    Centralized Store instance without vector indexing (Gemini only)
    
    Returns:
        InMemoryStore: Memory-based store without embeddings
    """
    global _store
    
    if _store is None:
        # Create store without index to avoid embedding requirement
        _store = InMemoryStore()
        logger.info("InMemoryStore initialized without vector indexing (Gemini only)")
    
    return _store


def reset_persistence():
    """
    Development: Reset all persistence instances
    """
    global _checkpointer, _store
    
    _checkpointer = None
    _store = None
    logger.info("Persistence instances reset")


def get_persistence_status() -> dict:
    """
    Get current persistence status (for debugging)
    
    Returns:
        dict: Current status information
    """
    return {
        "checkpointer_initialized": _checkpointer is not None,
        "store_initialized": _store is not None,
        "checkpointer_type": type(_checkpointer).__name__ if _checkpointer else None,
        "store_type": type(_store).__name__ if _store else None,
        "embeddings_enabled": False,
        "index_enabled": False,
    }


def create_thread_config(user_id: str, conversation_id: Optional[str] = None) -> dict:
    """
    Create thread-specific configuration
    
    Args:
        user_id: User ID
        conversation_id: Conversation ID (optional)
    
    Returns:
        dict: LangGraph config dictionary
    """
    thread_id = f"user_{user_id}"
    if conversation_id:
        thread_id += f"_conv_{conversation_id}"
    
    config = {
        "configurable": {
            "thread_id": thread_id,
            "checkpoint_ns": "main"
        }
    }
    
    logger.debug(f"Created thread config: {config}")
    return config


# Helper functions for development
def create_memory_namespace(user_id: str, namespace_type: str = "memories") -> tuple:
    """
    Create memory namespace
    
    Args:
        user_id: User ID
        namespace_type: Namespace type (memories, preferences, etc.)
    
    Returns:
        tuple: LangMem namespace tuple
    """
    return (namespace_type, user_id)


def get_debug_info() -> dict:
    """
    Get debug information
    
    Returns:
        dict: Current persistence status and statistics
    """
    status = get_persistence_status()
    
    # Additional debug information
    debug_info = status.copy()
    
    if _checkpointer:
        debug_info["checkpointer_class"] = str(type(_checkpointer))
    
    if _store:
        debug_info["store_class"] = str(type(_store))
        debug_info["has_index"] = hasattr(_store, 'index')
    
    return debug_info