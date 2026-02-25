"""
Comprehensive JARVIS Testing Suite
Tests all modules with complex queries and tracks results
"""
import asyncio
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from main import mainGraph
import json
from datetime import datetime

class TestResults:
    def __init__(self):
        self.results = {}
        self.failed_tests = []
        self.passed_tests = []
        
    def add_result(self, category, query_num, query, success, response, error=None):
        if category not in self.results:
            self.results[category] = []
        
        result = {
            "query_num": query_num,
            "query": query,
            "success": success,
            "response": str(response)[:200] if response else None,
            "error": str(error) if error else None,
            "timestamp": datetime.now().isoformat()
        }
        
        self.results[category].append(result)
        
        if success:
            self.passed_tests.append(f"{category} - Query {query_num}")
        else:
            self.failed_tests.append(f"{category} - Query {query_num}: {error}")
    
    def print_summary(self):
        print("\n" + "="*80)
        print("COMPREHENSIVE TEST SUMMARY")
        print("="*80)
        
        total_tests = len(self.passed_tests) + len(self.failed_tests)
        print(f"\nTotal Tests: {total_tests}")
        print(f"✅ Passed: {len(self.passed_tests)}")
        print(f"❌ Failed: {len(self.failed_tests)}")
        print(f"Success Rate: {(len(self.passed_tests)/total_tests*100):.1f}%")
        
        print("\n" + "-"*80)
        print("RESULTS BY CATEGORY:")
        print("-"*80)
        
        for category, tests in self.results.items():
            passed = sum(1 for t in tests if t['success'])
            total = len(tests)
            status = "✅" if passed == total else "⚠️" if passed > 0 else "❌"
            print(f"\n{status} {category}: {passed}/{total} passed")
            
            for test in tests:
                icon = "✅" if test['success'] else "❌"
                print(f"  {icon} Query {test['query_num']}: {test['query'][:60]}...")
                if not test['success']:
                    print(f"     Error: {test['error']}")
        
        if self.failed_tests:
            print("\n" + "-"*80)
            print("SECTIONS NEEDING IMPROVEMENT:")
            print("-"*80)
            
            failed_categories = {}
            for fail in self.failed_tests:
                cat = fail.split(" - ")[0]
                if cat not in failed_categories:
                    failed_categories[cat] = 0
                failed_categories[cat] += 1
            
            for cat, count in sorted(failed_categories.items(), key=lambda x: x[1], reverse=True):
                print(f"  • {cat}: {count} failed test(s)")
        
        # Save detailed results
        with open("test_results.json", "w") as f:
            json.dump(self.results, f, indent=2)
        print(f"\n📄 Detailed results saved to: test_results.json")

async def run_query(graph, query, category, query_num, results):
    """Run a single query and record results"""
    print(f"\n{'='*80}")
    print(f"Testing: {category} - Query {query_num}")
    print(f"Query: {query}")
    print(f"{'='*80}")
    
    try:
        state = {
            "userQuery": query,
            "chat_history": [],
            "workflow": [],
            "response": None,
            "agent_context": "",
            "task_plan": []
        }
        
        result = await graph.ainvoke(state)
        response = result.get("response", "No response")
        
        print(f"✅ Response: {response[:200]}...")
        results.add_result(category, query_num, query, True, response)
        return True
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        results.add_result(category, query_num, query, False, None, e)
        return False

