"""Model Manager for lazy loading and memory management."""

import logging
from typing import Dict, Optional, Any
from collections import OrderedDict
import threading

logger = logging.getLogger(__name__)


class ModelManager:
    """Manages AI model loading and unloading with LRU cache."""
    
    def __init__(self, max_models: int = 3):
        """
        Initialize model manager.
        
        Args:
            max_models: Maximum number of models to keep in memory
        """
        self.max_models = max_models
        self.models: OrderedDict[str, Any] = OrderedDict()
        self.lock = threading.Lock()
        self.model_loaders: Dict[str, callable] = {}
    
    def register_loader(self, model_name: str, loader_func: callable):
        """
        Register a model loader function.
        
        Args:
            model_name: Unique model identifier
            loader_func: Function that loads and returns the model
        """
        self.model_loaders[model_name] = loader_func
        logger.info(f"Registered loader for model: {model_name}")
    
    def get_model(self, model_name: str) -> Optional[Any]:
        """
        Get model, loading it if necessary.
        
        Args:
            model_name: Model identifier
        
        Returns:
            Loaded model or None if loading fails
        """
        with self.lock:
            # Check if model is already loaded
            if model_name in self.models:
                # Move to end (most recently used)
                self.models.move_to_end(model_name)
                logger.debug(f"Model cache hit: {model_name}")
                return self.models[model_name]
            
            # Load model
            if model_name not in self.model_loaders:
                logger.error(f"No loader registered for model: {model_name}")
                return None
            
            try:
                logger.info(f"Loading model: {model_name}")
                model = self.model_loaders[model_name]()
                
                # Check if we need to unload old models
                if len(self.models) >= self.max_models:
                    # Remove least recently used model
                    old_model_name, old_model = self.models.popitem(last=False)
                    logger.info(f"Unloaded model to free memory: {old_model_name}")
                    
                    # Clean up model if it has a cleanup method
                    if hasattr(old_model, 'cleanup'):
                        old_model.cleanup()
                
                # Add new model
                self.models[model_name] = model
                logger.info(f"Model loaded successfully: {model_name}")
                
                return model
                
            except Exception as e:
                logger.error(f"Failed to load model {model_name}: {e}")
                return None
    
    def unload_model(self, model_name: str):
        """
        Manually unload a model.
        
        Args:
            model_name: Model identifier
        """
        with self.lock:
            if model_name in self.models:
                model = self.models.pop(model_name)
                logger.info(f"Manually unloaded model: {model_name}")
                
                # Clean up model if it has a cleanup method
                if hasattr(model, 'cleanup'):
                    model.cleanup()
    
    def clear_all(self):
        """Unload all models."""
        with self.lock:
            for model_name, model in self.models.items():
                if hasattr(model, 'cleanup'):
                    model.cleanup()
            
            self.models.clear()
            logger.info("All models unloaded")
    
    def get_loaded_models(self) -> list:
        """Get list of currently loaded model names."""
        with self.lock:
            return list(self.models.keys())


# Singleton instance
_model_manager = None


def get_model_manager() -> ModelManager:
    """Get or create model manager instance."""
    global _model_manager
    if _model_manager is None:
        _model_manager = ModelManager(max_models=3)
    return _model_manager
