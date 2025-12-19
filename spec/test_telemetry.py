#!/usr/bin/env python3
"""
Test script to check what telemetry data is available from FastF1
"""
import fastf1
import pandas as pd
import os

# Enable cache
cache_dir = os.path.expanduser('~/.fastf1-cache')
if not os.path.exists(cache_dir):
    os.makedirs(cache_dir)
fastf1.Cache.enable_cache(cache_dir)

def check_telemetry_columns(year, round_num, session_type='R'):
    """Check what columns are available in telemetry data"""
    print(f"\n{'='*60}")
    print(f"Checking telemetry for {year} Round {round_num} - Session: {session_type}")
    print('='*60)

    try:
        session = fastf1.get_session(year, round_num, session_type)
        session.load(telemetry=True)

        # Get laps from first driver
        if len(session.drivers) == 0:
            print("No drivers found")
            return

        driver_num = session.drivers[0]
        driver_info = session.get_driver(driver_num)
        driver_code = driver_info["Abbreviation"]

        print(f"\nDriver: {driver_code}")

        laps = session.laps.pick_drivers(driver_num)
        if laps.empty:
            print("No laps found")
            return

        # Get first lap telemetry
        first_lap = laps.iloc[0]
        telemetry = first_lap.get_telemetry()

        if telemetry is None or telemetry.empty:
            print("No telemetry data")
            return

        print(f"\n📊 All available telemetry columns ({len(telemetry.columns)}):")
        print("-" * 40)
        for col in sorted(telemetry.columns):
            dtype = telemetry[col].dtype
            sample = telemetry[col].iloc[0] if len(telemetry) > 0 else "N/A"
            non_null = telemetry[col].notna().sum()
            print(f"  • {col:25} | dtype: {str(dtype):15} | sample: {sample} | non-null: {non_null}/{len(telemetry)}")

        # Check specifically for steering-related columns
        print(f"\n🔍 Steering-related columns:")
        steering_cols = [col for col in telemetry.columns if 'steer' in col.lower() or 'wheel' in col.lower() or 'angle' in col.lower()]
        if steering_cols:
            for col in steering_cols:
                print(f"  ✅ Found: {col}")
                print(f"     Range: {telemetry[col].min()} to {telemetry[col].max()}")
                print(f"     Sample values: {telemetry[col].head(10).tolist()}")
        else:
            print("  ❌ No steering columns found")

        # Check car data (if available separately)
        print(f"\n🏎️ Car Data columns (if available):")
        try:
            car_data = session.car_data
            if car_data is not None and not car_data.empty:
                print(f"  Car data available with {len(car_data.columns)} columns:")
                for col in sorted(car_data.columns):
                    print(f"    • {col}")

                # Check for steering in car_data
                steering_car_cols = [col for col in car_data.columns if 'steer' in col.lower() or 'wheel' in col.lower()]
                if steering_car_cols:
                    print(f"\n  Steering in car_data:")
                    for col in steering_car_cols:
                        print(f"    ✅ {col}")
            else:
                print("  No car_data available")
        except Exception as e:
            print(f"  Error accessing car_data: {e}")

        # Check position data
        print(f"\n📍 Position Data (if available):")
        try:
            pos_data = session.pos_data
            if pos_data is not None and not pos_data.empty:
                print(f"  Position data available with {len(pos_data.columns)} columns:")
                for col in sorted(pos_data.columns):
                    print(f"    • {col}")
            else:
                print("  No pos_data available")
        except Exception as e:
            print(f"  Error accessing pos_data: {e}")

        return telemetry.columns.tolist()

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return []


def check_live_timing_data(year, round_num, session_type='R'):
    """Check what's available in the live timing data"""
    print(f"\n{'='*60}")
    print(f"Checking LIVE TIMING data for {year} Round {round_num}")
    print('='*60)

    try:
        session = fastf1.get_session(year, round_num, session_type)
        session.load(telemetry=True, messages=True)

        # List all available session attributes
        print("\n📡 Session attributes/data sources:")
        attrs = ['car_data', 'pos_data', 'laps', 'results', 'weather_data',
                 'race_control_messages', 'track_status', 'session_status',
                 'drivers', 'date', 'event']

        for attr in attrs:
            try:
                val = getattr(session, attr, None)
                if val is not None:
                    if hasattr(val, 'shape'):
                        print(f"  ✅ {attr}: {type(val).__name__} with shape {val.shape}")
                    elif hasattr(val, '__len__'):
                        print(f"  ✅ {attr}: {type(val).__name__} with {len(val)} items")
                    else:
                        print(f"  ✅ {attr}: {type(val).__name__}")
                else:
                    print(f"  ❌ {attr}: None")
            except Exception as e:
                print(f"  ⚠️ {attr}: Error - {e}")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    # Test with recent races
    print("\n" + "="*70)
    print(" FASTF1 TELEMETRY DATA INVESTIGATION")
    print("="*70)

    # Test 2024 race
    print("\n\n🏁 Testing 2024 Season (Recent)")
    check_telemetry_columns(2024, 1, 'R')  # 2024 Bahrain GP

    # Test 2023 race
    print("\n\n🏁 Testing 2023 Season")
    check_telemetry_columns(2023, 1, 'R')  # 2023 Bahrain GP

    # Test qualifying session too
    print("\n\n🏁 Testing Qualifying Session 2024")
    check_telemetry_columns(2024, 1, 'Q')

    # Check live timing data structure
    check_live_timing_data(2024, 1, 'R')

    print("\n\n" + "="*70)
    print(" INVESTIGATION COMPLETE")
    print("="*70)
