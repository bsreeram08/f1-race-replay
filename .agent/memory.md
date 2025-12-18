# F1 Race Replay - Project Memory

## Project Overview
An interactive Formula 1 race visualization and data analysis tool built with Python using FastF1 for data and Arcade for rendering.

## Architecture

### Entry Point
- **`main.py`**: Entry point that handles session loading and starts the replay
  - Interactive mode with `questionary` for CLI selection
  - Supports command-line arguments: `--year`, `--round`, `--sprint`, `--qualifying`, `--list-rounds`, `--list-sprints`
  - Loads minimal session data first, then opens window quickly while telemetry loads in background

### Core Modules

#### `src/f1_data.py` (1103 lines)
- **Data fetching & processing**: FastF1 integration, telemetry processing
- **Key functions**:
  - `enable_cache()` - Setup FastF1 cache
  - `load_session()` / `load_session_minimal()` - Load F1 session data
  - `get_race_telemetry()` - Get full race telemetry with multiprocessing
  - `get_quali_telemetry()` - Get qualifying session telemetry
  - `get_track_layout_telemetry()` - Quick track layout for initial render
  - `get_driver_colors()`, `get_circuit_rotation()`
  - `get_championship_standings()` - Get standings before the session
  - `calculate_points_for_position()` - Championship points calculation
- **Constants**: 
  - `FPS = 25`, `DT = 1/FPS`
  - `RACE_POINTS`, `SPRINT_POINTS`, `FASTEST_LAP_BONUS`

#### `src/arcade_replay.py` (27 lines)
- Simple wrapper that creates F1RaceReplayWindow and runs arcade

#### `src/ui_components.py` (1248 lines)
- **UI Components**:
  - `BaseComponent` - Base class with `on_resize()`, `draw()`, `on_mouse_press()`
  - `LegendComponent` - Shows keyboard controls legend with icons
  - `WeatherComponent` - Weather info display (temp, humidity, wind, rainfall)
  - `LeaderboardComponent` - Live driver positions with colors
  - `LapTimeLeaderboardComponent` - Qualifying lap times display
  - `QualifyingSegmentSelectorComponent` - Modal for Q1/Q2/Q3 selection
  - `DriverInfoComponent` - Selected driver telemetry (speed, gear, DRS, lap)
  - `RaceProgressBarComponent` - Timeline with event markers (DNF, flags, laps)
  - `RaceInfoComponent` - Display country, track, year, round (toggleable fields)
  - `build_track_from_example_lap()` - Build track geometry
  - `plotDRSzones()` - Draw DRS zones on track
  - `extract_race_events()` - Extract events for progress bar

### Interfaces

#### `src/interfaces/race_replay.py` (598 lines)
- `F1RaceReplayWindow` - Main race replay window
- Features:
  - Track rendering with proper scaling & rotation
  - Driver position visualization
  - Background telemetry loading in thread
  - Components: Leaderboard, Weather, Legend, DriverInfo, RaceProgressBar, RaceInfo
  - Keyboard controls: SPACE (pause), ←/→ (rewind/forward), ↑/↓ (speed), R (restart), D (DRS toggle)
  - Mouse interaction for driver selection

#### `src/interfaces/qualifying.py` (973 lines)
- `QualifyingReplay` - Qualifying session replay
- Features:
  - Lap time leaderboard
  - Telemetry visualization (speed, gear, throttle, brake over distance)
  - Segment selector modal (Q1/Q2/Q3)
  - Background telemetry loading with local caching

### Libraries

#### `src/lib/tyres.py`
- Tyre compound mapping (SOFT=0, MEDIUM=1, HARD=2, INTERMEDIATE=3, WET=4)
- `get_tyre_compound_int()`, `get_tyre_compound_str()`

#### `src/lib/time.py`
- `format_time()` - Seconds to MM:SS.sss
- `parse_time_string()` - Parse various time string formats

### Assets
- `images/controls/` - Arrow icons for controls
- `images/tyres/` - Tyre compound images
- `images/weather/` - Weather condition icons
- `resources/preview.png` - Preview screenshot
- `computed_data/` - Cached computed telemetry data

## Current Features (Our Implementation)

1. **Race Replay Visualization**
   - Real-time driver positions on rendered track
   - Responsive window resizing with proper scaling
   - DRS zones visualization
   - Driver telemetry insights (speed, gear, DRS, lap)

