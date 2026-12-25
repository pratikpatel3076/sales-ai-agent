import os

# Tests must never call Gemini with a real key, so replace any key from the shell or .env.
os.environ["GEMINI_API_KEY"] = "test-key"
