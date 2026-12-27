# JavaScript Guide Q&A Agent

A Python tutor that answers questions using the JavaScript async programming guide in `data/`. Use it from the command line or in a local Streamlit browser interface.

## What it does

- Reads the guide when the program starts.
- Splits the guide into sections and selects up to three that match your question.
- Sends only those sections to Gemini and shows their headings as sources.
- Remembers the last three successful question-and-answer turns during the current run.
- Offers Quiz Mode to practice the guide and get feedback on answers.
- Saves quiz results locally and recommends topics for practice.
- Includes a browser interface for Q&A, quizzes, practice, and progress.
- Tells you when the guide does not contain the answer.

The recent conversation helps the agent understand follow-up questions. Type `/clear` to reset memory. Memory is kept only while the program is running and is sent to Gemini as context with each question.

## How section search works

The agent compares words in your question with each section's heading and text. It also uses your two most recent questions to find sections for follow-ups such as `What happens if one of them fails?`. Words in the current question count more than words from earlier questions, and a matching heading counts more than a word found only in section text. The best matches are sent to Gemini, and the selected headings are printed under `Sources:`.

This simple keyword search does not understand every synonym. If it misses a relevant section, try using a term from the guide, such as `Promise`, `await`, `fetch`, or `Promise.all`.

## Quiz Mode

Type `/quiz` in the Q&A prompt. The agent selects a guide section and asks Gemini to write a question and a reference answer. After you answer, Gemini compares your response with the guide and gives feedback. The program then shows the reference answer and source heading.

Use `/skip` to get another question or `/exitquiz` to return to Q&A. Sections are shuffled and used once per round. Quiz answers are kept separate from Q&A memory. Generating and evaluating a question each makes a Gemini request.

## Learning progress

Each evaluated answer is recorded in `data/quiz_progress.json` with its topic, question, result, and local date. The file stays on your computer and is excluded from Git. Your answer text is not saved in this file.

Type `/progress` to see counts, accuracy, and results by topic. Accuracy counts only fully correct answers. Type `/practice` to quiz yourself on sections with a previous partly correct or incorrect answer, starting with the lowest accuracy. Practice results also count toward progress. If you have no results yet, start with `/quiz`.

To reset progress, delete `data/quiz_progress.json` while the app is closed.

## Run in your browser

After installing the requirements and setting `GEMINI_API_KEY` in `.env`, run the following in the VS Code terminal from the project folder.

```powershell
.\.venv\Scripts\python.exe -m streamlit run web_app.py
```

Open the local URL printed in the terminal. Use the sidebar to switch between Q&A, Quiz, Practice, and Progress. Generate a question and submit your answer to see feedback and save the result. The browser and CLI share the same local progress file. Chat history lasts for the browser session.

Press Ctrl+C in the terminal to stop the server. The interface is intended for local use. Running it on a shared server would also share the configured Gemini key and progress file.

## What you need

- Python 3.10 or later
- Visual Studio Code with the Microsoft Python extension
- A Gemini API key from Google AI Studio

The app uses Google's `google-genai` Python SDK and the Gemini Interactions API. It reads `GEMINI_API_KEY` from your local `.env` file.

## Set up in VS Code on Windows

1. Open this project folder in VS Code.
2. Open **Terminal → New Terminal**.
3. Create a project environment:

   ```powershell
   python -m venv .venv
   ```

4. Install the needed packages:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

5. Copy `.env.example` to a new file named `.env` if you have not done so already:

   ```powershell
   Copy-Item .env.example .env
   ```

6. Open `.env`. Set `GEMINI_API_KEY` to your key from Google AI Studio. Keep `.env` private; it is listed in `.gitignore`. If you previously entered the key under `OPENAI_API_KEY`, change that variable name to `GEMINI_API_KEY`.
7. Start the agent by pressing **F5** and choosing **Run JavaScript Guide Agent**, or run:

   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```

8. Ask a question, such as `What does Promise.all do?`, then follow up with `What happens if one of them fails?`. The answer includes a `Sources:` line. Type `/clear` to reset memory or `exit` to quit.

If `python` is not recognized in step 3, install Python and reopen VS Code. In VS Code, use **Ctrl+Shift+P → Python: Select Interpreter** and choose the interpreter inside `.venv`.

## Choose a model

The default model is `gemini-4-hydrogen`. If that model is not available for your key, set `GEMINI_MODEL` in `.env` to a model ID available in Google AI Studio.

## Project files

- `app.py` — the command-line program
- `web_app.py` — the Streamlit browser interface
- `data/javascript_async_programming_guide.md` — the agent's knowledge source
- `.env.example` — configuration template; copy it to `.env`
- `requirements.txt` — Python packages to install
- `.gitignore` — excludes the local environment and `.env` from Git

## Use VS Code's Run and Debug button

The project includes a VS Code configuration. After installing the Microsoft Python extension, open **Run and Debug** from the left sidebar and choose **Run JavaScript Guide Agent**, or press **F5**.

Official setup reference: [Gemini API getting started](https://ai.google.dev/gemini-api/docs/get-started).
