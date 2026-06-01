"""AI Chat Assistant — conversational media-buying advisor."""

from __future__ import annotations

import streamlit as st

from lib import get_llm, page_setup

page_setup("AI Chat Assistant", "💬")
st.markdown('<div class="hero">AI Chat Assistant</div>', unsafe_allow_html=True)

llm = get_llm()
st.caption("🟢 GPT-powered" if llm.is_live else "🟡 Offline assistant (set OPENAI_API_KEY for GPT)")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = [
        {"role": "assistant",
         "content": "Hi! Ask me how to improve CTR, lower CPC, pick a posting time, "
                    "or optimise budget for any campaign."}
    ]

context = st.text_area(
    "Optional campaign context", placeholder="e.g. Instagram video, $500, Sales, US, age 28…",
    height=68,
)

for msg in st.session_state.chat_history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask the assistant…"):
    st.session_state.chat_history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            history = [m for m in st.session_state.chat_history[:-1] if m["role"] in {"user", "assistant"}]
            answer = llm.chat(prompt, context=context, history=history)
        st.markdown(answer)
    st.session_state.chat_history.append({"role": "assistant", "content": answer})
