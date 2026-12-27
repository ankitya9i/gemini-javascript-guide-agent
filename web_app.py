import os
import random

import streamlit as st
from google import genai

from app import (
    KNOWLEDGE_FILE,
    MAX_HISTORY_TURNS,
    MAX_CONTEXT_QUESTIONS,
    answer_question,
    evaluate_quiz_answer,
    generate_quiz_question,
    load_progress,
    progress_by_topic,
    retrieve_relevant_sections,
    save_quiz_result,
    split_guide_into_sections,
    topics_for_practice,
)


st.set_page_config(page_title='JavaScript Guide Tutor', page_icon='📘')
st.title('JavaScript Guide Tutor')
st.caption('Ask questions, practice the guide, and review your progress.')

if not KNOWLEDGE_FILE.exists():
    st.error('The JavaScript guide could not be found.')
    st.stop()

sections = split_guide_into_sections(KNOWLEDGE_FILE.read_text(encoding='utf-8'))
model = os.getenv('GEMINI_MODEL', 'gemini-4-hydrogen')

if 'history' not in st.session_state:
    st.session_state.history = []
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'active_quiz' not in st.session_state:
    st.session_state.active_quiz = None
if 'quiz_number' not in st.session_state:
    st.session_state.quiz_number = 0
if 'quiz_feedback' not in st.session_state:
    st.session_state.quiz_feedback = None


def get_client():
    if not os.getenv('GEMINI_API_KEY'):
        st.error('Add GEMINI_API_KEY to your local .env file to use Gemini.')
        return None
    return genai.Client()


def reset_quiz():
    st.session_state.active_quiz = None
    st.session_state.quiz_feedback = None
    st.session_state.quiz_number += 1


mode = st.sidebar.radio('Mode', ['Q&A', 'Quiz', 'Practice', 'Progress'])
if st.session_state.get('previous_mode') != mode:
    reset_quiz()
    st.session_state.previous_mode = mode

if mode == 'Q&A':
    if st.sidebar.button('Clear conversation'):
        st.session_state.history = []
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message['role']):
            st.write(message['text'])
            if message.get('sources'):
                st.caption('Sources: ' + ', '.join(message['sources']))

    question = st.chat_input('Ask about the JavaScript guide')
    if question:
        st.session_state.messages.append({'role': 'user', 'text': question})
        with st.chat_message('user'):
            st.write(question)
        recent = [turn['question'] for turn in st.session_state.history[-MAX_CONTEXT_QUESTIONS:]]
        matches = retrieve_relevant_sections(question, sections, recent_questions=recent)
        if not matches:
            with st.chat_message('assistant'):
                st.write('I could not find a matching section in the guide.')
            st.session_state.messages.append({'role': 'assistant', 'text': 'I could not find a matching section in the guide.'})
        else:
            client = get_client()
            if client is not None:
                try:
                    with st.spinner('Finding an answer...'):
                        answer = answer_question(client, question, matches, st.session_state.history, model)
                except Exception as error:
                    st.error(f'Gemini request failed. Check your key and model settings. {error}')
                else:
                    sources = [section['heading'] for section in matches]
                    with st.chat_message('assistant'):
                        st.write(answer)
                        st.caption('Sources: ' + ', '.join(sources))
                    st.session_state.messages.append({'role': 'assistant', 'text': answer, 'sources': sources})
                    st.session_state.history.append({'question': question, 'answer': answer})
                    st.session_state.history = st.session_state.history[-MAX_HISTORY_TURNS:]

elif mode in {'Quiz', 'Practice'}:
    st.subheader(mode)
    available = sections
    if mode == 'Practice':
        try:
            weak_topics = topics_for_practice(load_progress())
        except (OSError, ValueError) as error:
            st.error(f'Could not read progress: {error}')
            st.stop()
        by_heading = {section['heading']: section for section in sections}
        available = [by_heading[topic] for topic in weak_topics if topic in by_heading]
        if not available:
            st.info('No matching weak topics yet. Answer questions in Quiz first.')
            st.stop()

    active = st.session_state.active_quiz
    if active is None:
        if st.button('Generate question'):
            client = get_client()
            if client is not None and available:
                section = available[0] if mode == 'Practice' else random.choice(available)
                if mode == 'Practice':
                    section = available[st.session_state.quiz_number % len(available)]
                try:
                    with st.spinner('Generating question...'):
                        quiz = generate_quiz_question(client, section, model)
                except Exception as error:
                    st.error(f'Could not generate a question. {error}')
                else:
                    st.session_state.active_quiz = {'section': section, 'quiz': quiz}
                    st.session_state.quiz_number += 1
                    st.rerun()
    else:
        section, quiz = active['section'], active['quiz']
        st.write(quiz['question'])
        if st.session_state.quiz_feedback is None:
            with st.form(f'quiz_answer_{st.session_state.quiz_number}'):
                answer = st.text_area('Your answer')
                submitted = st.form_submit_button('Check answer')
            if submitted and answer.strip():
                client = get_client()
                if client is not None:
                    try:
                        with st.spinner('Evaluating answer...'):
                            evaluation = evaluate_quiz_answer(client, section, quiz, answer, model)
                    except Exception as error:
                        st.error(f'Could not evaluate the answer. {error}')
                    else:
                        st.session_state.quiz_feedback = evaluation
                        try:
                            save_quiz_result(section, quiz, evaluation['result'])
                        except (OSError, ValueError) as error:
                            st.warning(f'Could not save progress: {error}')
        if st.session_state.quiz_feedback is not None:
            evaluation = st.session_state.quiz_feedback
            st.write('Result', evaluation['result'].replace('_', ' '))
            st.write(evaluation['feedback'])
            st.write('Reference answer', quiz['expected_answer'])
            st.caption('Source: ' + section['heading'])
        if st.button('Next question' if st.session_state.quiz_feedback else 'Skip question'):
            reset_quiz()
            st.rerun()

elif mode == 'Progress':
    st.subheader('Learning progress')
    try:
        records = load_progress()
    except (OSError, ValueError) as error:
        st.error(f'Could not read progress: {error}')
        st.stop()
    if not records:
        st.info('No saved results yet. Complete a quiz question first.')
    else:
        correct = sum(record['result'] == 'correct' for record in records)
        columns = st.columns(3)
        columns[0].metric('Answered', len(records))
        columns[1].metric('Correct', correct)
        columns[2].metric('Accuracy', f'{correct / len(records):.0%}')
        st.write('Partly correct', sum(record['result'] == 'partly_correct' for record in records))
        st.write('Incorrect', sum(record['result'] == 'incorrect' for record in records))
        rows = [
            {'Topic': topic, 'Answered': total, 'Correct': right, 'Accuracy (%)': round(100 * right / total, 1)}
            for topic, (total, right) in sorted(progress_by_topic(records).items())
        ]
        st.dataframe(rows, hide_index=True)
        weak_topics = topics_for_practice(records)
        if weak_topics:
            st.write('Topics to practice', ', '.join(weak_topics))
