import os
import json
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

from tools import create_task, get_tasks, complete_task


# ==================================================
# LOAD ENVIRONMENT
# ==================================================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY is not set in .env")


# ==================================================
# GEMINI CLIENT
# ==================================================

client = genai.Client(
    api_key=api_key,
    http_options={
        "timeout": 60000
    }
)

MODEL_NAME = "gemini-3.5-flash-lite"


# ==================================================
# TOOL DEFINITIONS
# ==================================================

create_task_tool = types.FunctionDeclaration(
    name="create_task",
    description=(
        "Create a task for a specific day in the user's plan and save it "
        "to the database. Use this tool once for each planned task."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "title": types.Schema(
                type=types.Type.STRING,
                description="The task that the user should complete."
            ),
            "priority": types.Schema(
                type=types.Type.STRING,
                description="Task priority: low, medium, or high."
            ),
            "day": types.Schema(
                type=types.Type.INTEGER,
                description="The day number for the task, from 1 to 7."
            ),
        },
        required=["title", "priority", "day"],
    ),
)

get_tasks_tool = types.FunctionDeclaration(
    name="get_tasks",
    description=(
        "Get the user's saved tasks from the database. "
        "Use this to see what already exists, what is pending, "
        "and what is completed."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "status": types.Schema(
                type=types.Type.STRING,
                description="Filter: 'pending', 'completed', or 'all'."
            ),
        },
    ),
)

complete_task_tool = types.FunctionDeclaration(
    name="complete_task",
    description=(
        "Mark a task as completed using its task id. "
        "Call get_tasks first if you do not know the id."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "task_id": types.Schema(
                type=types.Type.INTEGER,
                description="The id of the task to mark as completed."
            ),
        },
        required=["task_id"],
    ),
)


tools = types.Tool(
    function_declarations=[
        create_task_tool,
        get_tasks_tool,
        complete_task_tool,
    ]
)


# ==================================================
# SYSTEM INSTRUCTION
# ==================================================

SYSTEM_INSTRUCTION = """
You are SmartTask, an Agentic AI task planning and management assistant.
You have three tools: create_task, get_tasks, complete_task.

Rules:

1. NEW GOAL (for example "I want to learn Java in 7 days"):
   - First call get_tasks to check existing tasks.
   - Do not create duplicates of tasks that already exist. If a plan for
     the same goal already exists, do not create it again; show the
     existing plan instead.
   - Otherwise create a practical 7-day plan: exactly 7 tasks, one per
     day, day=1 through day=7, each created with the create_task tool.
   - Assign a priority: low, medium, or high.

2. USER SAYS THEY FINISHED SOMETHING:
   - Call get_tasks to find the matching task id.
   - Call complete_task with that id.

3. USER ASKS ABOUT THEIR TASKS OR WHAT TO DO NEXT:
   - Call get_tasks.
   - Summarize what is completed and pending.
   - Suggest the next pending task, lowest day number first.

After using tools, give a short, friendly summary of what you did.
Never invent task ids. Only use ids returned by get_tasks.
"""


# ==================================================
# RETRY HELPER (handles temporary Gemini errors)
# ==================================================

RETRYABLE_CODES = {429, 500, 503, 504}


def generate_with_retry(contents, max_retries=5):
    """Call Gemini, retrying with exponential backoff on temporary errors."""

    for attempt in range(max_retries):
        try:
            return client.models.generate_content(
                model=MODEL_NAME,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    tools=[tools],
                ),
            )

        except errors.APIError as exc:
            if exc.code not in RETRYABLE_CODES or attempt == max_retries - 1:
                raise

            wait = 2 ** attempt  # 1s, 2s, 4s, 8s
            print(
                f"Gemini busy ({exc.code}). Retrying in {wait}s... "
                f"(attempt {attempt + 1}/{max_retries})"
            )
            time.sleep(wait)


# ==================================================
# TOOL EXECUTION
# ==================================================

def execute_tool(name: str, args: dict, user_goal: str) -> dict:
    """Run the Python function that matches the tool Gemini asked for."""

    try:
        if name == "create_task":
            return create_task(
                title=args.get("title"),
                priority=args.get("priority", "medium"),
                day=int(args.get("day", 1)),
                goal=user_goal,
            )

        if name == "get_tasks":
            return get_tasks(status=args.get("status", "all"))

        if name == "complete_task":
            return complete_task(task_id=int(args.get("task_id")))

        return {"error": f"Unknown tool: {name}"}

    except Exception as exc:
        # Return the error to the agent so it can recover
        return {"error": str(exc)}


# ==================================================
# AGENT
# ==================================================

def run_agent(user_goal: str) -> str:

    # Conversation history
    contents = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(text=user_goal)
            ],
        )
    ]

    created_tasks = []
    completed_task_ids = []
    final_reply = ""

    # ==================================================
    # AGENTIC LOOP
    # ==================================================

    for iteration in range(10):

        print(f"\n[Agent iteration {iteration + 1}]")

        response = generate_with_retry(contents)

        model_content = response.candidates[0].content

        # Add Gemini's response to conversation history
        contents.append(model_content)

        parts = model_content.parts or []

        function_calls = [
            part.function_call
            for part in parts
            if part.function_call
        ]

        # ==================================================
        # NO FUNCTION CALL -> AGENT IS DONE
        # ==================================================

        if not function_calls:

            final_reply = "".join(
                part.text for part in parts if part.text
            )

            print("\n[Agent finished reasoning]")

            break

        # ==================================================
        # EXECUTE FUNCTION CALLS
        # ==================================================

        tool_response_parts = []

        for function_call in function_calls:

            name = function_call.name
            args = dict(function_call.args or {})

            print(f"Tool call → {name}({args})")

            result = execute_tool(name, args, user_goal)

            if name == "create_task" and "error" not in result:
                created_tasks.append(result)

            if name == "complete_task" and "error" not in result:
                completed_task_ids.append(result.get("id"))

            # Send tool result back to Gemini
            tool_response_parts.append(
                types.Part.from_function_response(
                    name=name,
                    response=result,
                )
            )

        # ==================================================
        # RETURN TOOL RESULTS TO AGENT
        # ==================================================

        contents.append(
            types.Content(
                role="user",
                parts=tool_response_parts,
            )
        )

    # ==================================================
    # FINAL RESULT
    # ==================================================

    result = {
        "goal": user_goal,
        "agent_reply": final_reply,
        "total_tasks": len(created_tasks),
        "tasks": created_tasks,
        "completed_task_ids": completed_task_ids,
    }

    return json.dumps(result, indent=2)