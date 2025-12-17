# app.py
"""
Smart Travel Packing Assistant — Streamlit UI
ChatGPT-like interface with fixed input at bottom and scrollable chat
Requires: agent.py with create_agent() and chat(user_input, agent_executor)
"""

import streamlit as st
import uuid
import time
import traceback
import streamlit.components.v1 as components

# =============================================================================
# IMPORT AGENT
# =============================================================================
try:
    from agent import create_agent, chat as agent_chat
except Exception as imp_err:
    create_agent = None
    agent_chat = None
    IMPORT_ERROR = imp_err
else:
    IMPORT_ERROR = None

# =============================================================================
# PAGE CONFIG
# =============================================================================
st.set_page_config(
    page_title="🧳 Smart Travel Packing Assistant",
    page_icon="🧳",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# =============================================================================
# CUSTOM CSS
# =============================================================================
st.markdown(
    """
    <style>
    .app-container { max-width: 1100px; margin: 10px auto; }

    .header { display:flex; justify-content:space-between; align-items:center; }
    .title { font-size:24px; font-weight:700; }
    .subtitle { color:#7b8794; font-size:13px; margin-top:2px; }

    #chatbox {
        border-radius: 14px;
        padding: 18px;
        background: linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.04));
        box-shadow: 0 8px 28px rgba(2,6,23,0.08);
        max-height: 68vh;
        overflow-y: auto;
    }

    .msg-user {
        margin-left:auto;
        margin-bottom:12px;
        padding:12px 14px;
        border-radius:14px;
        background: linear-gradient(180deg,#dff3ff,#e9fbff);
        color:#052a3a;
        max-width:78%;
        box-shadow: 0 6px 18px rgba(2,6,23,0.06);
        word-wrap:break-word;
    }

    .msg-assistant {
        margin-right:auto;
        margin-bottom:12px;
        padding:12px 14px;
        border-radius:14px;
        background: linear-gradient(180deg,#0f1724,#111827);
        color:#e6eef8;
        max-width:78%;
        box-shadow: 0 6px 18px rgba(2,6,23,0.14);
        word-wrap:break-word;
    }

    .meta {
        font-size:11px;
        color:#98a0a6;
        margin-top:6px;
    }

    .small-muted { color:#98a0a6; font-size:12px; }

    @media (max-width: 800px) {
        #chatbox { max-height: 60vh; padding:12px; }
        .msg-user, .msg-assistant { max-width:92%; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# =============================================================================
# AGENT INITIALIZATION (CACHED)
# =============================================================================
@st.cache_resource(show_spinner=False)
def get_agent_executor_cached():
    if create_agent is None:
        raise RuntimeError(f"agent.create_agent import failed: {IMPORT_ERROR}")
    return create_agent()

def ensure_agent_ready():
    if st.session_state.get("agent_ready") and st.session_state.get("agent_executor"):
        return st.session_state["agent_executor"]
    agent_exec = get_agent_executor_cached()
    st.session_state.agent_executor = agent_exec
    st.session_state.agent_ready = True
    return agent_exec

# =============================================================================
# SESSION STATE
# =============================================================================
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []  # {role, content, ts}

if "agent_ready" not in st.session_state:
    st.session_state.agent_ready = False

if "last_error" not in st.session_state:
    st.session_state.last_error = None

# =============================================================================
# HEADER
# =============================================================================
st.markdown('<div class="app-container">', unsafe_allow_html=True)

col_left, col_right = st.columns([4, 1])
with col_left:
    st.markdown(
        """
        <div class="header">
            <div>
                <div class="title">🧳 Smart Travel Packing Assistant</div>
                <div class="subtitle">
                    Personalized packing checklist based on destination, weather & trip type
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_right:
    st.markdown(
        f"<div class='small-muted'>Session: {st.session_state.session_id.split('-')[0]}</div>",
        unsafe_allow_html=True,
    )

st.divider()

# =============================================================================
# STATUS
# =============================================================================
if st.session_state.agent_ready:
    st.success("Assistant ready")
else:
    st.info("Initializing assistant…")

# =============================================================================
# CHAT CONTAINER
# =============================================================================
chatbox_placeholder = st.empty()

# Initialize agent on first load
if not st.session_state.agent_ready:
    try:
        with st.spinner("Warming up the travel assistant..."):
            ensure_agent_ready()
    except Exception:
        st.session_state.last_error = traceback.format_exc()
        st.error("Assistant failed to initialize.")
        chatbox_placeholder.markdown(
            "<div id='chatbox'>❌ Agent initialization failed</div>",
            unsafe_allow_html=True,
        )
        st.stop()

# =============================================================================
# RENDER CHAT
# =============================================================================
def render_chat_html(messages):
    html = ["<div id='chatbox'>"]
    for msg in messages:
        role = msg["role"]
        content = msg["content"].replace("\n", "<br>")
        ts = time.strftime("%H:%M", time.localtime(msg["ts"]))
        if role == "user":
            html.append(
                f"<div style='display:flex;justify-content:flex-end;'><div class='msg-user'>{content}<div class='meta'>You • {ts}</div></div></div>"
            )
        else:
            html.append(
                f"<div style='display:flex;justify-content:flex-start;'><div class='msg-assistant'>{content}<div class='meta'>Assistant • {ts}</div></div></div>"
            )
    html.append("</div>")
    return "\n".join(html)

chatbox_placeholder.markdown(render_chat_html(st.session_state.messages), unsafe_allow_html=True)

# =============================================================================
# INPUT AREA
# =============================================================================
with st.form("chat_form", clear_on_submit=True):
    user_input = st.text_area(
        "Your travel details:",
        height=120,
        placeholder="Example: I am traveling to Paris for 5 days in winter for leisure",
    )
    submit = st.form_submit_button("Generate Packing List 🧳")

# =============================================================================
# HANDLE MESSAGE
# =============================================================================
if submit and user_input.strip():
    user_text = user_input.strip()

    st.session_state.messages.append(
        {"role": "user", "content": user_text, "ts": time.time()}
    )

    st.session_state.messages.append(
        {"role": "assistant", "content": "✈️ Planning your packing list...", "ts": time.time()}
    )

    chatbox_placeholder.markdown(render_chat_html(st.session_state.messages), unsafe_allow_html=True)

    try:
        agent_exec = ensure_agent_ready()
        response = agent_chat(user_text, agent_exec) or "No response generated."

        for i in range(len(st.session_state.messages) - 1, -1, -1):
            if st.session_state.messages[i]["role"] == "assistant":
                st.session_state.messages[i]["content"] = response
                st.session_state.messages[i]["ts"] = time.time()
                break

    except Exception:
        tb = traceback.format_exc()
        st.session_state.last_error = tb
        st.session_state.messages[-1]["content"] = "⚠️ Something went wrong. Please try again."

    chatbox_placeholder.markdown(render_chat_html(st.session_state.messages), unsafe_allow_html=True)

    components.html(
        """
        <script>
        const cb = document.getElementById('chatbox');
        if (cb) cb.scrollTop = cb.scrollHeight;
        </script>
        """,
        height=0,
    )

# =============================================================================
# FOOTER
# =============================================================================
st.markdown("</div>", unsafe_allow_html=True)
st.markdown(
    "<div style='text-align:center;color:#98a0a6;font-size:12px;margin-top:8px;'>"
    "Built with LangChain + Groq • Smart Travel Packing Assistant"
    "</div>",
    unsafe_allow_html=True,
)
