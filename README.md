# LLM Orchestrator (Groq + FastAPI Edition)

A collaborative multi-agent LLM system using **Groq**, **FastAPI**, **LangChain**, and **LangFuse**.
Multiple agents (Experts, Critics, Revisioner, Summarizer) work together to generate, critique, revise, and summarize outputs using ultra-fast cloud LLMs.

---

## Features

* Multi-agent architecture:

  * **Expert agents** provide independent answers.
  * **Critic agents** evaluate and suggest improvements.
  * **Revisioner** consolidates feedback.
  * **Summarizer** generates a concise final output.
* Uses **LangChain** for orchestration.
* Uses **LangFuse** for observability and logging.
* Powered by **Groq LLMs** (lightning-fast inference).
* Includes a **FastAPI backend** to run pipelines through HTTP.
* Modular design for easy addition of new agents.
* Cloud-ready for deployments like Google Cloud Run.

---

## Prerequisites

* Python 3.12.10
* Git
* Installing dependencies from `requirements.txt`
* PowerShell (Windows) or Terminal (macOS/Linux)
* Groq API Key
* (Optional) LangFuse keys

---

## ⚙️ Project Setup

Follow these steps to set up and run the project locally.

---

### **1. Clone the Repository**

```sh
git clone https://github.com/your-username/llm_orchestrator.git
cd llm_orchestrator
```

### **2. Create a Virtual Environment**

```sh
py -3.12 -m venv venv
```

### **3. Activate the Virtual Environment**

```sh
venv\Scripts\activate
```

### **4. Install Dependencies**

```sh
pip install -r requirements.txt
```

### **5. Configure Environment Variables**

In the `.env` file:

```
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.1-8b-instant

LANGFUSE_ENABLED=true
LANGFUSE_PUBLIC_KEY=pk_xxx
LANGFUSE_SECRET_KEY=sk_xxx
LANGFUSE_HOST=https://cloud.langfuse.com
```

### **6. Run the Main Pipeline (CLI Mode)**

```sh
python main.py
```

---

## 🚀 Running the FastAPI Server

### **Start FastAPI:**

```sh
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### **Call the Pipeline Endpoint**

```sh
curl -X POST http://localhost:8000/pipeline \
     -H "Content-Type: application/json" \
     -d '{"question": "Explain vector databases"}'
```

You can also hit `GET /health` for load balancer health checks. The `/pipeline` route returns every stage of the multi-agent flow, making it easy to inspect or store intermediate reasoning when hosting on any cloud platform.
