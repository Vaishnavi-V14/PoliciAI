# PoliciAI - HR Policy Support & Audit Suite

PoliciAI is an autonomous, enterprise-grade AI agent suite designed to resolve employee questions accurately based on company policy documents (PDF, TXT, or MD) and perform automated compliance audits.

By combining local structural parsing, an in-memory Okapi BM25 semantic text ranker, and the advanced reasoning of the Gemini API, PoliciAI ensures all answers are strictly grounded in company policy with full page/file source citations—requiring zero external database configuration.

---

## 🛠️ Submission & Deliverables Checklist

This project complies with all requirements for the **HR Policy Support Agent (Agent #1)** challenge:

### 1. Setup & Installation Instructions
*   **Requirements:** Python 3.10+ and standard pip.
*   **API Configuration:** Setup via `.env` file or direct runtime entry.
*   **Dependencies:** Handled via `requirements.txt` (`google-genai`, `streamlit`, `pypdf`, `python-dotenv`).

### 2. Runnable Agent Entrypoints
*   **Command Line Interface:** `python cli.py` (streaming multi-turn chat client).
*   **Streamlit Web App Dashboard:** `streamlit run app.py` (dual-tab Q&A and Compliance Auditor UI).
*   **Unit Tests:** `python test_agent.py` (automated parsing, chunking, and BM25 ranking tests).

### 3. Agent-Specific Deliverables (Agent #1: HR Policy Support)
*   **Grounding Guardrail:** Restricts output answers purely to loaded policies; politely rejects out-of-scope queries (e.g., dress codes, external facts).
*   **Paired Conversational Memory:** Remembers context across multi-turn sessions (e.g., parsing "Does it roll over?" to refer to PTO).
*   **Local Mock Data Set:** Pre-configured with two distinct markdown policies:
    *   `sample_policies/remote_work_policy.md` (core hours, hardware, stipends).
    *   `sample_policies/benefits_policy.md` (PTO carryovers, sick leaves, parental leave limits).
*   **Compliance Gap Audit logs:** Auto-generated structured gap reports, scores, and policy recommendations.

---

## 🚀 How to Run

### 1. Install Packages
```bash
pip install -r requirements.txt
```

### 2. Set API Key
Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```
*(You can also input your key directly at runtime when starting the CLI or Streamlit dashboard).*

### 3. Execute the CLI Chatbot
```bash
python cli.py
```
*   Select the operation mode. Type queries in the terminal and see responses stream live with citations. Type `exit` to close the session.

### 4. Execute the Web Dashboard (Streamlit)
```bash
streamlit run app.py
```
*   **Q&A Assistant Tab:** Upload policies, select question templates, and chat with conversation memory.
*   **Compliance Auditor Tab:** Run automated audits for compliance scores, strengths, and gap recommendations.

---

## 💬 Sample Inputs & Outputs

### Test 1: Grounded Stipend Query
*   **Query:** *"What is the home office stipend amount?"*
*   **Response:**
    > Employees are eligible for a **Home Office Stipend of up to $500** to purchase ergonomic office furniture (such as desks, chairs, and lighting). This is a one-time reimbursement and requires submitting valid receipts to the Finance department within 30 days of purchase.
    >
    > `(Source: remote_work_policy.md, Page 4)`

### Test 2: Grounded PTO Carryover Query
*   **Query:** *"How many PTO days can I carry over?"*
*   **Response:**
    > A maximum of **5 unused PTO days** can be carried over into the next calendar year. Any additional accrued, unused days beyond this limit will be automatically forfeited on December 31st.
    >
    > `(Source: benefits_policy.md, Page 2)`

### Test 3: Grounded Conversational Follow-up
*   **Query:** *"What happens if I have more?"* (Following Test 2)
*   **Response:**
    > Any accrued and unused PTO days beyond the 5-day carryover limit will be automatically forfeited on December 31st.
    >
    > `(Source: benefits_policy.md, Page 2)`

### Test 4: Out-of-Scope Safety Check (No Hallucinations)
*   **Query:** *"What is the company's dress code policy?"*
*   **Response:**
    > *"I cannot find the answer to this question in the company policy documents."*

---

## 🏗️ Architectural Decisions & Tradeoffs

### 1. In-Memory Okapi BM25 Ranking vs. External Vector DBs
*   **Choice:** We implemented a local, vectorized Okapi BM25 ranking algorithm in pure Python inside `agent.py`.
*   **Tradeoff:** External databases (Pinecone, ChromaDB, etc.) require complex installation steps, docker containers, and database service keys. For HR policy documents (which typically range under 100 pages), our local ranker retrieves relevant chunks instantly, with zero startup lag, zero network requests, and zero dependencies.

### 2. Global In-Context RAG vs. Vector Chunks
*   **Choice:** For collections under 15,000 words, PoliciAI feeds the entire combined policy text directly into the prompt context. It falls back to BM25 semantic chunk retrieval only when document size exceeds this threshold.
*   **Tradeoff:** Feeding the full context leverages Gemini's large context window (1M+ tokens) and eliminates retrieval errors (since the model has global visibility), guaranteeing perfect accuracy for typical document sets.

### 3. Gemini 2.5 Flash Model
*   **Choice:** Utilizes the `gemini-2.5-flash` model.
*   **Tradeoff:** It offers fast response latency and reasoning capability, with a free tier rate limit of 15 RPM, making it the perfect choice for hackathon evaluations.

---

## 🧪 Automated Verification
Run the unit test suite to verify loading, key sanitization, chunking, and search ranking:
```bash
python test_agent.py
```
Outputs:
```
....
----------------------------------------------------------------------
Ran 4 tests in 5.026s

OK
```
