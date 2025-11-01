import os
import json
import csv
import time
import warnings
from datetime import datetime
from typing import Dict, Any
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv(override=True)

# Model pricing per 1M tokens (converted to per 1K tokens)
# This is exposed as a module-level constant for testing and reuse
MODEL_PRICING = {
    "gpt-4": {
        "input": 30.0 / 1000,   # $30/1M = $0.03/1K
        "output": 60.0 / 1000    # $60/1M = $0.06/1K
    },
    "gpt-4.1-nano": {
        "input": 0.10 / 1000,   # $0.10/1M = $0.0001/1K
        "output": 0.40 / 1000   # $0.40/1M = $0.0004/1K
    }
}

class CustomerSupportAgent:
    """
    Multi-Task Text Utility AI Agent for customer support.
    Returns structured JSON responses with answer, confidence, and actions.
    """
    
    def __init__(self):
        use_openrouter = os.getenv("USE_OPEN_ROUTER", "False").upper() == "TRUE"
        if use_openrouter:
            self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"),
                                 base_url="https://openrouter.ai/api/v1")
        else:
            self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # Allow model to be configured via environment variable
        # Default to gpt-4.1-nano if OPENAI_MODEL is not set
        default_model = "gpt-4.1-nano"
        env_model = os.getenv("OPENAI_MODEL", default_model)
        
        # Validate that the model is in the allowed list
        allowed_models = list(MODEL_PRICING.keys())
        if env_model not in allowed_models:
            warnings.warn(
                f"OPENAI_MODEL='{env_model}' is not a supported model. "
                f"Allowed values are: {', '.join(allowed_models)}. "
                f"Defaulting to '{default_model}'.",
                UserWarning,
                stacklevel=2
            )
            self.model = default_model
        else:
            self.model = env_model
        
        self.metrics_file = "metrics/metrics.csv"
        self._ensure_metrics_file()
    
    def _ensure_metrics_file(self):
        """Ensure metrics.csv file exists with proper headers"""
        os.makedirs("metrics", exist_ok=True)
        if not os.path.exists(self.metrics_file):
            with open(self.metrics_file, 'w', newline='') as file:
                writer = csv.writer(file)
                writer.writerow(['timestamp', 'tokens_prompt', 'tokens_completion', 'total_tokens', 'latency_ms', 'estimated_cost_usd'])
    
    
    def _log_metrics(self, prompt_tokens: int, completion_tokens: int, latency_ms: float, estimated_cost_usd: float):
        """Log query metrics to CSV file"""
        total_tokens = prompt_tokens + completion_tokens
        timestamp = datetime.now().isoformat()
        # Format cost to avoid scientific notation in CSV (use 10 decimal places for precision)
        # Strip trailing zeros and decimal point if no fractional part, but keep at least one digit
        formatted_cost = f"{estimated_cost_usd:.10f}".rstrip('0').rstrip('.')
        if not formatted_cost or formatted_cost == '-':  # Handle edge cases like 0.0 or negative zero
            formatted_cost = '0'
        
        with open(self.metrics_file, 'a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([timestamp, prompt_tokens, completion_tokens, total_tokens, round(latency_ms), formatted_cost])
    
    def _estimate_cost(self, prompt_tokens: int, completion_tokens: int, model: str = None) -> float:
        """Estimate cost based on model pricing"""
        model = model or self.model
        
        # Default to GPT-4 pricing if model not found
        model_pricing = MODEL_PRICING.get(model, MODEL_PRICING["gpt-4"])
        # the count of tokens must be converted to per 1K tokens to estimate costs
        prompt_cost = (prompt_tokens / 1000) * model_pricing["input"]
        completion_cost = (completion_tokens / 1000) * model_pricing["output"]
        return prompt_cost + completion_cost
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the customer support agent"""
        return """
            You are a helpful customer support AI agent. For any user question, you must respond with a JSON object containing:
                1. "answer": A clear, helpful answer to the user's question
                2. "confidence": A confidence level from 0.0 to 1.0 (where 1.0 is highest confidence)
                3. "actions": An array of at least one recommended action the user should take

                The actions should be specific, actionable steps that help resolve the user's issue. Examples of actions include:
                - "Contact technical support"
                - "Check your account settings"
                - "Try clearing your browser cache"
                - "Update the application to the latest version"
                - "Verify your payment information"

                Always provide at least one action, and include additional actions if they could be helpful.
            """

    def process_query(self, user_question: str) -> Dict[str, Any]:
        """
        Process a user question and return structured JSON response with metrics logging.
        
        Args:
            user_question: The user's question or issue
            
        Returns:
            Dict containing answer, confidence, and actions
        """
        start_time = time.time()
        
        messages = [
            {"role": "system", "content": self._get_system_prompt()},
            {"role": "user", "content": user_question}
        ]
        
        try:
            # Make API call with configured model
            response = self.client.chat.completions.create(
                model=self.model,  # Use configured model instead of hardcoded "gpt-4"
                messages=messages,
                temperature=0.1,
                response_format={"type": "json_object"},
                max_tokens=500
            )
            
            # Calculate latency
            latency_ms = (time.time() - start_time) * 1000
            
            # Extract response content
            content = response.choices[0].message.content
            
            # Parse JSON response
            try:
                data = json.loads(content)
            except json.JSONDecodeError:
                # Fallback: ask the model to fix JSON
                fix_response = self.client.chat.completions.create(
                    model=self.model,  # Use same model for consistency
                    messages=[
                        {"role": "system", "content": "Fix invalid JSON. Output only valid JSON with keys: answer, confidence, actions."},
                        {"role": "user", "content": content}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0
                )
                data = json.loads(fix_response.choices[0].message.content)
            
            # Validate response structure
            if not self._validate_response(data):
                data = self._create_fallback_response(user_question)
            
            # Log metrics with correct model pricing
            prompt_tokens = response.usage.prompt_tokens
            completion_tokens = response.usage.completion_tokens
            estimated_cost = self._estimate_cost(prompt_tokens, completion_tokens, model=self.model)
            
            self._log_metrics(prompt_tokens, completion_tokens, latency_ms, estimated_cost)
            
            return data
            
        except Exception as e:
            print(f"Error processing query: {e}")
            return self._create_fallback_response(user_question)
    
    def _validate_response(self, data: Dict[str, Any]) -> bool:
        """Validate that the response has the required structure"""
        required_keys = ["answer", "confidence", "actions"]
        
        if not all(key in data for key in required_keys):
            return False
        
        if not isinstance(data["actions"], list) or len(data["actions"]) == 0:
            return False
        
        if not isinstance(data["confidence"], (int, float)) or not (0.0 <= data["confidence"] <= 1.0):
            return False
        
        return True
    
    def _create_fallback_response(self, user_question: str) -> Dict[str, Any]:
        """Create a fallback response when the main process fails"""
        return {
            "answer": f"I apologize, but I'm having trouble processing your question: '{user_question}'.\nPlease try rephrasing your question or contact our support team directly.",
            "confidence": 0.3,
            "actions": [
                "Contact customer support",
                "Try rephrasing your question",
                "Check our FAQ section"
            ]
        }


def main():
    """Main function to demonstrate the agent"""
    agent = CustomerSupportAgent()
    
    # Example queries
    test_queries = [
        "The app crashes on payment after clicking 'Pay'.",
        "How do I reset my password?",
        "I can't find my order confirmation email.",
        "The website is loading very slowly."
    ]
    
    print("Customer Support AI Agent - Testing with sample queries:")
    print("=" * 60)
    
    for query in test_queries:
        print(f"\nQuery: {query}")
        result = agent.process_query(query)
        print(f"Response: {json.dumps(result, indent=2)}")
        print("-" * 40)


if __name__ == "__main__":
    main()