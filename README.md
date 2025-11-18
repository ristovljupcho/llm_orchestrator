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

- Python 3.14+
- Git
- OpenAI API key (if using GPT-based agents)
- Optional: Ollama installed for local LLMs
- PowerShell (Windows) or terminal (Linux/Mac) for running scripts

---
