import os
import glob
import sys
from agent import PolicyAgent
import config

def get_api_key():
    """Retrieves the API key from environment, or asks user for input."""
    api_key = os.getenv("GEMINI_API_KEY", "")
    sanitized_key = api_key.strip().strip('"').strip("'") if api_key else ""
    
    if not sanitized_key:
        print("\n" + "="*60)
        print("💡 GEMINI_API_KEY not found in environment or .env file.")
        print("To run, please visit https://aistudio.google.com to get a free key.")
        print("="*60 + "\n")
        raw_input = input("Enter your Gemini API Key: ").strip()
        sanitized_key = raw_input.strip().strip('"').strip("'")
        if not sanitized_key:
            print("❌ API Key is required to run the agent. Exiting.")
            sys.exit(1)
        # Optionally write back to a local .env file
        with open(".env", "a+", encoding="utf-8") as f:
            f.seek(0)
            content = f.read()
            if "GEMINI_API_KEY" not in content:
                f.write(f"\nGEMINI_API_KEY={sanitized_key}\n")
                print("💾 Saved key to .env file for future runs!")
    return sanitized_key

def main():
    print("="*65)
    print("🤖 Welcome to PoliciAI - CLI Client")
    print("="*65)

    api_key = get_api_key()
    agent = PolicyAgent(api_key=api_key)

    # Automatically discover policies in sample_policies/ or current directory
    policy_files = glob.glob("sample_policies/*.*") + glob.glob("*.pdf") + glob.glob("*.md")
    policy_files = [f for f in policy_files if "README" not in f and "task" not in f and "test_" not in f]

    if not policy_files:
        print("⚠️ No policy documents found in the 'sample_policies/' folder or current directory.")
        custom_path = input("Please specify a path to a policy file (PDF, TXT, or MD): ").strip()
        if os.path.exists(custom_path):
            policy_files = [custom_path]
        else:
            print("❌ File not found. Exiting.")
            sys.exit(1)

    print("\nLoading document(s)...")
    for file in policy_files:
        try:
            agent.load_document(file)
            print(f"✅ Loaded: {os.path.basename(file)}")
        except Exception as e:
            print(f"❌ Error loading {file}: {str(e)}")

    if not agent.documents:
        print("❌ No text could be loaded from documents. Exiting.")
        sys.exit(1)

    # Let user choose audit mode on startup
    print("\nChoose Operation Mode:")
    print("[1] Ask Questions (Default)")
    print("[2] Run Policy Compliance Audit")
    mode = input("Select option (1 or 2): ").strip()
    
    if mode == "2":
        print("\n🔍 Auditing loaded policies for compliance & operational gaps...")
        try:
            audit_report = agent.audit_policies()
            print("\n📋 Compliance Audit Report:")
            print("="*65)
            print(audit_report)
            print("="*65)
            print("\nAudit complete! Moving to Q&A Chat Mode...")
        except Exception as e:
            print(f"❌ Audit failed: {str(e)}")

    print("\n🎉 Setup complete! Ask me any questions about the company policies.")
    print("Type 'exit' or 'quit' to end the session.\n")

    while True:
        try:
            query = input("💬 Ask a question: ").strip()
            if not query:
                continue
            if query.lower() in ["exit", "quit"]:
                print("👋 Thank you for using PoliciAI. Goodbye!")
                break

            print("\n🤔 Thinking...")
            
            # Streaming query response
            stream_gen = agent.answer_query(query, stream=True)
            print("\n📢 Response:")
            
            full_bot_response = ""
            for chunk in stream_gen:
                if chunk.text:
                    sys.stdout.write(chunk.text)
                    sys.stdout.flush()
                    full_bot_response += chunk.text
            print("\n" + "-"*50 + "\n")
            
            # Manually append current turn to agent history for CLI multi-turn sessions
            agent.chat_history.append({"user": query, "bot": full_bot_response})
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error processing query: {str(e)}")
            print("-"*50 + "\n")

if __name__ == "__main__":
    main()
