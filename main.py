
import os
import argparse
import sys
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai import errors
from prompts import system_prompt
from call_function import available_functions, call_function

# Load environment variables
load_dotenv()

api_key = os.environ.get("GEMINI_API_KEY")
if api_key is None:
    raise RuntimeError(
        "GEMINI_API_KEY not found. Make sure it is set in your .env file."
    )

# Parse command-line arguments
parser = argparse.ArgumentParser(description="Chatbot")
parser.add_argument("user_prompt", type=str, help="User prompt")
parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
args = parser.parse_args()

# Create conversation messages
messages = [
    types.Content(
        role="user",
        parts=[types.Part(text=args.user_prompt)]
    )
]

# Create Gemini client
client = genai.Client(api_key=api_key)


if args.verbose:
    print(f"User prompt: {args.user_prompt}")

for _ in range(20):
    response = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=messages,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0,
                    tools=[available_functions],
                ),
            )
            break
        except errors.ClientError as exc:
            status_code = getattr(exc, "status_code", None)
            message = str(exc)
            if status_code == 429 or "RESOURCE_EXHAUSTED" in message:
                if args.verbose:
                    print("Rate limit hit. Retrying...")
                time.sleep(2)
                continue
            raise

    if response is None:
        print("Rate limit exceeded. Please try again later.")
        sys.exit(0)

    # Verify usage metadata exists
    if response.usage_metadata is None:
        raise RuntimeError("No usage metadata returned from Gemini API.")

    # Add candidates to the conversation history
    if not response.candidates:
        raise RuntimeError("No candidates returned from Gemini API.")
    for candidate in response.candidates:
        if candidate.content is None:
            raise RuntimeError("Candidate content is missing.")
        messages.append(candidate.content)

    # Verbose output
    if args.verbose:
        print(f"Prompt tokens: {response.usage_metadata.prompt_token_count}")
        print(f"Response tokens: {response.usage_metadata.candidates_token_count}")

    # Print function calls if present, otherwise print the model response
    function_results = []
    if getattr(response, "function_calls", None):
        for function_call in response.function_calls:
            function_call_result = call_function(function_call, verbose=args.verbose)
            if not function_call_result.parts:
                raise Exception("Function call result has empty .parts list")
            part = function_call_result.parts[0]
            if not getattr(part, "function_response", None):
                raise Exception("No function_response in .parts[0]")
            if part.function_response.response is None:
                raise Exception("No .response in function_response")
            function_results.append(part)
            if args.verbose:
                print(f"-> {part.function_response.response}")

        messages.append(
            types.Content(role="user", parts=function_results)
        )
    else:
        print(response.text)
        break
else:
    print(
        "Agent loop reached max iterations without a final response."
    )
    sys.exit(1)
