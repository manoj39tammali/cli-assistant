"""
Evaluation suite for the Autonomous Research Agent.
Runs test questions against the live server and scores each answer.

Usage:
  python3 app.py        # start the server first
  python3 eval.py       # then run evals in a separate terminal
"""

import requests
import json

SERVER = "http://localhost:8084"

# Each test case has a question and a keyword we expect in the answer.
TEST_CASES = [
    {
        "question": "Who is the CEO of Anthropic?",
        "expect": "dario",
        "type": "search"
    },
    {
        "question": "What is 15% of 280?",
        "expect": "42",
        "type": "code"
    },
    {
        "question": "How many days are between January 1 and July 25, 2025?",
        "expect": "205",
        "type": "code"
    },
    {
        "question": "What is OpenAI's latest valuation?",
        "expect": "billion",
        "type": "search"
    },
    {
        "question": "What programming language is Flask written in?",
        "expect": "python",
        "type": "search"
    },
]


def run_eval():
    print("\n" + "=" * 60)
    print("  Autonomous Research Agent — Evaluation Suite")
    print("=" * 60)

    passed = 0
    results = []

    for i, tc in enumerate(TEST_CASES, 1):
        print(f"\n[{i}/{len(TEST_CASES)}] {tc['question']}")
        try:
            res = requests.post(
                f"{SERVER}/ask",
                json={"message": tc["question"]},
                timeout=60
            )
            data = res.json()
            structured = data.get("structured", {})
            reflection = data.get("reflection", {})
            tools_used = data.get("tools_used", [])
            plan = data.get("plan", [])

            answer = structured.get("answer", "").lower()
            confidence = structured.get("confidence", "unknown")
            quality = reflection.get("quality", "unknown")

            ok = tc["expect"].lower() in answer
            if ok:
                passed += 1

            status = "✅ PASS" if ok else "❌ FAIL"
            print(f"  {status}")
            print(f"  Answer:     {structured.get('answer', '')[:120]}")
            print(f"  Confidence: {confidence} | Quality: {quality}")
            print(f"  Plan steps: {len(plan)} | Tools called: {len(tools_used)}")
            if not ok:
                print(f"  Expected '{tc['expect']}' in answer")

            results.append({
                "question": tc["question"],
                "passed": ok,
                "confidence": confidence,
                "quality": quality
            })

        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            results.append({"question": tc["question"], "passed": False, "confidence": "error", "quality": "error"})

    print("\n" + "=" * 60)
    print(f"  Score: {passed}/{len(TEST_CASES)} passed")
    high_conf = sum(1 for r in results if r["confidence"] == "high")
    good_qual = sum(1 for r in results if r["quality"] == "good")
    print(f"  High confidence answers: {high_conf}/{len(TEST_CASES)}")
    print(f"  Good quality (by reflection): {good_qual}/{len(TEST_CASES)}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    run_eval()
