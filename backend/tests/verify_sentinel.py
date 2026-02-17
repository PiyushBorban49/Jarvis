import sys
import os
import asyncio

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from services.sentinel_service import sentinel

async def verify_sentinel():
    print("--- Verifying Sentinel Vitals ---")
    vitals = sentinel.get_system_vitals()
    print(f"CPU Usage: {vitals['cpu_usage']}%")
    print(f"RAM Usage: {vitals['ram_usage']}%")
    print(f"Battery: {vitals['battery']}%")
    print(f"Power Plugged: {vitals['power_plugged']}")
    
    # Simulate a check
    print("\nAttempting proactive check...")
    await sentinel.check_and_alert()
    print("Check complete.")

if __name__ == "__main__":
    asyncio.run(verify_sentinel())