2. **Leaderboard**
   - Live positions with tyre compounds
   - Driver status (OUT marking for retired)
   - Click to select driver

3. **Playback Controls**
   - Pause/Resume (SPACE)
   - Rewind/FastForward (←/→)
   - Speed adjustment (↑/↓, keys 1-4)
   - Speed presets: 0.5x, 1x, 2x, 4x

4. **Race Progress Bar**
   - Visual timeline with event markers
   - DNF markers (red X)
   - Flag markers (red/yellow)
   - Click to seek
   - Hover tooltips

5. **Qualifying Session Support**
   - Q1/Q2/Q3 segment selection
   - Lap time comparison
   - Telemetry visualization (speed, gear, throttle, brake)
   - Sprint Qualifying support

6. **Weather Display**
   - Temperature, humidity, wind, rainfall
   - Weather icons

7. **Race Info Component**
   - Country, track name, year, round
   - Toggleable individual fields

8. **Championship Points Tracking**
   - `get_championship_standings()` function
   - Points calculation for race/sprint positions
   - Fastest lap bonus support

9. **Session Support**
   - Race (R)
   - Sprint (S)
   - Qualifying (Q)
   - Sprint Qualifying (SQ)

10. **Performance Optimizations**
    - Background telemetry loading
    - Minimal session load for fast window open
    - Computed data caching
    - Multiprocessing for telemetry processing
    - Optimized `arcade.Text` rendering for all UI elements

11. **Modern Glassmorphism UI (New)**
    - Premium translucent interface style via `GlassPanel`
    - High-fidelity `ModernHUD` with dynamic flag status (Yellow, SC, VSC, Red)
    - Toggleable `RaceControlComponent` dialogue box
    - Integrated full-screen Help Overlay (`H` or `[?] HELP` button)
    - Interactive driver selection from map and live leaderboard

---

## Upstream PRs Analysis (December 2025)

### High Priority Features (We Should Implement)

#### PR #78: Ghost Driver Qualifying Comparison
- **Feature**: Overlay telemetry from two drivers for qualifying comparison
- **Similar to**: "Ghost Car" feature in F1 broadcast analysis
- **Use case**: Visualize racing lines and braking points differences
- **Status**: We DON'T have this

#### PR #76: Compare Two Drivers Mode
- **Feature**: Select two drivers on leaderboard during race, press [C] to open telemetry comparison
- **Details**: Distance-based alignment for accurate comparison
- **Shows**: Speed, Throttle, Brake, Time Delta
- **Status**: We DON'T have this (related to roadmap "Comparison Tools")

#### PR #74: Race Playback Controls with UI Buttons
- **Feature**: RaceControlsComponent with visual buttons (play/pause, rewind, forward, speed)
- **Details**: 
  - Visual flash feedback when triggered by keyboard
  - Separated tooltip from RaceProgressBar
  - Button images in PR
- **Status**: We have keyboard controls but NOT visual UI buttons

#### PR #69: Track Battle
- **Feature**: Visualize 2 drivers head-to-head on track
- **Shows**: Lap time, sector times, current lap time
- **Details**: Sector markers for better visualization
- **Status**: We DON'T have this

#### PR #61: Live Championship Positions View
- **Feature**: ChampionshipStandingsComponent showing live projected points
- **Details**:
  - Projected points based on current position
  - Previous total points displayed
  - Fastest lap bonus tracking (GP only)
  - Dynamically resizes based on DriverInfoComponent visibility
- **Status**: We have the data functions but NOT the UI component

### Medium Priority Features

#### PR #75: Details Board
- **Feature**: Display country, track name, year, round in GUI
- **Status**: WE HAVE THIS as RaceInfoComponent

#### PR #73: More Visual Driver Selection
- **Feature**: More intuitive driver selection for racetrack
- **Status**: Worth reviewing for UX improvements

#### PR #70: Driver Abbreviations for Colorblind Accessibility
- **Feature**: Display driver abbreviations for accessibility
- **Status**: We show driver codes, but accessibility could be improved

### Lower Priority / Cleanup

#### PR #72: Cleanup - argparse conversion
- **Feature**: Clean up CLI with argparse
- **Status**: We use direct sys.argv parsing

