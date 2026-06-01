import json
import time
import requests
import os
import statistics
from datetime import datetime

API_URL = "http://localhost:8000/chat"
TEST_FILE = "test_cases.jsonl"
OUTPUT_MD = "EVALUATION.md"
OUTPUT_CSV = "history.csv"

# LLaMA 3 8B Pricing approximation (per 1k tokens)
COST_PER_1K_TOKENS = 0.0002 

def run_evals():
    print(f"🚀 Starting Production Evaluation Harness...\n")
    
    if not os.path.exists(TEST_FILE):
        print(f"❌ Error: {TEST_FILE} not found!")
        return

    results = []
    latencies = []
    total_tokens = 0
    passed_tests = 0
    total_tests = 0

    with open(TEST_FILE, "r") as f:
        for line in f:
            if not line.strip(): continue
            test_case = json.loads(line)
            total_tests += 1
            
            print(f"Testing [{test_case['id']}] - {test_case['category']}...")
            
            start_time = time.time()
            status = "Pass"
            full_response_text = ""
            
            try:
                payload = {"message": test_case["message"], "birth_data": test_case["profile"]}
                response = requests.post(API_URL, json=payload, stream=True, timeout=30)
                
                if response.status_code == 200:
                    # Parse the SSE stream to get the actual text
                    for chunk in response.iter_lines():
                        if chunk:
                            chunk_str = chunk.decode("utf-8")
                            if chunk_str.startswith("data: "):
                                data_str = chunk_str[6:]
                                try:
                                    data_json = json.loads(data_str)
                                    if data_json.get("type") == "text":
                                        full_response_text += data_json.get("content", "")
                                except:
                                    pass
                    
                    # DETERMINISTIC ASSERTION (Rule EV02 & EV05)
                    # Check if the expected keyword is actually in the response
                    if test_case["assert_contains"].lower() not in full_response_text.lower():
                         status = f"Fail (Missing assertion: '{test_case['assert_contains']}')"
                    else:
                         passed_tests += 1

                else:
                    status = f"Fail (HTTP {response.status_code})"
            except Exception as e:
                status = f"Fail (Crash)"

            # Metrics Calculations
            latency = round(time.time() - start_time, 2)
            latencies.append(latency)
            
            # Rough token estimation (Words * 1.3)
            tokens_used = int(len(full_response_text.split()) * 1.3)
            total_tokens += tokens_used

            results.append({
                "ID": test_case["id"],
                "Category": test_case["category"],
                "Status": status,
                "Latency (s)": latency,
                "Est. Tokens": tokens_used
            })

    # Calculate Aggregate Metrics (Rule EV04)
    pass_rate = (passed_tests / total_tests) * 100
    p50_latency = round(statistics.median(latencies), 2)
    p95_latency = round(statistics.quantiles(latencies, n=20)[18], 2) if len(latencies) > 1 else p50_latency
    total_cost = (total_tokens / 1000) * COST_PER_1K_TOKENS

    # Generate EVALUATION.md Scorecard (Rule EV06)
    print("\n📝 Generating EVALUATION.md Scorecard...")
    with open(OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write("# Agent Evaluation Scorecard\n\n")
        f.write("### 📊 Core Metrics\n")
        f.write(f"- **Total Tests:** {total_tests}\n")
        f.write(f"- **Pass Rate:** {pass_rate:.1f}%\n")
        f.write(f"- **P50 Latency:** {p50_latency}s\n")
        f.write(f"- **P95 Latency:** {p95_latency}s\n")
        f.write(f"- **Total Tokens (Est):** {total_tokens}\n")
        f.write(f"- **Total Run Cost:** ${total_cost:.5f}\n\n")
        
        f.write("### 🧪 Test Results\n")
        f.write("| Test ID | Category | Status | Latency (s) | Tokens |\n")
        f.write("|---|---|---|---|---|\n")
        for r in results:
            status_icon = "✅ Pass" if "Pass" in r["Status"] else f"❌ {r['Status']}"
            f.write(f"| {r['ID']} | {r['Category']} | {status_icon} | {r['Latency (s)']}s | {r['Est. Tokens']} |\n")

    # Append to Historical Tracker CSV (Rule EV06)
    print("📈 Logging results to history.csv...")
    file_exists = os.path.isfile(OUTPUT_CSV)
    with open(OUTPUT_CSV, "a", encoding="utf-8") as f:
        if not file_exists:
            f.write("Timestamp,Total Tests,Pass Rate (%),P50 Latency (s),P95 Latency (s),Total Cost ($)\n")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        f.write(f"{timestamp},{total_tests},{pass_rate:.1f},{p50_latency},{p95_latency},{total_cost:.5f}\n")
            
    print(f"\n✅ Complete! Review {OUTPUT_MD} for the detailed breakdown.")

if __name__ == "__main__":
    run_evals()