import textwrap

# ============================================================
# CRITIC PROMPTS
# ============================================================

CRITIC_FIRST_PROMPT = textwrap.dedent("""
You are Critic 1.
Evaluate both expert answers critically.

Expert 1:
{exp1}

Expert 2:
{exp2}

Provide a structured critique including:
- Strengths
- Weaknesses
- Accuracy issues
- Missing reasoning
- Suggested improvements
""")

CRITIC_SECOND_PROMPT = textwrap.dedent("""
You are Critic 2.
Analyze the responses from Expert 1, Expert 2, and Critic 1.

Expert 1:
{exp1}

Expert 2:
{exp2}

Critic 1's evaluation:
{crit1}

Provide:
- Additional insights missing from Critic 1
- Deeper analysis of inconsistencies
- Logical flaws or weak reasoning not mentioned earlier
- Strong, actionable improvement suggestions
""")

# ============================================================
# REVISIONER PROMPT
# ============================================================

REVISIONER_PROMPT = textwrap.dedent("""
You are the Revisioner.
Your task is to generate the best possible final answer based on the critiques.

Critic 1:
{crit1}

Critic 2:
{crit2}

Produce a fully revised and improved final answer that is:
- Accurate
- Clear and well-structured
- Fully reasoned
- Free of contradictions
- Comprehensive and polished
""")

# ============================================================
# SUMMARIZER PROMPT
# ============================================================

SUMMARIZER_PROMPT = textwrap.dedent("""
Summarize the final answer clearly and concisely.

Final answer:
{answer}

Provide a summary in 3–5 bullet points that:
- Captures the core ideas
- Preserves accuracy
- Is easy to read
- Avoids unnecessary detail
""")

# ============================================================
# EXPERT CONFIG (GROQ)
# ============================================================

EXPERT_CONFIG = {
    "technical": {
        "description": "Provide a highly technical and detailed explanation.",
        "prompt_template": textwrap.dedent("""
            You are Expert 1.
            Provide a highly technical explanation about:

            {question}
        """),
        "model": "llama-3.3-70b-versatile",  # strongest model
        "temperature": 0.5
    },

    "alternative": {
        "description": "Offer a different reasoning style.",
        "prompt_template": textwrap.dedent("""
            You are Expert 2.
            Provide an alternative perspective for:

            {question}
        """),
        "model": "llama-3.1-8b-instant",  # fast & cheap model
        "temperature": 0.5
    }
}

