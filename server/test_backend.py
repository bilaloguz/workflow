#!/usr/bin/env python3
"""
Test script to verify backend server configuration and JWT setup.
"""

import sys
import os
import requests
import json

# Add the server directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings

def test_backend():
    base_url = "http://127.0.0.1:9876"
    
    print("🔍 Testing backend server accessibility...")
    
    try:
        # Test if server is running
        response = requests.get(f"{base_url}/docs", timeout=5)
        if response.status_code == 200:
            print("✅ Backend server is accessible at /docs")
        else:
            print(f"⚠️  Backend responded with status: {response.status_code}")
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to backend server. Is it running on port 9876?")
        return
    except Exception as e:
        print(f"❌ Error connecting to backend: {e}")
        return
    
    print(f"\n🔐 JWT Configuration:")
    print(f"   Secret: {settings.get_secret}")
    print(f"   Algorithm: {settings.jwt_algorithm}")
    print(f"   Token expires: {settings.access_token_expires}")
    
    # Test login endpoint
    print(f"\n🔑 Testing login endpoint...")
    try:
        login_data = {
            "username": "admin",
            "password": "admin123"
        }
        
        # Use form data as expected by FastAPI OAuth2PasswordRequestForm
        response = requests.post(
            f"{base_url}/auth/login",
            data=login_data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=10
        )
        
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Login successful!")
            print(f"   Token: {data.get('access_token', '')[:20]}...")
        else:
            print(f"   ❌ Login failed")
            
    except Exception as e:
        print(f"   ❌ Error testing login: {e}")

if __name__ == "__main__":
    test_backend()



