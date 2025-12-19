#!/usr/bin/env python3
"""
Deep dive into FastF1 data to check car_data structure and look for steering data
"""
import fastf1
import pandas as pd
import os

# Enable cache
cache_dir = os.path.expanduser('~/.fastf1-cache')
if not os.path.exists(cache_dir):
    os.makedirs(cache_dir)
fastf1.Cache.enable_cache(cache_dir)

def deep_inspect_car_data(year, round_num, session_type='R'):
    """Deep inspection of car_data structure"""
    print(f"\n{'='*70}")
    print(f"DEEP INSPECTION: {year} Round {round_num} - Session: {session_type}")
    print('='*70)

    session = fastf1.get_session(year, round_num, session_type)
    session.load(telemetry=True)

    # car_data is a dict keyed by driver number
    print("\n🏎️ CAR DATA STRUCTURE:")
    print("-" * 50)

    car_data = session.car_data
    print(f"Type: {type(car_data)}")
    print(f"Keys (driver numbers): {list(car_data.keys())[:5]}... ({len(car_data)} total)")

    # Inspect first driver's car data
    first_driver = list(car_data.keys())[0]
    driver_car_data = car_data[first_driver]

    print(f"\n📊 Car data for driver #{first_driver}:")
    print(f"  Type: {type(driver_car_data)}")

    if isinstance(driver_car_data, pd.DataFrame):
        print(f"  Shape: {driver_car_data.shape}")
        print(f"  Columns ({len(driver_car_data.columns)}):")
        for col in driver_car_data.columns:
            dtype = driver_car_data[col].dtype
            sample = driver_car_data[col].iloc[0] if len(driver_car_data) > 0 else "N/A"
            print(f"    • {col:25} | dtype: {str(dtype):15} | sample: {sample}")

        # Look for any steering-like data
        print("\n🔍 Searching for steering-related data...")
        for col in driver_car_data.columns:
            if any(x in col.lower() for x in ['steer', 'wheel', 'angle', 'rotation']):
                print(f"  ✅ Found: {col}")
    else:
        print(f"  Content: {driver_car_data}")

    # Inspect pos_data
    print("\n📍 POSITION DATA STRUCTURE:")
    print("-" * 50)
    pos_data = session.pos_data
    print(f"Type: {type(pos_data)}")

    first_driver_pos = pos_data[first_driver]
    if isinstance(first_driver_pos, pd.DataFrame):
        print(f"  Columns: {list(first_driver_pos.columns)}")
        for col in first_driver_pos.columns:
            dtype = first_driver_pos[col].dtype
            print(f"    • {col:15} | dtype: {str(dtype)}")

    # Check laps columns
    print("\n🏁 LAPS DATA COLUMNS:")
    print("-" * 50)
    print(f"Columns ({len(session.laps.columns)}):")
    for col in session.laps.columns:
        print(f"  • {col}")

    # Check what telemetry columns FastF1 officially supports
    print("\n📖 CHECKING FASTF1 DOCUMENTATION/CONSTANTS:")
    print("-" * 50)
    try:
        from fastf1.core import Telemetry
        if hasattr(Telemetry, 'TELEMETRY_FREQUENCY'):
            print(f"  Telemetry frequency: {Telemetry.TELEMETRY_FREQUENCY}")
        # Check what columns are expected
        if hasattr(Telemetry, '_CHANNELS'):
            print(f"  Expected channels: {Telemetry._CHANNELS}")
    except Exception as e:
        print(f"  Error: {e}")


def check_openf1_api():
    """Check what data OpenF1 API provides (free, open API)"""
    print("\n" + "="*70)
    print("CHECKING OPENF1 API (ALTERNATIVE DATA SOURCE)")
    print("="*70)

    import urllib.request
    import json

    # OpenF1 API - free, open API for F1 data
    # https://openf1.org/

    print("\n📡 OpenF1 API endpoints to check:")

    endpoints = [
        ("Car Data", "https://api.openf1.org/v1/car_data?session_key=latest&driver_number=1"),
        ("Location", "https://api.openf1.org/v1/location?session_key=latest&driver_number=1"),
        ("Sessions", "https://api.openf1.org/v1/sessions?year=2024"),
    ]

    for name, url in endpoints:
        print(f"\n🔗 {name}: {url}")
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'F1-Race-Replay-Test'})
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode())
                if isinstance(data, list) and len(data) > 0:
                    print(f"  ✅ Response: {len(data)} records")
                    print(f"  📊 Fields available: {list(data[0].keys())}")

                    # Check for steering
                    if 'steer' in str(data[0].keys()).lower():
                        print("  🎯 STEERING DATA FOUND!")
                    else:
                        print("  ❌ No steering field in response")

                    # Show sample
                    print(f"  📝 Sample record: {data[0]}")
                else:
                    print(f"  Response: {data}")
        except Exception as e:
            print(f"  ❌ Error: {e}")


def check_ergast_api():
    """Check Ergast API capabilities"""
    print("\n" + "="*70)
    print("CHECKING ERGAST API")
    print("="*70)

    import urllib.request
    import json

    url = "https://ergast.com/api/f1/current/last/results.json"
    print(f"\n🔗 Endpoint: {url}")

    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'F1-Race-Replay-Test'})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            print("  ✅ Connected to Ergast API")
            print("  Note: Ergast provides race results, standings, etc. but NOT telemetry data")
    except Exception as e:
        print(f"  ❌ Error: {e}")


if __name__ == "__main__":
    # Deep inspection of FastF1 data
    deep_inspect_car_data(2024, 1, 'R')

    # Check alternative APIs
    check_openf1_api()
    check_ergast_api()

    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    print("""
Available telemetry data from FastF1:
  ✅ Speed, RPM, Gear, Throttle, Brake, DRS
  ✅ X, Y, Z positions
  ✅ Distance, RelativeDistance
  ✅ Weather data (temp, humidity, wind, rain)
  ✅ Race control messages
  ❌ Steering wheel angle - NOT AVAILABLE

OpenF1 API may provide additional data - checking above...
""")
