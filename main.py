from src.f1_data import (
    get_race_telemetry, enable_cache, get_circuit_rotation, 
    load_session, get_quali_telemetry, list_rounds, list_sprints,
    get_available_years, get_session_summary, get_event_list,
    load_session_minimal, get_track_layout_telemetry
)
from src.arcade_replay import run_arcade_replay
from src.interfaces.track_battle import run_track_battle
from src.interfaces.qualifying import run_qualifying_replay
import sys
import multiprocessing


def main(year=None, round_number=None, playback_speed=1, session_type='R'):
    # Enable cache for fastf1
    enable_cache()

    print(f"\n🚀 Fetching session info for F1 {year} Round {round_number}...")
    # Load minimal info first to get the window open fast
    session = load_session_minimal(year, round_number, session_type)

    print(f"✅ Loaded session: {session.event['EventName']} - {session.event['RoundNumber']} - {session_type}")

    # Display session summary (results are available in minimal load)
    summary = get_session_summary(session)
    print(summary)

    # Check for track battle mode
    if "--track-battle" in sys.argv:
        if "--driver1" in sys.argv and "--driver2" in sys.argv:
            driver1_idx = sys.argv.index("--driver1") + 1
            driver2_idx = sys.argv.index("--driver2") + 1
            driver1 = sys.argv[driver1_idx].upper()
            driver2 = sys.argv[driver2_idx].upper()

            run_track_battle(session, driver1, driver2,
                             playback_speed=playback_speed)
        else:
            print("Error: --track-battle requires --driver1 and --driver2 arguments")
            print(
                "Example: python main.py --year 2024 --round 6 --track-battle --driver1 VER --driver2 LEC")
        return

    if session_type == 'Q' or session_type == 'SQ':
        # For qualifying, we still use the old way for now as it has its own logic, 
        # but we could also optimize it similarly if needed.
        qualifying_session_data = get_quali_telemetry(session, session_type=session_type)
        title = f"{session.event['EventName']} - {'Sprint Qualifying' if session_type == 'SQ' else 'Qualifying Results'}"
        run_qualifying_replay(session=session, data=qualifying_session_data, title=title)
    else:
        # For Race/Sprint, we load the track layout first (one lap) then open window
        print("Fetching track layout...")
        example_lap = get_track_layout_telemetry(session)
        
        if example_lap is None:
            print("Warning: Could not fetch track layout telemetry. Replay might not show track.")

        drivers = session.drivers
        circuit_rotation = get_circuit_rotation(session)
        chart = "--chart" in sys.argv

        # Open window with minimal data; telemetry will load in background
        run_arcade_replay(
            session=session,
            track_statuses=[],  # will be loaded in background
            example_lap=example_lap,
            drivers=drivers,
            playback_speed=1.0,
            driver_colors={},  # will be loaded in background
            title=f"{session.event['EventName']} - {'Sprint' if session_type == 'S' else 'Race'}",
            total_laps=getattr(session, 'total_laps', None),
            circuit_rotation=circuit_rotation,
            chart=chart,
            session_type=session_type
        )

if __name__ == "__main__":
    multiprocessing.freeze_support()
    # Interactive mode if no arguments provided or --gui flag is present
    if len(sys.argv) == 1 or "--gui" in sys.argv:
        # If they provided some args but also --gui, we should probably still launch the GUI
        # unless it's just a way to say "enable gui features". 
        # But anyway, the user asked for "ask in UI" if no args.
        
        try:
            from src.interfaces.launcher import run_launcher
            year, round_number, session_type = run_launcher()
            if year and round_number and session_type:
                main(year, round_number, 1, session_type=session_type)
            sys.exit(0)
        except Exception as e:
            # If they actually wanted the CLI or if GUI failed
            if "--gui" in sys.argv and len(sys.argv) == 2:
                 print(f"GUI Launcher failed to start: {e}")
            
            try:
                import questionary
                # Only show the welcome message if we are truly interactive
                if sys.stdin.isatty():
                    print("\n🏎️  Welcome to F1 Race Replay! 🏎️\n")
                    
                    # Select Year
                    years = [str(y) for y in get_available_years()]
                    year_str = questionary.select(
                        "Select Year:",
                        choices=years,
                        style=questionary.Style([('pointer', 'fg:#ff0000 bold')])
                    ).ask()
                    if not year_str: sys.exit(0)
                    year = int(year_str)
                    
                    # Select Event
                    events = get_event_list(year)
                    event_choices = [f"Round {r}: {name}" for r, name in events]
                    selected_event_str = questionary.select(
                        "Select Event:",
                        choices=event_choices
                    ).ask()
                    if not selected_event_str: sys.exit(0)
                    round_number = int(selected_event_str.split(":")[0].replace("Round ", ""))
                    
                    # Select Session Type
                    session_choices = [
                        questionary.Choice("Race", "R"),
                        questionary.Choice("Qualifying", "Q"),
                        questionary.Choice("Sprint", "S"),
                        questionary.Choice("Sprint Qualifying", "SQ")
                    ]
                    session_type = questionary.select(
                        "Select Session:",
                        choices=session_choices
                    ).ask()
                    if not session_type: sys.exit(0)
                    
                    main(year, round_number, 1, session_type=session_type)
                    sys.exit(0)
                else:
                    print(f"Error: GUI failed and no interactive terminal detected: {e}")
                    sys.exit(1)
            except Exception as cli_e:
                if len(sys.argv) == 1:
                    print(f"An error occurred: {cli_e}")
                # if they had args, we might want to continue to arg parsing
                if len(sys.argv) == 1:
                    sys.exit(1)

    # Argument parsing
    year = int(sys.argv[sys.argv.index("--year") + 1]) if "--year" in sys.argv else 2025
    round_number = int(sys.argv[sys.argv.index("--round") + 1]) if "--round" in sys.argv else 12

    if "--list-rounds" in sys.argv:
        list_rounds(year)
    elif "--list-sprints" in sys.argv:
        list_sprints(year)
    else:
        session_type = 'SQ' if "--sprint-qualifying" in sys.argv else ('S' if "--sprint" in sys.argv else ('Q' if "--qualifying" in sys.argv else 'R'))
        main(year, round_number, 1, session_type=session_type)
