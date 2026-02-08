#!/usr/bin/env python3
"""
Simple test script for Call Me Maybe API.

Usage:
    python test_api.py
"""

import requests
import time
import sys
from typing import Optional


API_BASE_URL = "http://localhost:8000"


def test_health():
    """Test health endpoint."""
    print("Testing health endpoint...")
    response = requests.get(f"{API_BASE_URL}/health")
    if response.status_code == 200:
        print("✓ Server is healthy")
        return True
    else:
        print("✗ Server health check failed")
        return False


def submit_intake(phone_numbers: list, user_request: str) -> Optional[str]:
    """Submit an intake request."""
    print("\nSubmitting intake request...")
    print(f"  Phone numbers: {phone_numbers}")
    print(f"  User request: {user_request}")

    payload = {
        "phone_numbers": phone_numbers,
        "user_request": user_request
    }

    try:
        response = requests.post(f"{API_BASE_URL}/intake", json=payload)
        response.raise_for_status()

        data = response.json()
        job_id = data["job_id"]
        print(f"✓ Job created: {job_id}")
        print(f"  Status: {data['status']}")
        return job_id

    except requests.exceptions.RequestException as e:
        print(f"✗ Failed to submit intake: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Response: {e.response.text}")
        return None


def check_status(job_id: str):
    """Check job status."""
    try:
        response = requests.get(f"{API_BASE_URL}/status/{job_id}")
        response.raise_for_status()

        data = response.json()
        print(f"Status: {data['status']}")
        print(f"Progress: {data['progress']}")
        print(f"Calls: {data['calls_completed']}/{data['total_calls']}")
        return data["status"]

    except requests.exceptions.RequestException as e:
        print(f"✗ Failed to check status: {e}")
        return None


def get_result(job_id: str):
    """Get job result."""
    print("\nRetrieving result...")
    try:
        response = requests.get(f"{API_BASE_URL}/result/{job_id}")
        response.raise_for_status()

        data = response.json()
        print(f"✓ Job completed!")
        print(f"\nSummary:")
        print("=" * 60)
        print(data.get("summary", "No summary available"))
        print("=" * 60)

        if data.get("call_details"):
            print(f"\nCall Details:")
            for i, call in enumerate(data["call_details"], 1):
                print(f"\n{i}. {call['phone_number']}")
                print(f"   Status: {call['status']}")
                if call.get("duration"):
                    print(f"   Duration: {call['duration']}")
                if call.get("error"):
                    print(f"   Error: {call['error']}")

        return True

    except requests.exceptions.RequestException as e:
        print(f"✗ Failed to get result: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Response: {e.response.text}")
        return False


def wait_for_completion(job_id: str, max_wait: int = 600, poll_interval: int = 5):
    """Wait for job to complete."""
    print(f"\nWaiting for job to complete (max {max_wait}s)...")
    start_time = time.time()

    while True:
        print(f"\nChecking status... ", end="")
        status = check_status(job_id)

        if status == "completed":
            print("\n✓ Job completed!")
            return True
        elif status == "failed":
            print("\n✗ Job failed")
            return False
        elif status is None:
            print("\n✗ Failed to check status")
            return False

        elapsed = time.time() - start_time
        if elapsed >= max_wait:
            print(f"\n✗ Timeout: Job did not complete within {max_wait}s")
            return False

        print(f"  Waiting {poll_interval}s before next check...")
        time.sleep(poll_interval)


def main():
    """Run test."""
    print("=" * 60)
    print("Call Me Maybe API Test")
    print("=" * 60)

    # Test health
    if not test_health():
        print("\n✗ Server is not running or not healthy")
        print("  Start the server with: uvicorn app.main:app --reload")
        sys.exit(1)

    # Get test parameters
    print("\n" + "=" * 60)
    print("Enter test parameters (or press Enter for defaults)")
    print("=" * 60)

    default_phone = "+1234567890"
    phone_input = input(f"\nPhone number [{default_phone}]: ").strip()
    phone_numbers = [phone_input] if phone_input else [default_phone]

    default_request = "Ask about their favorite color and why they like it"
    request_input = input(f"\nUser request [{default_request}]: ").strip()
    user_request = request_input if request_input else default_request

    # Submit intake
    job_id = submit_intake(phone_numbers, user_request)
    if not job_id:
        sys.exit(1)

    # Wait for completion
    if wait_for_completion(job_id):
        get_result(job_id)
    else:
        print("\n✗ Test failed")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("✓ Test completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(0)
