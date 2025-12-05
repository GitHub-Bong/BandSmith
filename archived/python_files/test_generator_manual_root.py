#!/usr/bin/env python3
"""Manual test script for question generator endpoint."""

import requests
import json
import sys

BASE_URL = "http://localhost:8000"

def main():
    print("=== Testing Question Generator ===\n")
    
    # Step 1: Login as ADMIN
    print("1. Logging in as admin1...")
    login_data = {
        "username": "admin1",
        "password": "admin1"
    }
    
    try:
        login_response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        login_response.raise_for_status()
        token = login_response.json()["token"]
        print("✓ Login successful, token obtained\n")
    except Exception as e:
        print(f"✗ Login failed: {e}")
        sys.exit(1)
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Step 2: Generate Part 1 questions
    print("2. Generating Part 1 questions (travel topic, count=3)...")
    generate_data = {
        "part": 1,
        "topic": "travel",
        "count": 3,
        "creativity": "balanced"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/admin/banks/generate-questions",
            json=generate_data,
            headers=headers
        )
        response.raise_for_status()
        result = response.json()
        print(f"✓ Generation successful!")
        print(f"  Batch ID: {result['generationBatchId']}")
        print(f"  Created: {result['createdCount']} items\n")
        print("  Generated questions:")
        for item in result['items']:
            text_preview = item['text'][:60] + "..." if len(item['text']) > 60 else item['text']
            print(f"    - [{item['type']}] {text_preview}")
    except Exception as e:
        print(f"✗ Generation failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Response: {e.response.text}")
        sys.exit(1)
    
    # Step 3: Generate Part 2 questions
    print("\n3. Generating Part 2 questions (count=2)...")
    generate_data2 = {
        "part": 2,
        "count": 2,
        "creativity": "balanced"
    }
    
    try:
        response2 = requests.post(
            f"{BASE_URL}/api/admin/banks/generate-questions",
            json=generate_data2,
            headers=headers
        )
        response2.raise_for_status()
        result2 = response2.json()
        print(f"✓ Generation successful!")
        print(f"  Batch ID: {result2['generationBatchId']}")
        print(f"  Created: {result2['createdCount']} items")
    except Exception as e:
        print(f"✗ Generation failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Response: {e.response.text}")
    
    # Step 4: Generate Part 3 questions
    print("\n4. Generating Part 3 questions (education topic, count=2)...")
    generate_data3 = {
        "part": 3,
        "topic": "education",
        "count": 2,
        "creativity": "balanced"
    }
    
    try:
        response3 = requests.post(
            f"{BASE_URL}/api/admin/banks/generate-questions",
            json=generate_data3,
            headers=headers
        )
        response3.raise_for_status()
        result3 = response3.json()
        print(f"✓ Generation successful!")
        print(f"  Batch ID: {result3['generationBatchId']}")
        print(f"  Created: {result3['createdCount']} items")
    except Exception as e:
        print(f"✗ Generation failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Response: {e.response.text}")
    
    print("\n=== Test Complete ===")
    print("Check Django admin at http://localhost:8000/admin to see the generated DRAFT items")

if __name__ == "__main__":
    main()


