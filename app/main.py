import sys
from pathlib import Path
from app.llm.ollama_client import OllamaClient  # Import the AI client

def main():
    # Ensure the user provides exactly one argument (the file path)
    if len(sys.argv) != 2:
        print("Usage: python -m app.main <file_path>")
        sys.exit(1)

    # Get the file path from the command-line arguments
    file_path = Path(sys.argv[1])

    # Check if the file exists
    if not file_path.is_file():
        print(f"Error: File not found: {file_path}")
        sys.exit(1)

    # Read the file content
    with file_path.open("r", encoding="utf-8") as file:
        code = file.read()

    # Initialize the OllamaClient
    client = OllamaClient()

    try:
        # Send the code to the AI for analysis
        findings = client.analyze_code(code)

        # Display the findings
        print("AI Code Review Findings:")
        print(findings)
    except RuntimeError as error:
        # Handle errors from the AI client
        print(f"Error: {error}")
        sys.exit(1)

if __name__ == "__main__":
    main()