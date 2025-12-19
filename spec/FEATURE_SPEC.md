# F1 Race Replay - Feature Specification

## Data Availability Summary

### Available Telemetry Data (FastF1 + OpenF1)

| Field | Available | Type | Notes |
|-------|-----------|------|-------|
| Speed | ✅ | float | km/h |
| RPM | ✅ | float | Engine RPM |
| Gear | ✅ | int | 1-8 |
| Throttle | ✅ | float | 0-100% |
| Brake | ✅ | bool/float | On/Off or 0-100% |
| DRS | ✅ | int | 0-14 (10+ = active) |
| X, Y, Z | ✅ | float | World coordinates |
| Distance | ✅ | float | Lap distance (meters) |
| RelativeDistance | ✅ | float | 0-1 lap progress |
| DistanceToDriverAhead | ✅ | float | Gap in meters |
| DriverAhead | ✅ | string | Driver code ahead |
| Sector Times | ✅ | float | Via laps endpoint |
| Weather | ✅ | mixed | Temp, humidity, wind, rain |
| Race Control | ✅ | string | Flags, messages |
| Team Radio | ✅ | URL | Audio file links (OpenF1) |
| **Steering Wheel Angle** | ❌ | N/A | **NOT AVAILABLE - Removed from UI** |

---

## Implementable Features (Priority Order)

### 🟢 HIGH PRIORITY - Ready Now

| # | Feature | Data Source | Effort |
|---|---------|-------------|--------|
| 1 | **Team Radio Integration** | OpenF1 `team_radio` endpoint | Medium |
| 2 | **Enhanced Leaderboard Intervals** | `DistanceToDriverAhead`, timing | Low |
| 3 | **Micro-Sector Timing Display** | Sector times from laps | Medium |
| 4 | **Race Playback UI Buttons** | Existing controls | Low |
| 5 | **Championship Standings UI** | Existing data functions | Low |
| 6 | **Driver Comparison Mode** | Two drivers telemetry | Medium |

### 🟡 MEDIUM PRIORITY

| # | Feature | Data Source | Effort |
|---|---------|-------------|--------|
| 7 | **Ghost Driver Qualifying** | Qualifying telemetry | High |
| 8 | **Track Battle View** | Two drivers, sector times | High |
| 9 | **Pit Stop Visualization** | OpenF1 `pit` endpoint | Medium |
| 10 | **Stint/Tyre Strategy View** | OpenF1 `stints` endpoint | Medium |

### 🔵 FUTURE / NICE-TO-HAVE

| # | Feature | Notes |
|---|---------|-------|
| 11 | Dynamic Engine Audio | Modulate by RPM/Throttle |
| 12 | Auto-Highlights | Detect overtakes from position changes |
| 13 | Overtake Probability | Statistical model |

---

## Feature Details

### 1. Team Radio Integration

**Description**: Display and optionally play team radio clips during replay

**Data Source**: OpenF1 API
```
GET https://api.openf1.org/v1/team_radio?session_key={key}&driver_number={num}
```

**Response**:
```json
{
  "driver_number": 1,
  "date": "2024-03-02T15:23:45",
  "recording_url": "https://livetiming.formula1.com/..."
}
```

**Implementation**:
1. Fetch team radio data for session on load
2. Create `TeamRadioComponent` to display notifications
3. Show "RADIO" indicator when clip is available
4. Optional: Play audio via pygame/sounddevice

---

### 2. Enhanced Leaderboard Intervals

**Current**: Basic gap strings
**Enhanced**:
- Color-coded gap changes (green = closing, red = extending)
- Gap trend arrow (↑↓→)
- DRS window indicator (< 1 second)
- Pit delta indicator

---

### 3. Micro-Sector Timing Display

**Description**: Show sector times with purple/green/yellow indicators

**Data Available**:
- `Sector1Time`, `Sector2Time`, `Sector3Time`
- `SpeedI1`, `SpeedI2`, `SpeedFL`, `SpeedST`

**Display**:
- Purple = Session best
- Green = Personal best
- Yellow = Slower than personal best

---

### 4. Race Playback UI Buttons

**Description**: Visual buttons for playback controls

**Components**:
- Play/Pause button
- Rewind/Forward buttons
- Speed selector (0.5x, 1x, 2x, 4x)
- Flash animation on keyboard trigger

---

### 5. Championship Standings UI

**Description**: Live projected championship points

**Data**: Already available via `get_championship_standings()`

**Display**:
- Current standing
- Projected points based on position
- Points change indicator

---

### 6. Driver Comparison Mode

**Description**: Select two drivers, show telemetry comparison

**Implementation**:
1. Select two drivers on leaderboard
2. Press [C] to open comparison view
3. Show distance-aligned:
   - Speed traces
   - Throttle/Brake overlays
   - Time delta graph

---

## Implementation Roadmap

### Phase 1 (Next)
1. ✅ Remove non-functional steering code
2. 🔨 Implement Team Radio fetching from OpenF1
3. 🔨 Add TeamRadioComponent
4. 🔨 Enhance interval display with trends

### Phase 2
5. 🔨 Add sector timing display
6. 🔨 Create playback UI buttons
7. 🔨 Add championship standings component

### Phase 3
8. 🔨 Driver comparison mode
9. 🔨 Ghost driver overlay
10. 🔨 Track battle view

---

## Notes

- **Steering Data**: Investigated FastF1 and OpenF1 - neither provides steering wheel angle. This is proprietary data not included in F1's live timing feed. Removed from UI.
- **Team Radio**: OpenF1 provides audio URLs that can be played/downloaded
- **OpenF1 Rate Limits**: Need date filters when fetching car_data/location

---

*Generated: 2025-12-19*
