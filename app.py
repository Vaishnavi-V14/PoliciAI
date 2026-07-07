import streamlit as st
import os
import glob
from agent import PolicyAgent
import config

# Set page configuration with custom icon and title
st.set_page_config(
    page_title="PoliciAI - HR Support Suite",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium Custom CSS styling with dark-mode glassmorphic theme
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    /* Main Layout Styling */
    .stApp {
        background-color: #0d0e12;
        color: #e5e9f0;
    }
    
    /* Title styling */
    .header-title {
        font-size: 3.5rem;
        font-weight: 800;
        background: linear-gradient(135deg, #00f2fe 0%, #4facfe 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 5px;
        text-align: center;
        letter-spacing: -1.5px;
    }
    
    .header-subtitle {
        font-size: 1.2rem;
        color: #8892b0;
        text-align: center;
        margin-bottom: 30px;
        font-weight: 300;
    }
    
    /* Glassmorphic Container */
    .glass-card {
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        margin-bottom: 20px;
    }
    
    /* Chat bubbles */
    .user-bubble {
        background-color: rgba(79, 172, 254, 0.12);
        border: 1px solid rgba(79, 172, 254, 0.25);
        border-radius: 12px 12px 0 12px;
        padding: 15px;
        margin-bottom: 15px;
        text-align: right;
        display: inline-block;
        float: right;
        clear: both;
        width: 80%;
        color: #e5e9f0;
    }
    
    .bot-bubble {
        background-color: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px 12px 12px 0;
        padding: 20px;
        margin-bottom: 20px;
        text-align: left;
        display: inline-block;
        float: left;
        clear: both;
        width: 85%;
        color: #e5e9f0;
        line-height: 1.6;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
    }
    
    /* Custom buttons */
    .stButton>button {
        background: linear-gradient(135deg, rgba(79, 172, 254, 0.08) 0%, rgba(0, 242, 254, 0.08) 100%);
        color: #4facfe;
        border: 1px solid rgba(79, 172, 254, 0.25);
        border-radius: 8px;
        padding: 10px 20px;
        transition: all 0.3s ease;
        font-weight: 600;
        width: 100%;
    }
    
    .stButton>button:hover {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        color: #0d0e12;
        border-color: transparent;
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(79, 172, 254, 0.3);
    }
    
    /* Sidebar header */
    .sidebar-header {
        font-size: 1.4rem;
        font-weight: 600;
        color: #e5e9f0;
        margin-bottom: 20px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        padding-bottom: 10px;
    }
    
    .status-ok {
        color: #00e676;
        font-weight: 600;
    }
    
    .status-warn {
        color: #ff9100;
        font-weight: 600;
    }
    
    /* Tabs selector override */
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        padding-bottom: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        font-size: 1.1rem;
        font-weight: 600;
        color: #8892b0;
        background-color: transparent;
        transition: all 0.3s ease;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        color: #4facfe;
    }
    
    .stTabs [aria-selected="true"] {
        color: #00f2fe !important;
        border-bottom: 2px solid #00f2fe !important;
    }
</style>
""", unsafe_allow_html=True)

# Main Title display
st.markdown('<div class="header-title">PoliciAI Suite</div>', unsafe_allow_html=True)
st.markdown('<div class="header-subtitle">Intelligent Q&A and Compliance Auditor for Enterprise Policies</div>', unsafe_allow_html=True)

# Session States initialization
if "agent" not in st.session_state:
    st.session_state.agent = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "loaded_files" not in st.session_state:
    st.session_state.loaded_files = []
if "audit_report" not in st.session_state:
    st.session_state.audit_report = ""

# Sidebar panel
with st.sidebar:
    st.markdown('<div class="sidebar-header">⚙️ Operations & Settings</div>', unsafe_allow_html=True)
    
    # API Key Input
    api_key_input = st.text_input(
        "Gemini API Key",
        value=os.getenv("GEMINI_API_KEY", ""),
        type="password",
        help="Get a free key from Google AI Studio (https://aistudio.google.com)"
    )
    
    # Sanitize key automatically to solve the 400 Bad Request issue
    sanitized_key = api_key_input.strip().strip('"').strip("'") if api_key_input else ""
    
    if sanitized_key:
        if st.session_state.agent is None or st.session_state.agent.api_key != sanitized_key:
            st.session_state.agent = PolicyAgent(api_key=sanitized_key)
            st.session_state.loaded_files = []
            st.session_state.audit_report = ""
        st.markdown('Status: <span class="status-ok">🤖 Connected</span>', unsafe_allow_html=True)
    else:
        st.markdown('Status: <span class="status-warn">⚠️ API Key Required</span>', unsafe_allow_html=True)
        
    st.markdown("---")
    
    # Document Upload Section
    st.markdown('**📤 Upload Policy Documents**')
    uploaded_files = st.file_uploader(
        "Choose PDF, TXT or MD files",
        type=["pdf", "txt", "md"],
        accept_multiple_files=True
    )
    
    # Create temp upload dir inside workspace
    upload_dir = "uploaded_policies"
    os.makedirs(upload_dir, exist_ok=True)
    
    if uploaded_files and st.session_state.agent:
        for file in uploaded_files:
            file_path = os.path.join(upload_dir, file.name)
            # Write to disk temporarily so agent can read
            with open(file_path, "wb") as f:
                f.write(file.getbuffer())
                
            if file.name not in st.session_state.loaded_files:
                try:
                    st.session_state.agent.load_document(file_path)
                    st.session_state.loaded_files.append(file.name)
                    # Clear audit report since documents changed
                    st.session_state.audit_report = ""
                except Exception as e:
                    st.error(f"Error loading {file.name}: {str(e)}")
                    
    # Pre-load sample policies if user hasn't uploaded anything
    if not st.session_state.loaded_files and st.session_state.agent:
        sample_files = glob.glob("sample_policies/*.*")
        for file in sample_files:
            try:
                st.session_state.agent.load_document(file)
                st.session_state.loaded_files.append(os.path.basename(file))
            except Exception as e:
                pass
                
    # Display loaded files list
    if st.session_state.loaded_files:
        st.markdown("### 📋 Loaded Policies")
        for filename in st.session_state.loaded_files:
            st.markdown(f"• `📄 {filename}`")
            
    # Reset button
    if st.button("🧹 Clear Chat History"):
        st.session_state.chat_history = []
        if st.session_state.agent:
            st.session_state.agent.chat_history = []
        st.rerun()

# Set up Dual Tabs layout
tab_qa, tab_audit = st.tabs(["💬 Policy Q&A Assistant", "🛡️ Compliance Auditor"])

# Tab 1: Q&A Assistant
with tab_qa:
    st.markdown('<div class="glass-card">💡 <b>Quick presets:</b> Click one of the common questions below to test instantly.</div>', unsafe_allow_html=True)
    
    # Quick presets
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("💼 What is my home office stipend?"):
            preset_query = "What hardware does the company provide and what is the home office stipend amount?"
            st.session_state.chat_history.append({"user": preset_query})
    with col2:
        if st.button("📅 PTO Carryover limit?"):
            preset_query = "How many PTO days can I carry over into the next calendar year?"
            st.session_state.chat_history.append({"user": preset_query})
    with col3:
        if st.button("👶 Parental Leave duration?"):
            preset_query = "What is the duration of primary caregiver paid parental leave?"
            st.session_state.chat_history.append({"user": preset_query})

    st.markdown("<br>", unsafe_allow_html=True)

    # Main chat container
    chat_container = st.container()

    with chat_container:
        for chat in st.session_state.chat_history:
            if "user" in chat:
                st.markdown(f'<div class="user-bubble">🧑‍💻 <b>You:</b><br>{chat["user"]}</div>', unsafe_allow_html=True)
            if "bot" in chat:
                st.markdown(f'<div class="bot-bubble">🤖 <b>PoliciAI:</b><br>{chat["bot"]}</div>', unsafe_allow_html=True)

    # User chat input
    user_query = st.chat_input("Ask a question about the loaded policies (supports conversation history)...")

    if user_query or (st.session_state.chat_history and "bot" not in st.session_state.chat_history[-1]):
        # Read the query
        query = user_query if user_query else st.session_state.chat_history[-1]["user"]
        
        if user_query:
            st.session_state.chat_history.append({"user": query})
            st.rerun()
            
        if not st.session_state.agent:
            st.warning("Please configure your Gemini API Key in the sidebar first.")
        else:
            with st.spinner("🤖 Consulting policies using BM25 context retrieval..."):
                try:
                    # Sync agent history by pairing consecutive user/bot entries
                    st.session_state.agent.chat_history = []
                    temp_user = None
                    for turn in st.session_state.chat_history[:-1]:
                        if "user" in turn:
                            temp_user = turn["user"]
                        elif "bot" in turn and temp_user is not None:
                            st.session_state.agent.chat_history.append({"user": temp_user, "bot": turn["bot"]})
                            temp_user = None
                            
                    answer = st.session_state.agent.answer_query(query)
                    st.session_state.chat_history.append({"bot": answer})
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to generate answer: {str(e)}")

# Tab 2: Compliance Auditor
with tab_audit:
    st.markdown("""
    <div class="glass-card">
        <h3>🛡️ Policy Compliance Auditor</h3>
        <p>The auditor scans all loaded policies for potential operational omissions, legal ambiguities, or missing standards. It scores your documents and provides recommendations for improvement.</p>
    </div>
    """, unsafe_allow_html=True)
    
    if not st.session_state.loaded_files:
        st.info("Please load or upload policy files first to run an audit.")
    elif not st.session_state.agent:
        st.warning("Please configure your Gemini API Key in the sidebar first.")
    else:
        # Audit execution button
        if st.button("🔍 Run Policy Compliance Audit"):
            with st.spinner("🔍 Auditing policies for operational & compliance gaps..."):
                try:
                    report = st.session_state.agent.audit_policies()
                    st.session_state.audit_report = report
                except Exception as e:
                    st.error(f"Audit failure: {str(e)}")
                    
        # Render the audit report
        if st.session_state.audit_report:
            st.markdown("### 📋 Generated Audit Report")
            st.markdown(st.session_state.audit_report)
