import streamlit as st

from src.ai_assistant import (
    MAX_QUESTION_LENGTH,
    OUT_OF_SCOPE,
    ask_gemini,
    build_context,
    get_gemini_api_key,
    is_warehouse_question,
    rule_based_answer,
)


EXAMPLE_QUESTIONS = [
    "Which products should be reordered?",
    "Which products are risky?",
    "Were any demand spikes detected?",
    "Which are the top selling products?",
    "How does promotion affect demand?",
    "What is the product segmentation?",
]


def render(df, inv_metrics, forecast_results, anomaly_df, segments, *, simulated=False):
    st.markdown("# 🤖 AI Inventory Assistant")
    api_key = get_gemini_api_key()
    if api_key:
        st.caption("Ask Gemini about the selected warehouse dataset.")
    else:
        st.caption("Using local inventory rules. Enable Gemini with GEMINI_API_KEY in the server's .env file.")

    # ── Chat history ───────────────────────────────────────────────────────────
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # Example question buttons
    st.markdown("### 💡 Quick Questions")
    cols = st.columns(3)
    for i, q in enumerate(EXAMPLE_QUESTIONS):
        if cols[i % 3].button(q, key=f"eq_{i}"):
            st.session_state.pending_question = q

    st.markdown("---")

    # ── Chat interface ─────────────────────────────────────────────────────────
    user_input = st.chat_input(
        "Ask about inventory, demand, reorders, anomalies…", max_chars=MAX_QUESTION_LENGTH
    )

    if "pending_question" in st.session_state:
        user_input = st.session_state.pop("pending_question")

    if user_input and (user_input := user_input.strip()):
        st.session_state.chat_history.append({"role": "user", "content": user_input})

        answer = None
        if not is_warehouse_question(user_input, df["product_id"].unique()):
            answer = OUT_OF_SCOPE
        elif api_key:
            context = build_context(df, inv_metrics, forecast_results, anomaly_df, segments, user_input, simulated=simulated)
            with st.spinner("Gemini is preparing a response…"):
                answer = ask_gemini(user_input, context, api_key)
            if not answer:
                st.warning("Gemini couldn't answer this question. Using local inventory rules.")

        if not answer:
            answer = rule_based_answer(user_input, inv_metrics, anomaly_df, df, segments, forecast_results)

        st.session_state.chat_history.append({"role": "assistant", "content": answer})

    # Render chat
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if not st.session_state.chat_history:
        st.info("👆 Click a Quick Question above or type your own question below!")

    if st.session_state.chat_history:
        if st.button("🗑️ Clear Chat"):
            st.session_state.chat_history = []
            st.rerun()
