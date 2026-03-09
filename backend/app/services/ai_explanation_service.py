"""
AI Explanation Service

Generates natural language explanations for scenario results using a small LLM.
Supports multiple backends: Ollama (local), OpenAI, or Anthropic.
"""

import logging
import os
from typing import Dict, List, Optional
import httpx

logger = logging.getLogger(__name__)


class AIExplanationService:
    """Service to generate AI explanations for scenario results"""
    
    def __init__(self):
        # Check which backend to use (priority: Ollama > OpenAI > fallback to template)
        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.use_ollama = self._check_ollama_available()
        self.use_openai = bool(self.openai_api_key) and not self.use_ollama
        
        if self.use_ollama:
            logger.info("Using Ollama for AI explanations")
        elif self.use_openai:
            logger.info("Using OpenAI for AI explanations")
        else:
            logger.info("Using template-based explanations (no AI backend available)")
    
    def _check_ollama_available(self) -> bool:
        """Check if Ollama is available"""
        try:
            response = httpx.get(f"{self.ollama_url}/api/tags", timeout=2.0)
            return response.status_code == 200
        except:
            return False
    
    async def generate_explanation(
        self,
        total_income: float,
        water_sustainability_score: float,
        water_consumption: float,
        water_budget: float,
        livelihood_impacts: Dict[str, float],
        crop_list: List[str],
        village_name: str = "your village"
    ) -> str:
        """
        Generate a natural language explanation of scenario results
        
        Args:
            total_income: Total projected income in lakhs
            water_sustainability_score: Water sustainability score (0-1)
            water_consumption: Water consumption in ML
            water_budget: Water budget in ML
            livelihood_impacts: Dict of income changes by farmer category
            crop_list: List of crops in the scenario
            village_name: Name of the village
        
        Returns:
            Natural language explanation
        """
        # Prepare context for the AI
        context = self._prepare_context(
            total_income=total_income,
            water_sustainability_score=water_sustainability_score,
            water_consumption=water_consumption,
            water_budget=water_budget,
            livelihood_impacts=livelihood_impacts,
            crop_list=crop_list,
            village_name=village_name
        )
        
        # Generate explanation using available backend
        if self.use_ollama:
            return await self._generate_with_ollama(context)
        elif self.use_openai:
            return await self._generate_with_openai(context)
        else:
            return self._generate_with_template(context)
    
    def _prepare_context(
        self,
        total_income: float,
        water_sustainability_score: float,
        water_consumption: float,
        water_budget: float,
        livelihood_impacts: Dict[str, float],
        crop_list: List[str],
        village_name: str
    ) -> Dict:
        """Prepare context data for explanation generation"""
        
        # Calculate water usage percentage
        water_usage_pct = (water_consumption / water_budget * 100) if water_budget > 0 else 0
        water_remaining_pct = 100 - water_usage_pct
        
        # Categorize water status
        if water_sustainability_score > 0.9:
            water_status = "excellent"
        elif water_sustainability_score > 0.7:
            water_status = "good"
        elif water_sustainability_score > 0.5:
            water_status = "moderate"
        else:
            water_status = "concerning"
        
        # Analyze livelihood impacts
        positive_groups = []
        negative_groups = []
        neutral_groups = []
        
        group_names = {
            'marginal_farmers': 'small farmers',
            'landless_laborers': 'farm workers',
            'large_farmers': 'large farmers'
        }
        
        for category, change in livelihood_impacts.items():
            name = group_names.get(category, category)
            if change > 5:
                positive_groups.append(f"{name} (+{change:.0f}%)")
            elif change < -5:
                negative_groups.append(f"{name} ({change:.0f}%)")
            else:
                neutral_groups.append(name)
        
        return {
            "village_name": village_name,
            "total_income": total_income,
            "crops": ", ".join(crop_list),
            "water_status": water_status,
            "water_usage_pct": round(water_usage_pct, 1),
            "water_remaining_pct": round(water_remaining_pct, 1),
            "water_sustainability_score": round(water_sustainability_score * 100, 1),
            "positive_groups": positive_groups,
            "negative_groups": negative_groups,
            "neutral_groups": neutral_groups,
            "is_over_budget": water_usage_pct > 100
        }
    
    async def _generate_with_ollama(self, context: Dict) -> str:
        """Generate explanation using Ollama"""
        
        system_prompt = """You are a helpful agricultural advisor explaining farming scenarios to village farmers in India. 
Your explanations should be:
- Simple and easy to understand (avoid technical jargon)
- Encouraging and supportive
- Focused on practical outcomes (income, water, livelihoods)
- Brief (2-3 sentences maximum)
- Use Indian Rupees (₹) and local terms"""
        
        user_prompt = f"""Explain this farming plan for {context['village_name']}:

Income: ₹{context['total_income']:.1f} lakhs total
Crops: {context['crops']}
Water usage: {context['water_usage_pct']:.0f}% of available water ({context['water_status']})
Impact on farmers:
- Positive: {', '.join(context['positive_groups']) if context['positive_groups'] else 'None'}
- Negative: {', '.join(context['negative_groups']) if context['negative_groups'] else 'None'}
- Neutral: {', '.join(context['neutral_groups']) if context['neutral_groups'] else 'None'}

Write a brief, encouraging explanation (2-3 sentences) for the farmers."""
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.ollama_url}/api/generate",
                    json={
                        "model": "llama3.2:3b",  # Fast, small model
                        "prompt": f"{system_prompt}\n\n{user_prompt}",
                        "stream": False,
                        "options": {
                            "temperature": 0.7,
                            "num_predict": 150  # Limit response length
                        }
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("response", "").strip()
                else:
                    logger.error(f"Ollama API error: {response.status_code}")
                    return self._generate_with_template(context)
        
        except Exception as e:
            logger.error(f"Error calling Ollama: {e}")
            return self._generate_with_template(context)
    
    async def _generate_with_openai(self, context: Dict) -> str:
        """Generate explanation using OpenAI"""
        
        system_prompt = """You are a helpful agricultural advisor explaining farming scenarios to village farmers in India. 
Your explanations should be simple, encouraging, and focused on practical outcomes. Keep it brief (2-3 sentences)."""
        
        user_prompt = f"""Explain this farming plan for {context['village_name']}:

Income: ₹{context['total_income']:.1f} lakhs
Crops: {context['crops']}
Water: Using {context['water_usage_pct']:.0f}% of available water
Farmer impacts: {', '.join(context['positive_groups']) if context['positive_groups'] else 'Similar income for all groups'}

Write a brief explanation."""
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.openai_api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "gpt-3.5-turbo",
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "max_tokens": 150,
                        "temperature": 0.7
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result["choices"][0]["message"]["content"].strip()
                else:
                    logger.error(f"OpenAI API error: {response.status_code}")
                    return self._generate_with_template(context)
        
        except Exception as e:
            logger.error(f"Error calling OpenAI: {e}")
            return self._generate_with_template(context)
    
    def _generate_with_template(self, context: Dict) -> str:
        """Generate explanation using template (fallback)"""
        
        parts = []
        
        # Income
        parts.append(f"This plan could earn ₹{context['total_income']:.1f} lakhs for {context['village_name']}.")
        
        # Water
        if context['is_over_budget']:
            over_pct = context['water_usage_pct'] - 100
            parts.append(f"⚠️ Water usage is {over_pct:.0f}% over the limit. Consider crops that need less water.")
        elif context['water_status'] == 'excellent':
            parts.append(f"Water usage is excellent - only {context['water_usage_pct']:.0f}% used, leaving plenty for the future.")
        elif context['water_status'] == 'good':
            parts.append(f"Water usage is good at {context['water_usage_pct']:.0f}%, which is sustainable.")
        else:
            parts.append(f"Water usage is {context['water_usage_pct']:.0f}%. Try to save more if possible.")
        
        # Livelihoods
        if context['positive_groups']:
            parts.append(f"This will help: {', '.join(context['positive_groups'])}.")
        elif context['negative_groups']:
            parts.append(f"⚠️ Income may decrease for: {', '.join(context['negative_groups'])}.")
        else:
            parts.append("Income will stay similar for all farmer groups.")
        
        return " ".join(parts)


# Singleton instance
_ai_explanation_service = None


def get_ai_explanation_service() -> AIExplanationService:
    """Get singleton instance of AIExplanationService"""
    global _ai_explanation_service
    if _ai_explanation_service is None:
        _ai_explanation_service = AIExplanationService()
    return _ai_explanation_service
