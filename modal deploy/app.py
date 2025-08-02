import modal
import os
from typing import Dict, Any

# Define the Modal image with all required dependencies
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install([
        "fastapi>=0.100.0",
        "uvicorn>=0.23.0",
        "torch>=2.0.0",
        "transformers>=4.36.0",
        "accelerate>=0.25.0",
        "bitsandbytes>=0.41.0",
        "peft>=0.7.0",
        "sentencepiece>=0.1.99",
        "protobuf>=3.20.0",
        "huggingface_hub>=0.19.0",
        "hf_transfer>=0.1.4",
        "datasets>=2.15.0",
        "xformers==0.0.29.post3",
        "unsloth>=0.0.19"
    ])

    .run_commands([
        "git clone https://github.com/unslothai/unsloth.git /tmp/unsloth",
        "cd /tmp/unsloth && pip install --no-deps -e ."
    ])
)

app = modal.App("harshil-llama-model")

# Model loading as a separate function
@app.function(
    image=image,
    gpu="A10G",
    secrets=[modal.Secret.from_name("huggingface-secret")],
    timeout=3600,
)
def load_model():
    """Load and return the model and tokenizer"""
    from unsloth import FastLanguageModel
    
    print("Loading model...")
    hf_token = os.environ.get("HUGGINGFACE_TOKEN")
    
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name="RishikAshili/Meta-Llama-3.1-8B-Instruct-Harshil-Latest",
        max_seq_length=2048,
        dtype=None,
        load_in_4bit=True,
        token=hf_token
    )
    
    FastLanguageModel.for_inference(model)
    print("Model loaded successfully!")
    
    return model, tokenizer

# Generation function
@app.function(
    image=image,
    gpu="A10G",
    secrets=[modal.Secret.from_name("huggingface-secret")],
    timeout=600,
)
def generate_text(prompt: str, max_new_tokens: int = 256):
    """Generate text using the loaded model"""
    import torch
    from unsloth import FastLanguageModel
    
    # Load model fresh each time (Modal handles caching)
    hf_token = os.environ.get("HUGGINGFACE_TOKEN")
    
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name="RishikAshili/Meta-Llama-3.1-8B-Instruct-Harshil-Latest",
        max_seq_length=2048,
        dtype=None,
        load_in_4bit=True,
        token=hf_token
    )
    
    FastLanguageModel.for_inference(model)
    
    try:
        # Prepare messages
        messages = [{"role": "user", "content": prompt}]
        
        # Format the chat conversation
        prompt_string = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )
        
        # Tokenize
        inputs = tokenizer(
            prompt_string,
            return_tensors="pt",
            truncation=True,
            max_length=2048
        ).to("cuda")
        
        # Generate
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                pad_token_id=tokenizer.eos_token_id,
                use_cache=True
            )
        
        # Decode response
        response = tokenizer.decode(
            outputs[0][inputs['input_ids'].shape[1]:], 
            skip_special_tokens=True
        )
        
        return {
            "response": response.strip(),
            "prompt": prompt,
            "status": "success"
        }
        
    except Exception as e:
        return {
            "response": "",
            "prompt": prompt,
            "status": "error",
            "error": str(e)
        }

# Simple HTTP endpoint using Modal's web endpoint
@app.function(image=image)
@modal.fastapi_endpoint(method="POST", label="generate")  # Updated decorator
def api_generate(prompt: str, max_new_tokens: int = 256) -> Dict[str, Any]:
    """HTTP API endpoint for text generation"""
    if not prompt:
        return {"error": "No prompt provided", "status": "error"}
    
    # Call the generation function
    result = generate_text.remote(prompt, max_new_tokens)
    return result

# Health check endpoint
@app.function(image=image)
@modal.fastapi_endpoint(method="GET", label="health")  # Updated decorator
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "Harshil Llama API"}

# Local testing
@app.local_entrypoint()
def test_local():
    """Test the model locally"""
    test_prompts = [
        "What was the biggest setback in your life? How did you cross it?",
        "How should I approach a difficult client?",
        "Give me advice for starting a digital marketing agency."
    ]
    
    for prompt in test_prompts:
        print(f"\n{'='*50}")
        print(f"Prompt: {prompt}")
        print('='*50)
        
        result = generate_text.remote(prompt)
        
        if result["status"] == "success":
            print(f"Response: {result['response']}")
        else:
            print(f"Error: {result['error']}")

if __name__ == "__main__":
    pass