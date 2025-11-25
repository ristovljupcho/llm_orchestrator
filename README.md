# LLM Orchestrator

A collaborative multi-agent LLM system using **LangChain** and **LangFuse**.  
Multiple agents (Experts, Critics, Revisioner, Summarizer) work together to generate, critique, revise, and summarize outputs using local and API-based LLMs.

---

## Features

- Multi-agent architecture:
  - **Expert agents** provide independent answers.
  - **Critic agents** evaluate and suggest improvements.
  - **Revisioner** consolidates feedback.
  - **Summarizer** generates a concise final output.
- Uses **LangChain** for orchestration.
- Uses **LangFuse** for observability and logging.
- Supports **local LLMs via Ollama** and **cloud LLMs via OpenAI API**.
- Modular design for easy addition of new agents.
- Iterative self-evaluation loop for higher accuracy and reasoning.

---

## Prerequisites

- Python **3.10+** (recommended: 3.11)
- Git
- OpenAI API key (for API LLMs)
- Optional: Ollama installed for local LLMs
- PowerShell (Windows) or Terminal (macOS/Linux)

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
py -3 -m venv venv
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

In the .env file

### **6. Run the Main Pipeline**

```sh
python main.py
```

