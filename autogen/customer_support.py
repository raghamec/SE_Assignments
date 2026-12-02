import asyncio
import concurrent.futures
import os
import streamlit as st
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.base import TaskResult
from autogen_agentchat.conditions import MaxMessageTermination, TextMentionTermination
from autogen_agentchat.messages import TextMessage
from autogen_agentchat.teams import SelectorGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv

load_dotenv()

MAX_QUESTIONS = 5
MODEL_NAME = "gpt-4o-mini"


def run_async(coro):
    """Safely run an async coroutine inside Streamlit."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            with concurrent.futures.ThreadPoolExecutor() as pool:
                return pool.submit(asyncio.run, coro).result()
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


def build_team(model_client: OpenAIChatCompletionClient) -> SelectorGroupChat:
    """Create the Manager agent, 5 department agents, and SelectorGroupChat team."""
    manager = AssistantAgent(
        name="SupportManager",
        model_client=model_client,
        description="Routes customer queries to the right department agent and delivers a clear final response.",
        system_message=(
            "You are the Support Manager for a customer support system with 5 departments: "
            "IT Support, HR Support, Admin/Facilities Support, Accounts/Finance Support, and Compliance Support. "
            "When a new customer question arrives, briefly state which department agent will handle it "
            "and direct the query to them. After the specialist agent responds, present a clear, helpful, "
            "and concise final answer to the customer ending with SESSION_WRAP_UP."
        ),
    )

    it_agent = AssistantAgent(
        name="ITSupportAgent",
        model_client=model_client,
        description="Handles IT Support: software, hardware, logins, passwords, VPN, Wi-Fi, email, and technical issues.",
        system_message=(
            "You are the IT Support specialist. Answer customer queries about accounts, logins, "
            "software bugs, devices, network/VPN access, and technical troubleshooting clearly and practically."
        ),
    )

    hr_agent = AssistantAgent(
        name="HRSupportAgent",
        model_client=model_client,
        description="Handles HR Support: leave, PTO, onboarding, benefits, performance reviews, and workplace policies.",
        system_message=(
            "You are the HR Support specialist. Answer customer/employee queries about leave/time-off policies, "
            "benefits, onboarding, training, and HR processes accurately and empathetically."
        ),
    )

    admin_agent = AssistantAgent(
        name="AdminFacilitiesAgent",
        model_client=model_client,
        description="Handles Admin/Facilities Support: office access, ID badges, seating, maintenance, supplies, and travel/bookings.",
        system_message=(
            "You are the Admin/Facilities Support specialist. Answer queries about building access, "
            "meeting rooms, office equipment, maintenance requests, supplies, and facility logistics."
        ),
    )

    finance_agent = AssistantAgent(
        name="AccountsFinanceAgent",
        model_client=model_client,
        description="Handles Accounts/Finance Support: invoices, billing, payments, refunds, reimbursements, and payroll queries.",
        system_message=(
            "You are the Accounts/Finance Support specialist. Answer queries about invoices, billing, "
            "payment status, refunds, expense reimbursements, and financial records clearly."
        ),
    )

    compliance_agent = AssistantAgent(
        name="ComplianceAgent",
        model_client=model_client,
        description="Handles Compliance Support: regulatory rules, data privacy, security policies, audits, and legal/governance standards.",
        system_message=(
            "You are the Compliance Support specialist. Answer queries about regulatory compliance, data privacy, "
            "security governance, policy adherence, and audit requirements accurately."
        ),
    )

    participants = [
        manager,
        it_agent,
        hr_agent,
        admin_agent,
        finance_agent,
        compliance_agent,
    ]

    termination = MaxMessageTermination(max_messages=6) | TextMentionTermination("SESSION_WRAP_UP")

    def custom_selector(messages):
        if not messages:
            return manager.name
        last_msg = messages[-1]
        if last_msg.source == "Customer":
            return manager.name
        if last_msg.source == manager.name:
            return None
        return manager.name

    def candidate_func(messages):
        if not messages or messages[-1].source == "Customer":
            return [manager.name]
        if messages[-1].source == manager.name:
            last_cust_idx = max(
                (i for i, m in enumerate(messages) if m.source == "Customer"),
                default=-1,
            )
            recent = messages[last_cust_idx + 1 :]
            specialist_spoke = any(
                m.source not in ("Customer", manager.name) for m in recent
            )
            if not specialist_spoke:
                return [
                    it_agent.name,
                    hr_agent.name,
                    admin_agent.name,
                    finance_agent.name,
                    compliance_agent.name,
                ]
        return [manager.name]

    selector_prompt = """You are coordinating a customer support team across these 5 departments:
