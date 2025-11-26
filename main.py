from pipelines.full_pipeline import run_full_pipeline


def print_section(title: str, content: str):
    print("\n" + "=" * 60)
    print(f" {title}")
    print("=" * 60)
    print(content.strip())
    print()


def main():
    print("\n🔮 Running LLM Orchestrator (Groq Edition)...\n")

    # Example question — can be replaced with user input
    question = input("Enter your question: ").strip() or \
               "Explain how distributed systems achieve fault tolerance."

    try:
        result = run_full_pipeline(question)

        print_section("USER QUESTION", question)
        print_section("EXPERT 1 (Technical)", result["expert_technical"])
        print_section("EXPERT 2 (Alternative)", result["expert_alternative"])
        print_section("CRITIC 1", result["critic_1"])
        print_section("CRITIC 2", result["critic_2"])
        print_section("REVISIONED FINAL ANSWER", result["revised_answer"])
        print_section("SUMMARY", result["summary"])

        print("🎉 Pipeline completed successfully!")
        print("📡 Check LangFuse for full trace details (if enabled).\n")

    except Exception as e:
        print("\n❌ ERROR during pipeline execution:")
        print(str(e))


if __name__ == "__main__":
    main()
