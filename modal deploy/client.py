import requests
import json
from typing import Dict, Any, Optional

class HarshilModelClient:
    """Client for interacting with the deployed Harshil Llama model API"""
    
    def __init__(self, api_url: str):
        """
        Initialize the client with the API URL from Modal
        
        Args:
            api_url: The URL provided by Modal after deployment
        """
        self.api_url = api_url.rstrip('/')
        self.generate_endpoint = f"{self.api_url}/generate_api"
        self.health_endpoint = f"{self.api_url}/health"
    
    def generate_response(self, prompt: str, max_new_tokens: int = 256) -> Dict[str, Any]:
        """
        Generate a response from the model
        
        Args:
            prompt: The user's question/prompt
            max_new_tokens: Maximum number of tokens to generate
            
        Returns:
            Dictionary containing the response and metadata
        """
        payload = {
            "prompt": prompt,
            "max_new_tokens": max_new_tokens
        }
        
        try:
            headers = {
                "Content-Type": "application/json"
            }
            
            response = requests.post(
                self.generate_endpoint,
                json=payload,
                headers=headers,
                timeout=120 
            )
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            return {
                "status": "error",
                "error": f"Request failed: {str(e)}",
                "response": "",
                "prompt": prompt
            }
    
    def health_check(self) -> Dict[str, Any]:
        """
        Check if the API is healthy
        
        Returns:
            Health status information
        """
        try:
            response = requests.get(self.health_endpoint, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {
                "status": "error",
                "error": f"Health check failed: {str(e)}"
            }
    
    def chat_interactive(self):
        """
        Interactive chat session with the model
        """
        print("🤖 Harshil Bot is ready! Type 'quit' to exit.")
        print("-" * 50)
        
        while True:
            try:
                user_input = input("\n👤 You: ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'bye']:
                    print("👋 Goodbye!")
                    break
                
                if not user_input:
                    print("⚠️  Please enter a question.")
                    continue
                
                print("🤖 Harshil Bot: Thinking...")
                
                result = self.generate_response(user_input)
                
                if result["status"] == "success":
                    print(f"🤖 Harshil Bot: {result['response']}")
                else:
                    print(f"❌ Error: {result['error']}")
                    
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Unexpected error: {str(e)}")

def main():
    """Example usage of the client"""
    
    api_url = "https://your-modal-app-url.modal.run"
    
    client = HarshilModelClient(api_url)
    
    # Test health check
    print("Testing health check...")
    health = client.health_check()
    print(f"Health status: {health}")
    
    if health.get("status") != "healthy":
        print("❌ API is not healthy. Please check your deployment.")
        return
    
    test_prompts = [
        "What was the biggest setback in your life? How did you cross it?",
        "How should I approach a difficult client?",
        "Give me advice for starting a digital marketing agency.",
        "What's one piece of advice for someone starting their digital marketing agency today?"
    ]
    
    print("\n" + "="*60)
    print("TESTING PROMPTS")
    print("="*60)
    
    for i, prompt in enumerate(test_prompts, 1):
        print(f"\n🔄 Test {i}/4")
        print(f"📝 Prompt: {prompt}")
        print("-" * 40)
        
        result = client.generate_response(prompt)
        
        if result["status"] == "success":
            print(f"✅ Response: {result['response']}")
        else:
            print(f"❌ Error: {result['error']}")
        
        print("-" * 40)
    
    # Start interactive chat
    print("\n" + "="*60)
    print("INTERACTIVE CHAT")
    print("="*60)
    client.chat_interactive()

if __name__ == "__main__":
    main()