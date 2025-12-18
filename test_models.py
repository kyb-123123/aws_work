import os
import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

models_to_test = [
    "claude-3-haiku-20240307",
    "claude-3-sonnet-20240229",
    "claude-3-5-sonnet-20240620",
    "claude-3-5-sonnet-20241022",
    "claude-3-opus-20240229",
    "claude-sonnet-3-7-20250219",
    "claude-3-7-sonnet-20250219",
    "claude-sonnet-4-20250514"
]

print("Testing available models...\n")

for model in models_to_test:
    try:
        message = client.messages.create(
            model=model,
            max_tokens=10,
            messages=[{"role": "user", "content": "Hi"}]
        )
        print(f"[OK] {model} - AVAILABLE")
    except Exception as e:
        error_msg = str(e)
        if "not_found_error" in error_msg or "404" in error_msg:
            print(f"[X] {model} - NOT AVAILABLE (404)")
        else:
            print(f"[X] {model} - ERROR: {error_msg[:50]}")