#### PR #56: Remove duplicated imports
- **Feature**: Code cleanup
- **Status**: Should review our imports

#### PR #55: sys.exit(0) fix
- **Feature**: Exit after --list-rounds/--list-sprints
- **Status**: Check if we have this issue

#### PR #52: DNF fix & UI improvements
- **Status**: Review the specific fixes

#### PR #49: pyproject.toml
- **Feature**: Modern Python packaging
- **Status**: We use requirements.txt

#### PR #47: Last Lap Time and Interval Gaps
- **Feature**: Enhanced leaderboard data
- **Status**: Could enhance our LeaderboardComponent

#### PR #42: GUI Main Menu
- **Feature**: Pre-menu GUI
- **Status**: We have questionary CLI, could add GUI

#### PR #41: CLI Speed Control improvements
- **Feature**: Better speed control and error handling
- **Status**: Review for improvements

#### PR #37: Separating GP Selection GUI
- **Feature**: Modular GUI components
- **Status**: Architecture improvement

#### PR #31: Race Control Messages
- **Feature**: Display race control messages
- **Status**: We DON'T have this

#### PR #30: Limit playback speed to valid presets
- **Feature**: Speed range constraints
- **Status**: Check our implementation

#### PR #27: Driver's Team in Info Panel
- **Feature**: Show team name in driver info
- **Status**: We could add this to DriverInfoComponent

#### PR #24: Matplotlib import fix
- **Feature**: Lazy import and fallback colors
- **Status**: Check if we have similar issues

---

## Implementation Recommendations

### Quick Wins (Can implement without major refactoring)
1. **Driver's Team in Info Panel** (PR #27) - Simple addition to DriverInfoComponent
2. **Playback speed presets validation** (PR #30)
3. **sys.exit after list commands** (PR #55)
4. **Import cleanup** (PR #56)

### Medium Effort Features
1. **Race Playback UI Buttons** (PR #74) - New component, existing patterns
2. **Championship Standings Component** (PR #61) - We have data, need UI
3. **Race Control Messages** (PR #31) - New component

### Larger Features (Roadmap)

#### Phase 1: High Fidelity Feedback & Automation
1. **Director Mode**: Automatic camera panning and zooming to follow the leader or closest battle.
2. **Digital Steering Wheel**: Real-time driver dashboard showing Gear, RPM, Throttle, and Brake percentages when a driver is selected.
3. **Micro-Sector Timing**: Display Purple/Green/Yellow sector delta indicators on the track map and leaderboard.

#### Phase 2: Immersive Audio & Media
1. **Dynamic Engine Audio**: Synthetic engine sounds modulated by real-time telemetry (RPM/Throttle).
2. **Team Radio Integration**: Visual and audio playback of team radio clips synced with session time.
3. **Auto-Highlights Generator**: A post-race summary mode that jumps to the most significant overtakes and incidents.

#### Phase 3: Strategy & Advanced Analytics
1. **Tire Life Prediction**: Predictive model for tire degradation and pit stop windows based on historic lap times.
2. **Overtake Probability**: Live head-to-head battle indicators using interval and tire wear data.
3. **Qualifying Ghost Mode**: Full overlay comparison of two driver laps with synchronized telemetry traces.

---

## Known Issues (from README)
- Leaderboard inaccurate for first few corners
- Leaderboard affected by pit stops
- End-of-race leaderboard issues due to x,y position inaccuracies

## Previous Session (d9fb75e5)
- Fixed `TypeError: 'NoneType' object is not subscriptable` in `on_draw`
- Fixed background telemetry loading error when data not loaded

---

## File Summary

| File | Lines | Purpose |
|------|-------|---------|
| `main.py` | 117 | Entry point, CLI interface |
| `src/f1_data.py` | 1103 | Data fetching, telemetry processing |
| `src/arcade_replay.py` | 27 | Window wrapper |
| `src/ui_components.py` | 1248 | All UI components |
| `src/interfaces/race_replay.py` | 598 | Race replay window |
| `src/interfaces/qualifying.py` | 973 | Qualifying replay |
| `src/lib/tyres.py` | 18 | Tyre compound helpers |
| `src/lib/time.py` | 71 | Time formatting helpers |

---

*Last updated: 2025-12-18*
