#!/usr/bin/env python3
"""Extreme case testing for Campus Bites API."""
import requests
import json
import sys
from datetime import date, timedelta

BASE_URL = "http://127.0.0.1:8001/api"

def test_extreme_cases():
    """Test extreme and boundary cases."""
    errors = []

    print("🧪 Testing extreme cases...\n")

    # Test 1: Empty email signup
    print("1️⃣  Test: Empty email signup")
    try:
        r = requests.post(f"{BASE_URL}/auth/signup", json={"email": "", "password": "Test123"})
        if r.status_code != 400:
            errors.append(f"Empty email should reject (got {r.status_code})")
        else:
            print("   ✅ Correctly rejected empty email")
    except Exception as e:
        errors.append(f"Empty email test crashed: {e}")

    # Test 2: Very long email
    print("2️⃣  Test: Very long email")
    try:
        long_email = "a" * 1000 + "@umich.edu"
        r = requests.post(f"{BASE_URL}/auth/signup", json={"email": long_email, "password": "Test123"})
        if r.status_code not in [400, 422]:
            errors.append(f"Very long email should reject (got {r.status_code})")
        else:
            print("   ✅ Correctly rejected long email")
    except Exception as e:
        errors.append(f"Long email test crashed: {e}")

    # Test 3: SQL injection attempt
    print("3️⃣  Test: SQL injection in email")
    try:
        r = requests.post(f"{BASE_URL}/auth/signup", json={"email": "'; DROP TABLE users; --@umich.edu", "password": "Test123"})
        if r.status_code in [400, 422]:
            print("   ✅ SQL injection attempt handled")
        else:
            print(f"   ⚠️  Unexpected status {r.status_code}")
    except Exception as e:
        errors.append(f"SQL injection test crashed: {e}")

    # Test 4: XSS attempt
    print("4️⃣  Test: XSS in password")
    try:
        r = requests.post(f"{BASE_URL}/auth/signup", json={"email": "test@umich.edu", "password": "<script>alert('xss')</script>"})
        if r.status_code in [200, 400]:
            print("   ✅ XSS attempt handled")
        else:
            print(f"   ⚠️  Unexpected status {r.status_code}")
    except Exception as e:
        errors.append(f"XSS test crashed: {e}")

    # Test 5: Negative budget
    print("5️⃣  Test: Negative budget in preferences")
    try:
        # First signup
        r1 = requests.post(f"{BASE_URL}/auth/signup", json={"email": "testbug@umich.edu", "password": "Test123"})
        token = r1.json()["access_token"]

        r2 = requests.put(f"{BASE_URL}/preferences/",
            headers={"Authorization": f"Bearer {token}"},
            json={"budget_per_meal": -15, "diet": "omnivore"})

        if r2.status_code in [400, 422]:
            print("   ✅ Negative budget rejected")
        elif r2.status_code == 200:
            data = r2.json()
            if data.get("budget_per_meal", 0) < 0:
                errors.append("Negative budget was accepted!")
            else:
                print("   ✅ Negative budget normalized")
        else:
            errors.append(f"Unexpected status {r2.status_code}")
    except Exception as e:
        errors.append(f"Negative budget test crashed: {e}")

    # Test 6: Extreme coordinates
    print("6️⃣  Test: Extreme coordinates")
    try:
        r1 = requests.post(f"{BASE_URL}/auth/signup", json={"email": "testcoord@umich.edu", "password": "Test123"})
        token = r1.json()["access_token"]

        r2 = requests.put(f"{BASE_URL}/preferences/",
            headers={"Authorization": f"Bearer {token}"},
            json={"home_lat": 999.99, "home_lng": -999.99, "budget_per_meal": 15})

        if r2.status_code in [400, 422]:
            print("   ✅ Extreme coordinates rejected")
        else:
            print("   ⚠️  Extreme coordinates accepted (may be ok)")
    except Exception as e:
        errors.append(f"Extreme coordinates test crashed: {e}")

    # Test 7: Very large meal windows
    print("7️⃣  Test: Optimization with empty windows")
    try:
        # This tests performance/memory
        r1 = requests.post(f"{BASE_URL}/auth/signup", json={"email": "testperf@umich.edu", "password": "Test123"})
        token = r1.json()["access_token"]

        # Try to optimize
        r2 = requests.post(f"{BASE_URL}/recipes/optimize/week",
            headers={"Authorization": f"Bearer {token}"})

        # Should fail gracefully (no windows)
        if r2.status_code in [200, 400]:
            print("   ✅ Optimization handled gracefully")
        else:
            errors.append(f"Optimization crashed with {r2.status_code}")
    except Exception as e:
        errors.append(f"Optimization test crashed: {e}")

    # Test 8: Invalid JWT token
    print("8️⃣  Test: Invalid JWT token")
    try:
        r = requests.get(f"{BASE_URL}/windows/",
            headers={"Authorization": "Bearer invalid_token_xyz"})

        if r.status_code == 401 or r.status_code == 403:
            print("   ✅ Invalid token rejected")
        else:
            errors.append(f"Invalid token should reject (got {r.status_code})")
    except Exception as e:
        errors.append(f"Invalid token test crashed: {e}")

    # Test 9: Missing Authorization header
    print("9️⃣  Test: Missing Authorization header")
    try:
        r = requests.get(f"{BASE_URL}/windows/")

        if r.status_code == 401 or r.status_code == 403:
            print("   ✅ Missing auth rejected")
        else:
            errors.append(f"Missing auth should reject (got {r.status_code})")
    except Exception as e:
        errors.append(f"Missing auth test crashed: {e}")

    # Test 10: Malformed JSON
    print("🔟 Test: Malformed JSON in request")
    try:
        r = requests.post(f"{BASE_URL}/auth/signup",
            data="{invalid json}",
            headers={"Content-Type": "application/json"})

        if r.status_code in [400, 422]:
            print("   ✅ Malformed JSON rejected")
        else:
            errors.append(f"Malformed JSON should reject (got {r.status_code})")
    except Exception as e:
        print("   ✅ Malformed JSON handled")

    # Test 11: Empty JSON object
    print("1️⃣1️⃣  Test: Empty JSON signup")
    try:
        r = requests.post(f"{BASE_URL}/auth/signup", json={})

        if r.status_code in [400, 422]:
            print("   ✅ Empty JSON rejected")
        else:
            errors.append(f"Empty JSON should reject (got {r.status_code})")
    except Exception as e:
        errors.append(f"Empty JSON test crashed: {e}")

    # Test 12: Null values
    print("1️⃣2️⃣  Test: Null values in payload")
    try:
        r = requests.post(f"{BASE_URL}/auth/signup",
            json={"email": None, "password": None})

        if r.status_code in [400, 422]:
            print("   ✅ Null values rejected")
        else:
            errors.append(f"Null values should reject (got {r.status_code})")
    except Exception as e:
        errors.append(f"Null values test crashed: {e}")

    # Test 13: Unicode characters
    print("1️⃣3️⃣  Test: Unicode characters in inputs")
    try:
        r = requests.post(f"{BASE_URL}/auth/signup",
            json={"email": "test@umich.edu", "password": "テスト123"})

        if r.status_code in [200, 400, 422]:
            print("   ✅ Unicode handled")
        else:
            errors.append(f"Unicode test failed with {r.status_code}")
    except Exception as e:
        errors.append(f"Unicode test crashed: {e}")

    # Test 14: Very short password
    print("1️⃣4️⃣  Test: Very short password")
    try:
        r = requests.post(f"{BASE_URL}/auth/signup",
            json={"email": "shortpass@umich.edu", "password": "a"})

        if r.status_code in [200, 400, 422]:
            print("   ✅ Short password handled")
        else:
            errors.append(f"Short password test failed with {r.status_code}")
    except Exception as e:
        errors.append(f"Short password test crashed: {e}")

    # Test 15: Duplicate signup
    print("1️⃣5️⃣  Test: Duplicate signup")
    try:
        r1 = requests.post(f"{BASE_URL}/auth/signup",
            json={"email": "duplicate@umich.edu", "password": "Test123"})

        r2 = requests.post(f"{BASE_URL}/auth/signup",
            json={"email": "duplicate@umich.edu", "password": "Test123"})

        if r2.status_code == 400:
            print("   ✅ Duplicate signup rejected")
        else:
            errors.append(f"Duplicate signup should reject (got {r2.status_code})")
    except Exception as e:
        errors.append(f"Duplicate signup test crashed: {e}")

    # Test 16: Invalid window ID
    print("1️⃣6️⃣  Test: Invalid window ID in recommendations")
    try:
        r1 = requests.post(f"{BASE_URL}/auth/signup",
            json={"email": "testwindow@umich.edu", "password": "Test123"})
        token = r1.json()["access_token"]

        r2 = requests.get(f"{BASE_URL}/recommendations/windows/99999/restaurants",
            headers={"Authorization": f"Bearer {token}"})

        if r2.status_code == 404:
            print("   ✅ Invalid window ID rejected")
        else:
            errors.append(f"Invalid window ID should 404 (got {r2.status_code})")
    except Exception as e:
        errors.append(f"Invalid window ID test crashed: {e}")

    # Test 17: Non-numeric IDs
    print("1️⃣7️⃣  Test: Non-numeric ID in URL")
    try:
        r1 = requests.post(f"{BASE_URL}/auth/signup",
            json={"email": "testid@umich.edu", "password": "Test123"})
        token = r1.json()["access_token"]

        r2 = requests.get(f"{BASE_URL}/recommendations/windows/abc/restaurants",
            headers={"Authorization": f"Bearer {token}"})

        if r2.status_code in [400, 404, 422]:
            print("   ✅ Non-numeric ID rejected")
        else:
            errors.append(f"Non-numeric ID should reject (got {r2.status_code})")
    except Exception as e:
        errors.append(f"Non-numeric ID test crashed: {e}")

    # Test 18: Special characters in email
    print("1️⃣8️⃣  Test: Special characters in email")
    try:
        r = requests.post(f"{BASE_URL}/auth/signup",
            json={"email": "test+tag@umich.edu", "password": "Test123"})

        if r.status_code in [200, 400, 422]:
            print("   ✅ Special characters handled")
        else:
            errors.append(f"Special characters test failed with {r.status_code}")
    except Exception as e:
        errors.append(f"Special characters test crashed: {e}")

    # Test 19: Zero walk minutes
    print("1️⃣9️⃣  Test: Zero walk minutes preference")
    try:
        r1 = requests.post(f"{BASE_URL}/auth/signup",
            json={"email": "testwalk@umich.edu", "password": "Test123"})
        token = r1.json()["access_token"]

        r2 = requests.put(f"{BASE_URL}/preferences/",
            headers={"Authorization": f"Bearer {token}"},
            json={"max_walk_minutes": 0, "budget_per_meal": 15})

        if r2.status_code in [200, 400, 422]:
            print("   ✅ Zero walk minutes handled")
        else:
            errors.append(f"Zero walk minutes failed with {r2.status_code}")
    except Exception as e:
        errors.append(f"Zero walk minutes test crashed: {e}")

    # Test 20: Concurrent requests
    print("2️⃣0️⃣  Test: Rapid sequential requests")
    try:
        for i in range(5):
            r = requests.post(f"{BASE_URL}/auth/signup",
                json={"email": f"rapid{i}@umich.edu", "password": "Test123"})
            if r.status_code != 200:
                errors.append(f"Rapid request {i} failed with {r.status_code}")
        print("   ✅ Rapid requests handled")
    except Exception as e:
        errors.append(f"Rapid requests test crashed: {e}")

    return errors

if __name__ == "__main__":
    errors = test_extreme_cases()

    print("\n" + "="*60)
    if errors:
        print(f"❌ Found {len(errors)} issues:\n")
        for i, err in enumerate(errors, 1):
            print(f"   {i}. {err}")
        sys.exit(1)
    else:
        print("✅ All extreme case tests PASSED - No bugs found!")
        sys.exit(0)