async def main():
    print("🚀 Starting JARVIS Comprehensive Test Suite")
    print("="*80)
    
    # Initialize graph
    print("Initializing JARVIS graph...")
    try:
        graph = mainGraph()
        print("✅ Graph initialized successfully\n")
    except Exception as e:
        print(f"❌ Failed to initialize graph: {e}")
        return
    
    results = TestResults()
    
    # ==================== 1. WEB CONTROL ====================
    print("\n🌐 TESTING WEB CONTROL MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Go to amazon.com, search for 'mechanical keyboard', find the first result under $100, and tell me its price and rating.",
        "1. Web Control",
        1,
        results
    )
    
    await run_query(
        graph,
        "Research the latest features of Python 3.13 on python.org and summarize the top 3 changes.",
        "1. Web Control",
        2,
        results
    )
    
    await run_query(
        graph,
        "Open youtube.com, search for 'lofi hip hop radio', and click on the first video.",
        "1. Web Control",
        3,
        results
    )
    
    # ==================== 2. PRODUCTIVITY ====================
    print("\n📅 TESTING PRODUCTIVITY MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Check my calendar for meetings today. If I have any free time between 2 PM and 4 PM, schedule a 'Focus Time' block.",
        "2. Productivity",
        1,
        results
    )
    
    await run_query(
        graph,
        "Read my last 3 unread emails from 'John' and allow me to draft a reply to the most recent one saying I'll review it by Friday.",
        "2. Productivity",
        2,
        results
    )
    
    await run_query(
        graph,
        "Add 'Buy milk' and 'Schedule dentist' to my todo list, then show me all pending high-priority tasks.",
        "2. Productivity",
        3,
        results
    )
    
    # ==================== 3. DEVELOPER ====================
    print("\n👨‍💻 TESTING DEVELOPER MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Create a new Python project called 'weather-app', initialize a git repository, create a virtual environment, and install 'requests' and 'pandas'.",
        "3. Developer",
        1,
        results
    )
    
    await run_query(
        graph,
        "Analyze the code in backend/main.py and suggest 3 potential refactoring improvements for better performance.",
        "3. Developer",
        2,
        results
    )
    
    await run_query(
        graph,
        "Check the current branch status, stage all changes, and commit them with the message 'Update documentation'.",
        "3. Developer",
        3,
        results
    )
    
    # ==================== 4. FILE CONTROL ====================
    print("\n📂 TESTING FILE CONTROL MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Find all .pdf files in my Documents folder created last week and copy them to a new folder called 'Weekly Report'.",
        "4. File Control",
        1,
        results
    )
    
    await run_query(
        graph,
        "Search for the string 'API_KEY' in all files within the backend directory and list the filenames (don't show the keys).",
        "4. File Control",
        2,
        results
    )
    
    await run_query(
        graph,
        "Compress the logs folder into a zip file named 'logs_backup.zip' and move it to the backup directory.",
        "4. File Control",
        3,
        results
    )
    
    # ==================== 5. VISION ====================
    print("\n👁️ TESTING VISION MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Take a screenshot, analyze what's on my screen right now, and tell me if I have any coding IDEs open.",
        "5. Vision",
        1,
        results
    )
    
    await run_query(
        graph,
        "Look at the webcam and describe what you see in detail, focusing on any people or objects present.",
        "5. Vision",
        2,
        results
    )
    
    # ==================== 6. MUSIC ====================
    print("\n🎵 TESTING MUSIC MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Play 'Bohemian Rhapsody' on Spotify, set the volume to 50%, and then skip to the next track after 30 seconds.",
        "6. Music",
        1,
        results
    )
    
    await run_query(
        graph,
        "Create a new playlist called 'Coding Vibes' and add the current playing song to it.",
        "6. Music",
        2,
        results
    )
    
    await run_query(
        graph,
        "What song is playing right now? Find the lyrics for it.",
        "6. Music",
        3,
        results
    )
    
    # ==================== 7. SYSTEM CONTROL ====================
    print("\n🖥️ TESTING SYSTEM CONTROL MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Open Notepad, type 'Hello World', save it as 'test.txt' on the Desktop, and then close the application.",
        "7. System Control",
        1,
        results
    )
    
    await run_query(
        graph,
        "Check system CPU and Memory usage. If memory is above 80%, identify the process using the most memory.",
        "7. System Control",
        2,
        results
    )
    
    await run_query(
        graph,
        "Organize my active windows by tiling them side-by-side.",
        "7. System Control",
        3,
        results
    )
    
    # ==================== 8. INTEGRATIONS ====================
    print("\n🔗 TESTING INTEGRATIONS MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Post a tweet saying 'Just upgraded my AI assistant JARVIS! 🚀' and then check my latest mentions.",
        "8. Integrations",
        1,
        results
    )
    
    await run_query(
        graph,
        "Send a Telegram message to my channel with the text 'System deployment successful' and attach the logs/error.log file.",
        "8. Integrations",
        2,
        results
    )
    
    await run_query(
        graph,
        "Upload report.pdf to Google Drive in the 'Work' folder and email the shareable link to boss@example.com.",
        "8. Integrations",
        3,
        results
    )
    
    # ==================== 9. AGENTIC ====================
    print("\n🤖 TESTING AGENTIC MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Write a Python script to calculate Fibonacci numbers, run it, and if it fails, fix the error automatically.",
        "9. Agentic",
        1,
        results
    )
    
    await run_query(
        graph,
        "I want to learn about 'Quantum Computing'. Create a 3-day study plan for me, including resources and daily goals.",
        "9. Agentic",
        2,
        results
    )
    
    # ==================== 10. PRIVACY ====================
    print("\n🛡️ TESTING PRIVACY MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Perform a privacy audit. Check if any sensitive API keys are exposed in the logs directory or in plain text in the project root.",
        "10. Privacy",
        1,
        results
    )
    
    await run_query(
        graph,
        "Enter 'Incognito Mode'—stop logging my queries to the database until I tell you to resume.",
        "10. Privacy",
        2,
        results
    )
    
    await run_query(
        graph,
        "Clear my conversation history for the last 24 hours from the PostgreSQL database.",
        "10. Privacy",
        3,
        results
    )
    
    # ==================== 11. ALARM & TIME ====================
    print("\n⏰ TESTING ALARM MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Set a timer for 25 minutes for a Pomodoro session, and when it's done, play my 'Relax' playlist on Spotify.",
        "11. Alarm & Time",
        1,
        results
    )
    
    await run_query(
        graph,
        "Set an alarm for 7 AM tomorrow, but only if my calendar shows I have a meeting before 10 AM.",
        "11. Alarm & Time",
        2,
        results
    )
    
    await run_query(
        graph,
        "What's the current time in Tokyo, London, and New York? Tell me the time difference between them and my local time.",
        "11. Alarm & Time",
        3,
        results
    )
    
    # ==================== 12. MEMORY ====================
    print("\n🧠 TESTING MEMORY MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Recall everything we discussed about the 'Project Phoenix' last week and summarize the main objectives.",
        "12. Memory",
        1,
        results
    )
    
    await run_query(
        graph,
        "I'm working on a new feature. Search my long-term memory for any similar implementations I've done in the past.",
        "12. Memory",
        2,
        results
    )
    
    await run_query(
        graph,
        "Forget everything you know about 'Project X'—delete those entries from your vector database.",
        "12. Memory",
        3,
        results
    )
    
    # ==================== 14. POSTING & CONTENT ====================
    print("\n📝 TESTING POSTING MODULE")
    print("="*80)
    
    await run_query(
        graph,
        "Write a technical blog post about 'Building JARVIS with LangGraph'. Include a title, 3 sections, and a conclusion. Format it in Markdown.",
        "14. Posting & Content",
        1,
        results
    )
    
    await run_query(
        graph,
        "Draft a LinkedIn article summarizing my latest GitHub contributions from the last month.",
        "14. Posting & Content",
        2,
        results
    )
    
    await run_query(
        graph,
        "Cross-post my latest blog entry to Twitter with a summarized thread.",
        "14. Posting & Content",
        3,
        results
    )
    
    # ==================== STRESS TESTS ====================
    print("\n🔥 TESTING MULTI-SUBGRAPH STRESS TESTS")
    print("="*80)
    
    await run_query(
        graph,
        "Research the current stock price of Apple and Microsoft. Create a chart using Python, save it as an image, and email it to me with a summary.",
        "Stress Test",
        1,
        results
    )
    
    await run_query(
        graph,
        "Create a new project folder 'AI-Demo', add a README.md, find a relevant specialized library on GitHub, install it, and open VS Code in that folder.",
        "Stress Test",
        2,
        results
    )
    
    await run_query(
        graph,
        "Take a selfie with the webcam, save it, and tweet it with the caption 'Working late with JARVIS!'. Then post the same update to LinkedIn.",
        "Stress Test",
        3,
        results
    )
    
    # Print final summary
    results.print_summary()

if __name__ == "__main__":
    asyncio.run(main())
