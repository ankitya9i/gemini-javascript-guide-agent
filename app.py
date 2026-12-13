from pathlib import Path
import os

from dotenv import load_dotenv
from google import genai


PROJECT_DIR = Path(__file__).resolve().parent
KNOWLEDGE_FILE = PROJECT_DIR / 'data' / 'javascript_async_programming_guide.md'

load_dotenv(PROJECT_DIR / '.env')

INSTRUCTIONS = (
    'You are a beginner-friendly JavaScript tutor. '
    'Answer using only the supplied guide. '
    'Cite the section heading or headings that support your answer. '
    'If the guide does not contain enough information, say: '
    'I could not find that in the guide. Do not guess.'
)


def answer_question(client, question: str, guide: str, model: str) -> str:
    interaction = client.interactions.create(
        model=model,
        system_instruction=INSTRUCTIONS,
        input=f'Knowledge guide:\n{guide}\n\nUser question:\n{question}',
    )
    return interaction.output_text.strip()


def main() -> None:
    if not KNOWLEDGE_FILE.exists():
        print(f'Knowledge file not found: {KNOWLEDGE_FILE}')
        return

    if not os.getenv('GEMINI_API_KEY'):
        print('Gemini API key not found.')
        print('Add GEMINI_API_KEY to your local .env file, then run this program again.')
        return

    guide = KNOWLEDGE_FILE.read_text(encoding='utf-8')
    model = os.getenv('GEMINI_MODEL', 'gemini-4-hydrogen')
    client = genai.Client()

    print('JavaScript Guide Q&A Agent (Gemini)')
    print('Ask a question about the guide. Type exit to quit.')

    while True:
        question = input('\nYou: ').strip()

        if question.lower() in {'exit', 'quit', 'q'}:
            print('Goodbye!')
            break

        if not question:
            continue

        try:
            answer = answer_question(client, question, guide, model)
            print(f'\nAgent: {answer}')
        except Exception as error:
            print('\nThe request failed. Check your internet connection, .env settings, model name, and Gemini API access.')
            print(f'Details: {error}')


if __name__ == '__main__':
    main()
