import json

import streamlit as st

from agent import run_agent
from tools import get_tasks, complete_task


# ==================================================
# PAGE SETUP
# ==================================================

st.set_page_config(
    page_title="SmartTask Agent",
    page_icon="🤖",
    layout="centered",
)

st.title("🤖 SmartTask Agent")
st.caption("Agentic AI task planning and management, powered by Gemini")


# ==================================================
# AGENT INPUT
# ==================================================

st.subheader("Talk to the agent")

user_input = st.text_input(
    "Give a goal, mark progress, or ask what to do next",
    placeholder="I want to learn Java in 7 days",
)

if st.button("Send", type="primary") and user_input.strip():

    with st.spinner("Agent is thinking..."):
        try:
            raw = run_agent(user_input.strip())
            data = json.loads(raw)
            st.session_state["last_reply"] = data.get("agent_reply", "")
            st.session_state["last_error"] = None
        except Exception as exc:
            st.session_state["last_error"] = str(exc)

    st.rerun()

if st.session_state.get("last_error"):
    st.error(f"Agent error: {st.session_state['last_error']}")

if st.session_state.get("last_reply"):
    st.info(st.session_state["last_reply"])


# ==================================================
# TASK BOARD (reads directly from the database)
# ==================================================

st.divider()
st.subheader("Your tasks")

result = get_tasks("all")
tasks = result["tasks"]

if not tasks:
    st.write("No tasks yet. Give the agent a goal above.")
else:
    done = sum(1 for t in tasks if t["status"] == "completed")
    total = len(tasks)

    col1, col2, col3 = st.columns(3)
    col1.metric("Total", total)
    col2.metric("Completed", done)
    col3.metric("Pending", total - done)

    # Group tasks by goal, keeping the order goals were created
    goals = {}
    for task in tasks:
        goal_name = (task.get("goal") or "General").strip() or "General"
        goals.setdefault(goal_name, []).append(task)

    for goal_name, goal_tasks in goals.items():
        goal_done = sum(1 for t in goal_tasks if t["status"] == "completed")
        goal_total = len(goal_tasks)

        with st.expander(
            f"🎯 {goal_name}  ({goal_done}/{goal_total} done)",
            expanded=True,
        ):
            st.progress(goal_done / goal_total)

            for task in sorted(goal_tasks, key=lambda t: (t["day"], t["id"])):
                left, right = st.columns([5, 1])

                icon = "✅" if task["status"] == "completed" else "⏳"
                priority = (task.get("priority") or "medium").capitalize()

                left.markdown(
                    f"{icon} **Day {task['day']}**: {task['title']}  \n"
                    f"<small>Priority: {priority}</small>",
                    unsafe_allow_html=True,
                )

                if task["status"] != "completed":
                    if right.button("Done", key=f"done_{task['id']}"):
                        complete_task(task["id"])
                        st.rerun()
st.markdown('<style>' + open('style.css', encoding='utf-8').read() + '</style>', unsafe_allow_html=True)
