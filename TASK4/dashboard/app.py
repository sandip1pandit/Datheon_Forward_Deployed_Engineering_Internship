import os

import requests
import streamlit as st


# --------------------------------------------------
# Configuration
# --------------------------------------------------

def get_config(key, default):
    try:
        return st.secrets[key].rstrip("/")
    except Exception:
        return os.getenv(key, default).rstrip("/")


AI_API_URL = get_config("AI_API_URL", "http://localhost:8000")
ERP_API_URL = get_config("ERP_API_URL", "http://localhost:8001")

st.set_page_config(
    page_title="Enterprise AI Operations",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# Styling
# --------------------------------------------------

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1400px;
    }

    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        margin-bottom: 0;
    }

    .subtitle {
        color: #8b949e;
        margin-top: 5px;
        margin-bottom: 25px;
    }

    div[data-testid="stMetric"] {
        background: rgba(128, 128, 128, 0.08);
        padding: 16px;
        border-radius: 12px;
        border: 1px solid rgba(128, 128, 128, 0.15);
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# API helpers
# --------------------------------------------------

def check_service(url):
    try:
        response = requests.get(f"{url}/health", timeout=20)
        response.raise_for_status()
        return True
    except requests.RequestException:
        return False


def get_inventory():
    try:
        response = requests.get(
            f"{ERP_API_URL}/inventory",
            timeout=10,
        )
        response.raise_for_status()
        return response.json(), None
    except requests.RequestException as exc:
        return None, str(exc)


def send_message(message):
    try:
        response = requests.post(
            f"{AI_API_URL}/chat",
            json={"message": message},
            timeout=120,
        )
        response.raise_for_status()

        result = response.json()
        answer = result.get("response", "The agent returned an empty response.")

        if isinstance(answer, dict):
            answer = str(answer)

        return str(answer), None

    except requests.HTTPError as exc:
        detail = "The AI service returned an error."

        try:
            detail = exc.response.json().get("detail", detail)
        except (ValueError, AttributeError):
            pass

        return None, detail

    except requests.RequestException as exc:
        return None, str(exc)


# --------------------------------------------------
# Session state
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

with st.sidebar:
    st.title("🤖 Enterprise AI")
    st.caption("Operations Control Center")

    st.divider()

    st.subheader("Service Status")

    ai_online = check_service(AI_API_URL)
    erp_online = check_service(ERP_API_URL)

    if ai_online:
        st.success("AI Agent: Online")
    else:
        st.error("AI Agent: Offline")

    if erp_online:
        st.success("ERP Backend: Online")
    else:
        st.error("ERP Backend: Offline")

    st.divider()

    st.subheader("Configuration")

    st.caption("AI API")
    st.code(AI_API_URL, language=None)

    st.caption("ERP API")
    st.code(ERP_API_URL, language=None)

    st.divider()

    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.caption("Powered by FastAPI, Groq and Streamlit")


# --------------------------------------------------
# Header
# --------------------------------------------------

st.markdown(
    '<p class="main-title">Enterprise AI Operations Dashboard</p>',
    unsafe_allow_html=True,
)

st.markdown(
    '<p class="subtitle">AI-powered ERP, CRM and support operations</p>',
    unsafe_allow_html=True,
)


# --------------------------------------------------
# Overview metrics
# --------------------------------------------------

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "AI Agent",
        "Online" if ai_online else "Offline",
    )

with col2:
    st.metric(
        "ERP Backend",
        "Online" if erp_online else "Offline",
    )

with col3:
    st.metric(
        "Chat Messages",
        len(st.session_state.messages),
    )


st.divider()


# --------------------------------------------------
# Dashboard tabs
# --------------------------------------------------

chat_tab, inventory_tab, monitoring_tab = st.tabs(
    ["💬 AI Assistant", "📦 Inventory", "📊 Monitoring"]
)


# --------------------------------------------------
# AI Assistant
# --------------------------------------------------

with chat_tab:
    st.subheader("Enterprise AI Assistant")

    st.caption(
        "Ask questions about inventory, customers, leads and support tickets."
    )

    if not ai_online:
        st.warning(
            "The AI backend is currently unavailable. "
            "Start the FastAPI service to use the assistant."
        )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input(
        "Ask the Enterprise AI Agent...",
        disabled=not ai_online,
    )

    if prompt:
        st.session_state.messages.append(
            {"role": "user", "content": prompt}
        )

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("AI agent is processing your request..."):
                answer, error = send_message(prompt)

                if error:
                    st.error(f"Request failed: {error}")
                else:
                    st.markdown(answer)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer}
                    )


# --------------------------------------------------
# Inventory
# --------------------------------------------------

with inventory_tab:
    st.subheader("Inventory Management")

    if st.button("Refresh Inventory"):
        st.rerun()

    if erp_online:
        inventory, error = get_inventory()

        if error:
            st.error(f"Could not load inventory: {error}")

        elif isinstance(inventory, list):
            st.metric("Total Products", len(inventory))

            if inventory:
                st.dataframe(
                    inventory,
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("No inventory records found.")

        else:
            st.json(inventory)

    else:
        st.warning("ERP backend is offline. Inventory cannot be loaded.")


# --------------------------------------------------
# Monitoring
# --------------------------------------------------

with monitoring_tab:
    st.subheader("Service Monitoring")

    st.write("Current backend connectivity")

    monitor_col1, monitor_col2 = st.columns(2)

    with monitor_col1:
        st.markdown("**AI Agent Service**")

        if ai_online:
            st.success("Healthy")
        else:
            st.error("Unavailable")

        st.link_button(
            "Open AI API Documentation",
            f"{AI_API_URL}/docs",
        )

    with monitor_col2:
        st.markdown("**ERP Backend Service**")

        if erp_online:
            st.success("Healthy")
        else:
            st.error("Unavailable")

        st.link_button(
            "Open ERP API Documentation",
            f"{ERP_API_URL}/docs",
        )

    st.divider()

    st.markdown("**Prometheus Metrics**")

    st.caption(
        "The AI backend exposes application metrics at the following endpoint."
    )

    st.code(f"{AI_API_URL}/metrics", language=None)

    st.link_button(
        "Open Prometheus Metrics",
        f"{AI_API_URL}/metrics",
    )


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()

st.caption(
    "Enterprise AI Operations Assistant | "
    "FastAPI • Groq • Streamlit • Prometheus"
)
