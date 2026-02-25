"""
Quick Targeted JARVIS Testing Suite
Tests critical functionality of each module with simpler queries
"""
import asyncio
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from main import mainGraph
import json
from datetime import datetime

class QuickTestResults:
    def __init__(self):
        self.results = {}
        self.failed_tests = []
        self.passed_tests = []
        
    def add_result(self, category, query, success, response, error=None):
        if category not in self.results:
            self.results[category] = []
        
        result = {
            "query": query,
            "success": success,
            "response": str(response)[:150] if response else None,
            "error": str(error) if error else None
        }
        
        self.results[category].append(result)
        
        if success:
            self.passed_tests.append(category)
        else:
            self.failed_tests.append(f"{category}: {error}")
    
    def print_summary(self):
        print("\n" + "="*80)
        print("QUICK TEST SUMMARY")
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
            status = "✅" if passed == total else "❌"
            print(f"\n{status} {category}: {passed}/{total} passed")
            
            for test in tests:
                icon = "✅" if test['success'] else "❌"
                print(f"  {icon} {test['query'][:70]}...")
                if test['success']:
                    print(f"     Response: {test['response'][:100]}...")
                else:
                    print(f"     Error: {test['error']}")
        
        if self.failed_tests:
            print("\n" + "-"*80)
            print("SECTIONS NEEDING IMPROVEMENT:")
            print("-"*80)
            
            failed_categories = {}
            for fail in self.failed_tests:
                cat = fail.split(":")[0]
                if cat not in failed_categories:
                    failed_categories[cat] = []
                failed_categories[cat].append(fail)
            
            for cat, fails in sorted(failed_categories.items()):
                print(f"\n  • {cat}:")
                for fail in fails:
                    print(f"    - {fail}")
        
        with open("quick_test_results.json", "w") as f:
            json.dump(self.results, f, indent=2)
        print(f"\n📄 Detailed results saved to: quick_test_results.json")

async def run_query(graph, query, category, results, timeout=30):
    """Run a single query with timeout"""
    print(f"\n{'='*80}")
    print(f"Testing: {category}")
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
        
        # Run with timeout
        result = await asyncio.wait_for(
            graph.ainvoke(state),
            timeout=timeout
        )
        response = result.get("response", "No response")
        
        print(f"✅ Response: {response[:150]}...")
        results.add_result(category, query, True, response)
        return True
        
    except asyncio.TimeoutError:
        print(f"⏱️ Timeout after {timeout}s")
        results.add_result(category, query, False, None, f"Timeout after {timeout}s")
        return False
    except Exception as e:
        print(f"❌ Error: {str(e)[:200]}")
        results.add_result(category, query, False, None, str(e)[:200])
        return False

async def main():
    print("🚀 Starting JARVIS Quick Test Suite")
    print("="*80)
    
    try:
        graph = mainGraph()
        print("✅ Graph initialized successfully\n")
    except Exception as e:
        print(f"❌ Failed to initialize graph: {e}")
        return
    
    results = QuickTestResults()
    
    # Test each module with ONE simple query
    tests = [
        ("1. Web Control", "Search Google for 'Python programming' and tell me the first result", 45),
        ("2. Productivity", "What's on my calendar today?", 30),
        ("3. Developer", "Show me the git status of the current project", 25),
        ("4. File Control", "List all Python files in the backend directory", 20),
        ("5. Vision", "Take a screenshot and describe what you see", 35),
        ("6. Music", "What song is currently playing on Spotify?", 25),
        ("7. System Control", "Check the current CPU and memory usage", 20),
        ("8. Integrations", "Check my latest Twitter mentions", 30),
        ("9. Agentic", "Create a simple study plan for learning Python", 25),
        ("10. Privacy", "Check if there are any API keys in the .env file", 20),
        ("11. Alarm", "What's the current time in New York?", 15),
        ("12. Memory", "Search my memory for anything about 'JARVIS'", 20),
        ("14. Content", "Write a short tweet about AI assistants", 20),
    ]
    
    for category, query, timeout in tests:
        await run_query(graph, query, category, results, timeout)
        # Small delay between tests
        await asyncio.sleep(2)
    
    # Print final summary
    results.print_summary()

if __name__ == "__main__":
    asyncio.run(main())
