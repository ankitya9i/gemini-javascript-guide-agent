import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai


PROJECT_DIR = Path(__file__).resolve().parent
KNOWLEDGE_FILE = PROJECT_DIR / 'data' / 'javascript_async_programming_guide.md'

load_dotenv(PROJECT_DIR / '.env')

INSTRUCTIONS = (
    'You are a beginner-friendly JavaScript tutor. '
    'Keep your answer concise. '
    'Answer using only the supplied guide sections. '
    'Use the recent conversation only to understand follow-up references. '
    'If those sections do not contain enough information, say: '
    'I could not find that in the guide. Do not guess. '
    'Do not add a Sources line; the program displays the exact section headings.'
)

HEADING_PATTERN = re.compile(r'^(#{1,6})\s+(.+?)\s*$', re.MULTILINE)
MAX_RETRIEVED_SECTIONS = 3
MAX_HISTORY_TURNS = 3
MAX_CONTEXT_QUESTIONS = 2
STOP_WORDS = {
    'a', 'about', 'after', 'an', 'and', 'are', 'as', 'at', 'be', 'because',
    'can', 'could', 'did', 'do', 'does', 'explain', 'for', 'from', 'how',
    'i', 'if', 'in', 'is', 'it', 'me', 'my', 'of', 'on', 'one', 'or',
    'please', 'should', 'tell', 'that', 'the', 'their', 'them', 'they',
    'this', 'to', 'what', 'when', 'where', 'which', 'who', 'why', 'with',
    'would', 'you', 'your',
}


def split_guide_into_sections(guide: str) -> list[dict[str, str]]:
    headings = list(HEADING_PATTERN.finditer(guide))
    sections = []

    if headings and guide[:headings[0].start()].strip():
        sections.append({
            'heading': 'Introduction',
            'content': guide[:headings[0].start()].strip(),
        })

    for index, heading in enumerate(headings):
        section_end = headings[index + 1].start() if index + 1 < len(headings) else len(guide)
        content = guide[heading.end():section_end].strip()

        if content:
            sections.append({
                'heading': heading.group(2).strip(),
                'content': content,
            })

    if not sections and guide.strip():
        sections.append({'heading': 'Guide', 'content': guide.strip()})

    return sections


def tokenize(text: str) -> set[str]:
    words = re.findall(r'[a-z0-9]+', text.casefold())
    tokens = set()

    for word in words:
        if len(word) <= 1 or word in STOP_WORDS:
            continue

        tokens.add(word)

        # Treat common plurals like "errors" and "promises" as their singular form.
        if word.endswith('ies') and len(word) > 4:
            tokens.add(word[:-3] + 'y')
        elif word.endswith(('ches', 'shes', 'xes', 'zes')):
            tokens.add(word[:-2])
        elif word.endswith('s') and not word.endswith('ss') and len(word) > 3:
            tokens.add(word[:-1])

    return tokens


def retrieve_relevant_sections(
    question: str,
    sections: list[dict[str, str]],
    recent_questions: list[str] | None = None,
    limit: int = MAX_RETRIEVED_SECTIONS,
) -> list[dict[str, str]]:
    question_words = tokenize(question)
    context_words = set()
    scored_sections = []

    for previous_question in recent_questions or []:
        context_words.update(tokenize(previous_question))

    # Current words have more influence than words from earlier questions.
    context_words -= question_words

    if not question_words and not context_words:
        return []

    for position, section in enumerate(sections):
        heading_words = tokenize(section['heading'])
        content_words = tokenize(section['content'])
        section_words = heading_words | content_words
        current_matches = question_words & section_words
        context_matches = context_words & section_words

        if current_matches or context_matches:
            # Current question words outweigh older context words.
            score = (
                5 * len(current_matches)
                + len(context_matches)
                + 3 * len(question_words & heading_words)
                + len(context_words & heading_words)
            )
            scored_sections.append((score, position, section))

    scored_sections.sort(key=lambda result: (-result[0], result[1]))
    return [section for _, _, section in scored_sections[:limit]]


def answer_question(
    client,
    question: str,
    sections: list[dict[str, str]],
    history: list[dict[str, str]],
    model: str,
) -> str:
    guide_sections = '\n\n'.join(
        f"Section: {section['heading']}\n{section['content']}"
        for section in sections
    )
    recent_conversation = '\n\n'.join(
        f"User: {turn['question']}\nAssistant: {turn['answer']}"
        for turn in history
    )

    if not recent_conversation:
        recent_conversation = 'No earlier conversation.'

    interaction = client.interactions.create(
        model=model,
        system_instruction=INSTRUCTIONS,
        input=(
            f'Relevant guide sections:\n{guide_sections}'
            f'\n\nRecent conversation for context only:\n{recent_conversation}'
            f'\n\nCurrent user question:\n{question}'
        ),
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
    sections = split_guide_into_sections(guide)
    model = os.getenv('GEMINI_MODEL', 'gemini-4-hydrogen')
    client = genai.Client()

    print('JavaScript Guide Q&A Agent (Gemini)')
    print('Ask a question about the guide. Type exit to quit.')
    print('The agent searches the guide and shows the section headings it used.')
    print(f'It remembers the last {MAX_HISTORY_TURNS} question-and-answer turns. Type /clear to reset memory.')

    history = []

    while True:
        question = input('\nYou: ').strip()

        if question.lower() in {'exit', 'quit', 'q'}:
            print('Goodbye!')
            break

        if question.lower() == '/clear':
            history.clear()
            print('Conversation memory cleared.')
            continue

        if not question:
            continue

        recent_questions = [
            turn['question']
            for turn in history[-MAX_CONTEXT_QUESTIONS:]
        ]
        matching_sections = retrieve_relevant_sections(
            question,
            sections,
            recent_questions=recent_questions,
        )

        if not matching_sections:
            print('\nAgent: I could not find a matching section in the guide.')
            print('Try using a guide term such as Promise, await, fetch, or Promise.all.')
            continue

        try:
            answer = answer_question(
                client,
                question,
                matching_sections,
                history[-MAX_HISTORY_TURNS:],
                model,
            )
            source_headings = ', '.join(section['heading'] for section in matching_sections)
            print(f'\nAgent: {answer}')
            print(f'Sources: {source_headings}')
            history.append({'question': question, 'answer': answer})
            history = history[-MAX_HISTORY_TURNS:]
        except Exception as error:
            print('\nThe request failed. Check your internet connection, .env settings, model name, and Gemini API access.')
            print(f'Details: {error}')


if __name__ == '__main__':
    main()
