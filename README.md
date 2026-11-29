# SmartTask Agent

An agentic AI task planner. Give it a goal like "learn Java in 7 days" and it breaks the goal into structured, prioritized tasks, saves them, and tracks your progress through conversation.

Built with Python, Gemini tool calling, SQLite and Streamlit.

## Features

- **Agent loop with tool calling:** the Gemini model decides which tool to call, observes the result, and continues for up to 10 iterations before replying.
- **Task planning:** turns a goal into a day-by-day plan with priorities.
- **Progress tracking:** mark tasks complete through natural language ("I finished Day 5").
- **Persistent storage:** tasks are saved in SQLite, so plans survive restarts.
- **Duplicate protection:** the agent checks existing tasks before creating new ones.
- **Resilient API calls:** automatic retry when Gemini returns a temporary 503 error.
- **Two interfaces:** a command-line app and a Streamlit web UI.

## How it works

1. You enter a goal or a message.
2. The agent sends it to Gemini along with the available tools.
3. Gemini calls tools such as `create_task`, `get_tasks` and `complete_task`.
4. Each tool result is fed back to the model until it has a final answer.
5. The reply and the updated task list are shown to you.

## Tech stack

- Python 3.12
- Google Gemini via the `google-genai` SDK
- SQLite
- Streamlit
- python-dotenv

## Project structure

smarttask-agent/
├── agent.py # agent loop and Gemini integration
├── tools.py # task tools and SQLite logic
├── app.py # command-line interface
├── ui.py # Streamlit web interface
├── style.css # custom UI styling
├── .streamlit/ # Streamlit theme config
├── requirements.txt
└── .env.example


## Getting started

1. Clone the repository
```bash
git clone https://github.com/Likithanandini252005/smarttask-agent.git
cd smarttask-agent
```

2. Create and activate a virtual environment
```bash
python -m venv venv
venv\Scripts\activate
```

3. Install dependencies
```bash
pip install -r requirements.txt
```

4. Add your Gemini API key. Copy `.env.example` to `.env` and set your key:

GEMINI_API_KEY=your_key_here


## Usage

Command line:
```bash
python app.py
```

Web UI:
```bash
streamlit run ui.py
```
Then open http://localhost:8501.

Example goals to try:
- `I want to learn Java in 7 days`
- `Prepare for a SQL interview in 5 days`
- `Mark Day 1 as done`
- `What should I do next?`

## Roadmap

- Deadlines and reminders
- Task editing and deletion from the UI
- Multiple user profiles

## Author

Likitha Nandini - [GitHub](https://github.com/Likithanandini252005)
## Screenshot

![SmartTask Agent UI](screenshots/ui.png)
