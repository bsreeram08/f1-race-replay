#!/usr/bin/env python3
"""
Check OpenF1 API for steering data
"""
import urllib.request
import json

def fetch_openf1(endpoint, params=None):
    """Fetch data from OpenF1 API"""
    base_url = "https://api.openf1.org/v1"
    url = f"{base_url}/{endpoint}"
    if params:
        url += "?" + "&".join([f"{k}={v}" for k, v in params.items()])

    print(f"\n🔗 Fetching: {url}")
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'F1-Race-Replay'})
        with urllib.request.urlopen(req, timeout=15) as response:
            return json.loads(response.read().decode())
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return None


# Get a valid session key first
print("="*70)
print("OPENF1 API - CHECKING FOR STEERING DATA")
print("="*70)

# Get recent sessions
sessions = fetch_openf1("sessions", {"year": 2024, "session_type": "Race"})
if sessions and len(sessions) > 0:
    # Use the most recent race
    recent_session = sessions[-1]
    session_key = recent_session['session_key']
    print(f"\n✅ Using session: {recent_session['location']} - {recent_session['session_name']}")
    print(f"   Session key: {session_key}")

    # Get car data for Verstappen (driver 1)
    print("\n" + "-"*50)
    print("📊 CAR DATA FIELDS:")
    print("-"*50)

    car_data = fetch_openf1("car_data", {
        "session_key": session_key,
        "driver_number": 1
    })

    if car_data and len(car_data) > 0:
        print(f"  ✅ Got {len(car_data)} car data records")
        print(f"\n  📋 Available fields:")
        for key, value in car_data[0].items():
            print(f"    • {key:25} = {value}")

        # Specifically check for steering
        if any('steer' in str(k).lower() for k in car_data[0].keys()):
            print("\n  🎯 STEERING DATA AVAILABLE!")
        else:
            print("\n  ❌ No steering data in car_data")

    # Check location data
    print("\n" + "-"*50)
    print("📍 LOCATION DATA FIELDS:")
    print("-"*50)

    location_data = fetch_openf1("location", {
        "session_key": session_key,
        "driver_number": 1
    })

    if location_data and len(location_data) > 0:
        print(f"  ✅ Got {len(location_data)} location records")
        print(f"\n  📋 Available fields:")
        for key, value in location_data[0].items():
            print(f"    • {key:25} = {value}")

    # Check all available endpoints
    print("\n" + "-"*50)
    print("📡 ALL OPENF1 API ENDPOINTS:")
    print("-"*50)

    endpoints = [
        "car_data",
        "drivers",
        "intervals",
        "laps",
        "location",
        "meetings",
        "pit",
        "position",
        "race_control",
        "sessions",
        "stints",
        "team_radio",
        "weather"
    ]

    print("\nEndpoints with sample data structure:")
    for ep in endpoints:
        data = fetch_openf1(ep, {"session_key": session_key, "driver_number": 1})
        if data and len(data) > 0:
            fields = list(data[0].keys())
            print(f"\n  {ep}:")
            for f in fields:
                print(f"    • {f}")
        else:
            print(f"\n  {ep}: No data or error")

print("\n" + "="*70)
print("CONCLUSION")
print("="*70)
