import json
from collections import Counter

def analyze_bot_logs(log_file="bot_interactions.jsonl"):
    """Reads bot interaction logs and prints analytics."""
    queries = []
    intents = []
    response_times = []
    errors = []
    
    try:
        with open(log_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    data = json.loads(line)
                    queries.append(data.get("query"))
                    
                    # Extract NLP analysis and intent
                    nlp_analysis = data.get("nlp_analysis", {})
                    intents.append(nlp_analysis.get("intent", "unknown"))

                    # Extract response time
                    if "response_time_ms" in data:
                        response_times.append(data["response_time_ms"])
                    
                    # Log errors
                    if data.get("status") in ["error", "parsing_error", "execution_error"]:
                        errors.append(data.get("error"))

                except json.JSONDecodeError:
                    print("Skipping malformed log line.")
                    continue
    except FileNotFoundError:
        print(f"Log file '{log_file}' not found. Run the bot to generate some data first.")
        return

    # --- Print Analytics ---
    print(" Bot Performance Analytics ")
    print("---------------------------------")
    
    total_queries = len(queries)
    if total_queries == 0:
        print("No queries logged yet.")
        return

    print(f"Total Queries: {total_queries}")
    
    # Analyze intents
    intent_counts = Counter(intents)
    print("\nTop 5 User Intents:")
    for intent, count in intent_counts.most_common(5):
        print(f"- {intent}: {count} ({count/total_queries:.1%})")
        
    # Analyze response times
    if response_times:
        avg_time = sum(response_times) / len(response_times)
        max_time = max(response_times)
        print(f"\nAverage Response Time: {avg_time:.2f} ms")
        print(f"Longest Response Time: {max_time:.2f} ms")
    else:
        print("\nNo successful responses to measure response time.")
        
    # Analyze errors
    total_errors = len(errors)
    print(f"\nTotal Errors Logged: {total_errors} ({total_errors/total_queries:.1%})")
    if total_errors > 0:
        error_counts = Counter(errors)
        print("Top 3 Error Types:")
        for error, count in error_counts.most_common(3):
            print(f"- '{error[:50]}...': {count}")
    
# Run the analysis
if __name__ == "__main__":
    analyze_bot_logs()