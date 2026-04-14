"""
Model Selection Business Logic (Refactored - Gemini Only)
Model data loading, validation, initialization for Gemini
"""

import time
import concurrent.futures
from typing import Dict, Any, List, Optional, Tuple
from frontend.web.utils.validation import validate_model_info
from frontend.web.utils.constants import PROVIDERS


class ModelManager:
    """Model Manager Business Logic - Gemini Only"""
    
    # Fixed Gemini model configuration
    GEMINI_MODEL = "gemini-2.5-flash"
    GEMINI_PROVIDER = "gemini"
    GEMINI_DISPLAY_NAME = "Gemini 2.5 Flash Preview"
    
    def __init__(self):
        """Initialize model manager"""
        self.models_cache = {}
        self.cache_timestamp = 0
        self.cache_duration = 300  # 5 minute cache
    
    def load_models_data(self) -> Dict[str, Any]:
        """Load and validate Gemini model data
        
        Returns:
            Dict: Load result
        """
        try:
            from src.utils.llm.models import list_available_models, check_ollama_connection
            
            # Only load Gemini models
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                model_future = executor.submit(list_available_models)
                ollama_future = executor.submit(check_ollama_connection)
                
                try:
                    models = model_future.result(timeout=5.0)
                    ollama_info = ollama_future.result(timeout=2.0)
                except concurrent.futures.TimeoutError:
                    models = model_future.result() if model_future.done() else []
                    ollama_info = ollama_future.result() if ollama_future.done() else {"connected": False, "count": 0}
            
            # Filter for Gemini models only
            gemini_models = [
                m for m in models 
                if m.get("provider", "").lower() == self.GEMINI_PROVIDER
            ]
            
            # If no Gemini models found via API, create default Gemini model
            if not gemini_models:
                gemini_models = [{
                    "model_name": self.GEMINI_MODEL,
                    "display_name": self.GEMINI_DISPLAY_NAME,
                    "provider": self.GEMINI_PROVIDER,
                    "api_key_available": self._check_gemini_api_key()
                }]
            
            # Check if Gemini API key is available
            api_key_available = self._check_gemini_api_key()
            if not api_key_available:
                return {
                    "success": False,
                    "error": "Gemini API key not configured",
                    "info": "Please set GOOGLE_API_KEY in your .env file",
                    "type": "error"
                }
            
            # Group models by provider (only Gemini)
            self.models_cache = {self.GEMINI_PROVIDER: gemini_models}
            self.cache_timestamp = time.time()
            
            return {
                "success": True,
                "type": "success",
                "models_by_provider": self.models_cache
            }
            
        except ImportError as e:
            return {
                "success": False,
                "error": "Model selection feature unavailable",
                "info": "Setup Required: Please install CLI dependencies",
                "type": "import_error"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Error loading Gemini models: {str(e)}",
                "type": "error"
            }
    
    def _check_gemini_api_key(self) -> bool:
        """Check if Gemini API key is configured
        
        Returns:
            bool: True if API key exists
        """
        import os
        from dotenv import load_dotenv
        load_dotenv()
        
        api_key = os.getenv("GOOGLE_API_KEY")
        return bool(api_key and api_key.strip())
    
    def get_cached_models_data(self, force_refresh: bool = False) -> Dict[str, Any]:
        """Get cached model data
        
        Args:
            force_refresh: Whether to force refresh
            
        Returns:
            Dict: Model data or load result
        """
        current_time = time.time()
        needs_refresh = (
            force_refresh or
            not self.models_cache or 
            current_time - self.cache_timestamp > self.cache_duration
        )
        
        if needs_refresh:
            return self.load_models_data()
        
        return {
            "success": True,
            "type": "cached",
            "models_by_provider": self.models_cache
        }
    
    def get_default_selection(self) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
        """Get default provider and model selection (Gemini only)
        
        Returns:
            Tuple: (default provider, default model)
        """
        # Always return Gemini
        default_provider = self.GEMINI_PROVIDER
        default_model = {
            "model_name": self.GEMINI_MODEL,
            "display_name": self.GEMINI_DISPLAY_NAME,
            "provider": self.GEMINI_PROVIDER,
            "api_key_available": self._check_gemini_api_key()
        }
        
        return default_provider, default_model
    
    def validate_model_selection(self, model_info: Dict[str, Any]) -> Dict[str, Any]:
        """Validate model selection (Gemini only)
        
        Args:
            model_info: Selected model information
            
        Returns:
            Dict: Validation result
        """
        # Validate that model is Gemini
        provider = model_info.get('provider', '').lower()
        if provider != self.GEMINI_PROVIDER:
            return {
                "valid": False,
                "errors": [f"Only Gemini models are supported. Got: {provider}"]
            }
        
        # Validate model name matches fixed Gemini model
        model_name = model_info.get('model_name', '')
        if model_name != self.GEMINI_MODEL:
            return {
                "valid": False,
                "errors": [f"Invalid Gemini model. Expected: {self.GEMINI_MODEL}, Got: {model_name}"]
            }
        
        # Validate API key
        if not self._check_gemini_api_key():
            return {
                "valid": False,
                "errors": ["GOOGLE_API_KEY not configured. Please set it in .env file"]
            }
        
        return {"valid": True, "errors": []}
    
    def prepare_model_initialization(self, model_info: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare model initialization (Gemini only)
        
        Args:
            model_info: Model information
            
        Returns:
            Dict: Initialization preparation result
        """
        # Validate model info
        validation_result = self.validate_model_selection(model_info)
        if not validation_result["valid"]:
            return {
                "ready": False,
                "errors": validation_result["errors"]
            }
        
        # Ensure all required fields exist
        required_fields = ["model_name", "provider", "display_name"]
        missing_fields = [field for field in required_fields if not model_info.get(field)]
        
        if missing_fields:
            return {
                "ready": False,
                "errors": [f"Missing required fields: {', '.join(missing_fields)}"]
            }
        
        # Auto-correct to fixed Gemini model
        corrected_model = {
            "model_name": self.GEMINI_MODEL,
            "display_name": self.GEMINI_DISPLAY_NAME,
            "provider": self.GEMINI_PROVIDER
        }
        
        return {
            "ready": True,
            "model_info": corrected_model
        }
    
    def reset_cache(self):
        """Reset model cache"""
        self.models_cache = {}
        self.cache_timestamp = 0
    
    def get_provider_models(self, provider: str) -> List[Dict[str, Any]]:
        """Get models for specific provider (Gemini only)
        
        Args:
            provider: Provider name
            
        Returns:
            List: Model list
        """
        if provider.lower() != self.GEMINI_PROVIDER:
            return []
        return self.models_cache.get(provider, [])
    
    def get_available_providers(self) -> List[str]:
        """Get list of available providers (Gemini only)
        
        Returns:
            List: Provider list
        """
        # Only return Gemini if models are loaded
        if self.models_cache:
            return [self.GEMINI_PROVIDER]
        return []
    
    def find_model_by_name(self, model_name: str, provider: str = None) -> Optional[Dict[str, Any]]:
        """Find model by name (Gemini only)
        
        Args:
            model_name: Model name to find
            provider: Provider (optional)
            
        Returns:
            Optional[Dict]: Found model information
        """
        # Only look for Gemini model
        if provider and provider.lower() != self.GEMINI_PROVIDER:
            return None
        
        if model_name == self.GEMINI_MODEL:
            return {
                "model_name": self.GEMINI_MODEL,
                "display_name": self.GEMINI_DISPLAY_NAME,
                "provider": self.GEMINI_PROVIDER,
                "api_key_available": self._check_gemini_api_key()
            }
        
        # Check in cache
        for provider_models in self.models_cache.values():
            for model in provider_models:
                if model.get("model_name") == model_name:
                    return model
        
        return None


# Global model manager instance
_model_manager = None

def get_model_manager() -> ModelManager:
    """Get model manager singleton instance
    
    Returns:
        ModelManager: Model manager instance
    """
    global _model_manager
    if _model_manager is None:
        _model_manager = ModelManager()
    return _model_manager