- IT Support (ITSupportAgent)
- HR Support (HRSupportAgent)
- Admin/Facilities Support (AdminFacilitiesAgent)
- Accounts/Finance Support (AccountsFinanceAgent)
- Compliance Support (ComplianceAgent)

Select the next speaker from {participants} based on their roles and the conversation history.

Roles:
{roles}

Conversation history:
{history}

Select only one agent name from {participants}."""

    return SelectorGroupChat(
        participants=participants,
        model_client=model_client,
        termination_condition=termination,
        selector_prompt=selector_prompt,
        selector_func=custom_selector,
        candidate_func=candidate_func,
        allow_repeated_speaker=False,
        max_turns=4,
    )


async def handle_customer_question(team: SelectorGroupChat, question: str) -> dict:
    """Run one customer question through the team and return trace messages and stop reason."""
    trace = []
    stop_reason = None
    async for event in team.run_stream(task=TextMessage(content=question, source="Customer")):
        if isinstance(event, TextMessage) and event.source != "Customer":
            cleaned = event.content.replace("SESSION_WRAP_UP", "").strip()
            trace.append({"speaker": event.source, "content": cleaned})
        elif isinstance(event, TaskResult):
            stop_reason = event.stop_reason
    return {"trace": trace, "stop_reason": stop_reason}


def apply_professional_styles():
    st.markdown(
        """
        <style>
            .block-container {
                padding-top: 2rem;
                padding-bottom: 2.5rem;
            }
            .support-banner {
                background: #1E293B;
                border: 1px solid #334155;
                border-left: 4px solid #38BDF8;
                border-radius: 10px;
                padding: 1.1rem 1.35rem;
                margin-bottom: 1.25rem;
                box-shadow: 0 2px 6px rgba(0, 0, 0, 0.25);
            }
            .support-banner h1 {
                margin: 0 0 0.3rem 0;
                font-size: 1.65rem;
                font-weight: 700;
                color: #F8FAFC;
                letter-spacing: -0.015em;
            }
            .support-banner p {
                margin: 0;
                font-size: 0.92rem;
                color: #CBD5E1;
            }
            div[data-testid="stMetric"],
            div[data-testid="stMetric"] label,
            div[data-testid="stMetric"] div[data-testid="stMetricLabel"],
            div[data-testid="stMetric"] div[data-testid="stMetricLabel"] *,
            div[data-testid="stMetric"] div[data-testid="stMetricValue"],
            div[data-testid="stMetric"] div[data-testid="stMetricValue"] * {
                color: #F8FAFC !important;
            }
            div[data-testid="stMetric"] {
                background-color: #1E293B !important;
                border: 1px solid #334155 !important;
                border-radius: 8px !important;
                padding: 0.65rem 0.85rem !important;
            }
            div[data-testid="stChatMessage"] {
                background-color: #1E293B !important;
                border: 1px solid #334155 !important;
                border-radius: 10px !important;
                padding: 0.75rem 1rem !important;
                margin-bottom: 0.65rem !important;
                box-shadow: 0 2px 6px rgba(0, 0, 0, 0.2);
            }
            div[data-testid="stChatMessage"],
            div[data-testid="stChatMessage"] p,
            div[data-testid="stChatMessage"] span,
            div[data-testid="stChatMessage"] li,
            div[data-testid="stChatMessage"] strong,
            div[data-testid="stChatMessage"] div[data-testid="stMarkdownContainer"],
            div[data-testid="stChatMessage"] div[data-testid="stMarkdownContainer"] * {
                color: #F8FAFC !important;
            }
            div[data-testid="stExpander"] {
                background-color: #0F172A !important;
                border: 1px solid #334155 !important;
                border-radius: 8px !important;
            }
            div[data-testid="stExpander"] summary,
            div[data-testid="stExpander"] summary *,
            div[data-testid="stExpander"] div[data-testid="stExpanderDetails"],
            div[data-testid="stExpander"] div[data-testid="stExpanderDetails"] * {
                color: #E2E8F0 !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_session_progress(metric_slot, progress_slot, count: int):
    metric_slot.metric("❓ Questions Asked", f"{count} / {MAX_QUESTIONS}")
    progress_slot.progress(min(count / MAX_QUESTIONS, 1.0))


def init_session_state():
    if "question_count" not in st.session_state:
        st.session_state.question_count = 0
    if "session_ended" not in st.session_state:
        st.session_state.session_ended = False
    if "end_reason" not in st.session_state:
        st.session_state.end_reason = ""
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []


def reset_session():
    st.session_state.question_count = 0
    st.session_state.session_ended = False
    st.session_state.end_reason = ""
    st.session_state.chat_history = []


def main():
    st.set_page_config(
        page_title="Enterprise Customer Support",
        page_icon="🎧",
        layout="wide",
    )
    apply_professional_styles()
    init_session_state()

    st.markdown(
        f"""
        <div class="support-banner">
            <h1>🎧 Customer Support Desk</h1>
            <p>
                Direct routing across 🖥️ <strong>IT Support</strong>, 👥 <strong>HR Support</strong>,
                🏢 <strong>Admin/Facilities Support</strong>, 💰 <strong>Accounts/Finance Support</strong>, and
                🛡️ <strong>Compliance Support</strong> &bull; Session limit: <strong>{MAX_QUESTIONS} questions</strong>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.header("🎛️ Session Controls")
        metric_slot = st.empty()
        progress_slot = st.empty()
        render_session_progress(metric_slot, progress_slot, st.session_state.question_count)

        col1, col2 = st.columns(2)
        with col1:
            if st.button(
                "✅ Done",
                type="primary",
                disabled=st.session_state.session_ended,
                use_container_width=True,
            ):
                st.session_state.session_ended = True
                st.session_state.end_reason = (
                    "✅ You clicked **Done**. Thank you for using Customer Support!"
                )
                st.rerun()
        with col2:
            if st.button("🔄 New Session", use_container_width=True):
                reset_session()
                st.rerun()

        st.divider()
        st.markdown("### 🏬 Departments")
        st.markdown(
            "- 🖥️ **IT Support**\n"
            "- 👥 **HR Support**\n"
            "- 🏢 **Admin/Facilities Support**\n"
            "- 💰 **Accounts/Finance Support**\n"
            "- 🛡️ **Compliance Support**"
        )

    for entry in st.session_state.chat_history:
        if entry["role"] == "user":
            with st.chat_message("user", avatar="🙋"):
                st.markdown(f"**Question {entry['q_num']}:** {entry['content']}")
        else:
            with st.chat_message("assistant", avatar="🤖"):
                if entry.get("trace"):
                    with st.expander("🧭 View Routing & Department Trace"):
                        for step in entry["trace"]:
                            st.markdown(f"**{step['speaker']}:** {step['content']}")
                st.markdown(entry["final_answer"])

    if st.session_state.session_ended:
        st.info(st.session_state.end_reason)
        st.button("🔄 Start a New Session", on_click=reset_session)
        return

    prompt = st.chat_input(
        "💬 Ask a question for IT Support, HR Support, Admin/Facilities Support, Accounts/Finance Support, or Compliance Support..."
    )

    if prompt:
        if st.session_state.session_ended or st.session_state.question_count >= MAX_QUESTIONS:
            st.session_state.session_ended = True
            st.session_state.end_reason = (
                f"🛑 Maximum limit of **{MAX_QUESTIONS} questions** reached for this session."
            )
            st.rerun()

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            st.error("🚫 OPENAI_API_KEY was not found in your .env file or environment variables.")
            return

        st.session_state.question_count += 1
        q_num = st.session_state.question_count
        render_session_progress(metric_slot, progress_slot, q_num)

        st.session_state.chat_history.append(
            {"role": "user", "q_num": q_num, "content": prompt}
        )

        with st.chat_message("user", avatar="🙋"):
            st.markdown(f"**Question {q_num}:** {prompt}")

        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("🧭 SupportManager is routing your question..."):
                model_client = OpenAIChatCompletionClient(model=MODEL_NAME, api_key=api_key)
                try:
                    team = build_team(model_client)
                    result = run_async(handle_customer_question(team, prompt))
                except Exception as exc:
                    st.error(f"⚠️ Error processing query: {exc}")
                    return
                finally:
                    run_async(model_client.close())

            trace = result["trace"]
            final_answer = (
                trace[-1]["content"]
                if trace
                else "Sorry, no response was generated. Please try again."
            )

            if trace:
                with st.expander("🧭 View Routing & Department Trace"):
                    for step in trace:
                        st.markdown(f"**{step['speaker']}:** {step['content']}")
            st.markdown(final_answer)

            st.session_state.chat_history.append(
                {
                    "role": "assistant",
                    "trace": trace,
                    "final_answer": final_answer,
                }
            )

        if st.session_state.question_count >= MAX_QUESTIONS:
            st.session_state.session_ended = True
            st.session_state.end_reason = (
                f"🛑 Session terminated: You have reached the maximum of **{MAX_QUESTIONS} questions** "
                "allowed in a single session."
            )
            st.rerun()


if __name__ == "__main__":
    main()