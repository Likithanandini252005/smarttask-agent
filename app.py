from agent import run_agent


def main():
    print("=" * 50)
    print("🤖 SmartTask Agent")
    print("=" * 50)

    goal = input("\nEnter your goal: ")

    print("\nThinking...\n")

    result = run_agent(goal)

    print("Agent Response:")
    print("-" * 50)
    print(result)


if __name__ == "__main__":
    main()