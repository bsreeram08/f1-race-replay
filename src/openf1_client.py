"""
OpenF1 API Client Module

This module provides integration with the OpenF1 API (https://api.openf1.org)
for fetching additional race data not available through FastF1, including:
- Team radio communications
- Interval/gap data
- Pit stop information

The client includes caching to avoid redundant API calls and helper functions
for aligning OpenF1 timestamps with FastF1 timeline data.
"""

import os
import json
import hashlib
import time as time_module
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any, Union
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode


# Default cache directory for OpenF1 data
DEFAULT_CACHE_DIR = os.path.expanduser('~/.openf1-cache')

# API configuration
OPENF1_BASE_URL = "https://api.openf1.org/v1"
DEFAULT_TIMEOUT = 30  # seconds
MAX_RETRIES = 3
RETRY_DELAY = 1  # seconds

# Session type mapping from FastF1 to OpenF1
SESSION_TYPE_MAP = {
    'R': 'Race',
    'Race': 'Race',
    'S': 'Sprint',
    'Sprint': 'Sprint',
    'Q': 'Qualifying',
    'Qualifying': 'Qualifying',
    'SQ': 'Sprint Qualifying',
    'Sprint Qualifying': 'Sprint Qualifying',
    'SS': 'Sprint Shootout',
    'Sprint Shootout': 'Sprint Shootout',
    'FP1': 'Practice 1',
    'Practice 1': 'Practice 1',
    'FP2': 'Practice 2',
    'Practice 2': 'Practice 2',
    'FP3': 'Practice 3',
    'Practice 3': 'Practice 3',
}


class OpenF1Error(Exception):
    """Base exception for OpenF1 client errors."""
    pass


class OpenF1APIError(OpenF1Error):
    """Exception raised when API request fails."""
    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class OpenF1CacheError(OpenF1Error):
    """Exception raised when cache operations fail."""
    pass


class OpenF1Cache:
    """
    Simple file-based cache for OpenF1 API responses.

    Caches API responses to disk to avoid redundant API calls.
    Cache entries are stored as JSON files with configurable expiration.
    """

    def __init__(self, cache_dir: str = DEFAULT_CACHE_DIR,
                 default_ttl: int = 86400):  # 24 hours default TTL
        """
        Initialize the cache.

        Args:
            cache_dir: Directory to store cache files
            default_ttl: Default time-to-live for cache entries in seconds
        """
        self.cache_dir = cache_dir
        self.default_ttl = default_ttl
        self._ensure_cache_dir()

    def _ensure_cache_dir(self) -> None:
        """Create cache directory if it doesn't exist."""
        if not os.path.exists(self.cache_dir):
            try:
                os.makedirs(self.cache_dir)
            except OSError as e:
                raise OpenF1CacheError(f"Failed to create cache directory: {e}")

    def _get_cache_key(self, endpoint: str, params: Dict[str, Any]) -> str:
        """
        Generate a unique cache key for an API request.

        Args:
            endpoint: API endpoint path
            params: Query parameters

        Returns:
            MD5 hash string used as cache filename
        """
        # Create a deterministic string from endpoint and sorted params
        key_data = f"{endpoint}:{json.dumps(params, sort_keys=True)}"
        return hashlib.md5(key_data.encode()).hexdigest()

    def _get_cache_path(self, cache_key: str) -> str:
        """Get the full file path for a cache entry."""
        return os.path.join(self.cache_dir, f"{cache_key}.json")

    def get(self, endpoint: str, params: Dict[str, Any]) -> Optional[Any]:
        """
        Retrieve cached data if available and not expired.

        Args:
            endpoint: API endpoint path
            params: Query parameters

        Returns:
            Cached data if valid, None otherwise
        """
        cache_key = self._get_cache_key(endpoint, params)
        cache_path = self._get_cache_path(cache_key)

        if not os.path.exists(cache_path):
            return None

        try:
            with open(cache_path, 'r') as f:
                cache_entry = json.load(f)

            # Check if cache has expired
            cached_time = cache_entry.get('cached_at', 0)
            ttl = cache_entry.get('ttl', self.default_ttl)

            if time_module.time() - cached_time > ttl:
                # Cache expired, remove it
                os.remove(cache_path)
                return None

            return cache_entry.get('data')

        except (json.JSONDecodeError, IOError, KeyError):
            # Invalid cache entry, remove it
            try:
                os.remove(cache_path)
            except OSError:
                pass
            return None

    def set(self, endpoint: str, params: Dict[str, Any], data: Any,
            ttl: Optional[int] = None) -> None:
        """
        Store data in cache.

        Args:
            endpoint: API endpoint path
            params: Query parameters
            data: Data to cache
            ttl: Time-to-live in seconds (uses default if not specified)
        """
        cache_key = self._get_cache_key(endpoint, params)
        cache_path = self._get_cache_path(cache_key)

        cache_entry = {
            'cached_at': time_module.time(),
            'ttl': ttl if ttl is not None else self.default_ttl,
            'endpoint': endpoint,
            'params': params,
            'data': data
        }

        try:
            with open(cache_path, 'w') as f:
                json.dump(cache_entry, f)
        except IOError as e:
            # Log but don't raise - caching is not critical
            print(f"Warning: Failed to cache data: {e}")

    def clear(self) -> int:
        """
        Clear all cached data.

        Returns:
            Number of cache entries removed
        """
        count = 0
        if os.path.exists(self.cache_dir):
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.json'):
                    try:
                        os.remove(os.path.join(self.cache_dir, filename))
                        count += 1
                    except OSError:
                        pass
        return count

    def clear_expired(self) -> int:
        """
        Remove expired cache entries.

        Returns:
            Number of expired entries removed
        """
        count = 0
        if os.path.exists(self.cache_dir):
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.json'):
                    filepath = os.path.join(self.cache_dir, filename)
                    try:
                        with open(filepath, 'r') as f:
                            cache_entry = json.load(f)

                        cached_time = cache_entry.get('cached_at', 0)
                        ttl = cache_entry.get('ttl', self.default_ttl)

                        if time_module.time() - cached_time > ttl:
                            os.remove(filepath)
                            count += 1
                    except (json.JSONDecodeError, IOError, OSError):
                        pass
        return count


class OpenF1Client:
    """
    Client for interacting with the OpenF1 API.

    Provides methods for fetching various types of F1 data including
    session information, team radio clips, interval data, and pit stops.

    Example usage:
        client = OpenF1Client()
        session_key = client.get_session_key(2024, 1, 'Race')
        radio_clips = client.get_team_radio(session_key)
        intervals = client.get_intervals(session_key)
        pit_stops = client.get_pit_stops(session_key)
    """

    def __init__(self, cache_dir: str = DEFAULT_CACHE_DIR,
                 timeout: int = DEFAULT_TIMEOUT,
                 use_cache: bool = True,
                 cache_ttl: int = 86400):
        """
        Initialize the OpenF1 client.

        Args:
            cache_dir: Directory for caching API responses
            timeout: Request timeout in seconds
            use_cache: Whether to use caching
            cache_ttl: Default cache time-to-live in seconds
        """
        self.base_url = OPENF1_BASE_URL
        self.timeout = timeout
        self.use_cache = use_cache

        if use_cache:
            self.cache = OpenF1Cache(cache_dir=cache_dir, default_ttl=cache_ttl)
        else:
            self.cache = None

    def _make_request(self, endpoint: str, params: Optional[Dict[str, Any]] = None,
                      use_cache: Optional[bool] = None) -> List[Dict[str, Any]]:
        """
        Make an HTTP request to the OpenF1 API.

        Args:
            endpoint: API endpoint (e.g., 'sessions', 'team_radio')
            params: Query parameters
            use_cache: Override instance cache setting for this request

        Returns:
            JSON response data (usually a list of records)

        Raises:
            OpenF1APIError: If the request fails after retries
        """
        params = params or {}
        should_cache = use_cache if use_cache is not None else self.use_cache

        # Check cache first
        if should_cache and self.cache:
            cached_data = self.cache.get(endpoint, params)
            if cached_data is not None:
                return cached_data

        # Build URL
        url = f"{self.base_url}/{endpoint}"
        if params:
            query_string = urlencode({k: v for k, v in params.items() if v is not None})
            url = f"{url}?{query_string}"

        # Make request with retries
        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                request = Request(
                    url,
                    headers={
                        'User-Agent': 'F1RaceReplay/1.0 (OpenF1Client)',
                        'Accept': 'application/json'
                    }
                )

                with urlopen(request, timeout=self.timeout) as response:
                    data = json.loads(response.read().decode('utf-8'))

                    # Cache successful response
                    if should_cache and self.cache:
                        self.cache.set(endpoint, params, data)

                    return data

            except HTTPError as e:
                last_error = OpenF1APIError(
                    f"HTTP error {e.code}: {e.reason}",
                    status_code=e.code
                )
                if e.code == 404:
                    # Don't retry on 404
                    break
                if e.code >= 500:
                    # Server error, wait and retry
                    time_module.sleep(RETRY_DELAY * (attempt + 1))
                else:
                    break

            except URLError as e:
                last_error = OpenF1APIError(f"Network error: {e.reason}")
                time_module.sleep(RETRY_DELAY * (attempt + 1))

            except json.JSONDecodeError as e:
                last_error = OpenF1APIError(f"Invalid JSON response: {e}")
                break

            except TimeoutError:
                last_error = OpenF1APIError("Request timed out")
                time_module.sleep(RETRY_DELAY * (attempt + 1))

        # All retries failed
        if last_error:
            raise last_error
        raise OpenF1APIError("Request failed for unknown reason")

    def get_session_key(self, year: int, round_num: int,
                        session_type: str = 'Race') -> Optional[int]:
        """
        Get the OpenF1 session key for a given FastF1 session.

        Args:
            year: Championship year (e.g., 2024)
            round_num: Round number (1-indexed)
            session_type: Session type - can be FastF1 format ('R', 'S', 'Q')
                         or OpenF1 format ('Race', 'Sprint', 'Qualifying')

        Returns:
            OpenF1 session key integer, or None if not found

        Raises:
            OpenF1APIError: If the API request fails

        Example:
            >>> client = OpenF1Client()
            >>> key = client.get_session_key(2024, 1, 'Race')
            >>> print(key)
            9472
        """
        # Map session type to OpenF1 format
        openf1_session_type = SESSION_TYPE_MAP.get(session_type, session_type)

        params = {
            'year': year,
            'session_type': openf1_session_type
        }

        sessions = self._make_request('sessions', params)

        if not sessions:
            return None

        # OpenF1 doesn't have a direct round_number field, so we need to match
        # by counting sessions of the same type in chronological order
        # Sessions are typically returned in chronological order

        # Sort by date to ensure correct order
        sessions_sorted = sorted(sessions, key=lambda s: s.get('date_start', ''))

        # Filter to only sessions matching the type (should already be filtered)
        matching_sessions = [
            s for s in sessions_sorted
            if s.get('session_type') == openf1_session_type
        ]

        # Round number is 1-indexed
        if 1 <= round_num <= len(matching_sessions):
            return matching_sessions[round_num - 1].get('session_key')

        return None

    def get_sessions(self, year: Optional[int] = None,
                     session_type: Optional[str] = None,
                     country_name: Optional[str] = None,
                     circuit_short_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get a list of sessions with optional filters.

        Args:
            year: Filter by year
            session_type: Filter by session type
            country_name: Filter by country name
            circuit_short_name: Filter by circuit short name

        Returns:
            List of session records
        """
        params = {}
        if year is not None:
            params['year'] = year
        if session_type is not None:
            params['session_type'] = SESSION_TYPE_MAP.get(session_type, session_type)
        if country_name is not None:
            params['country_name'] = country_name
        if circuit_short_name is not None:
            params['circuit_short_name'] = circuit_short_name

        return self._make_request('sessions', params)

    def get_team_radio(self, session_key: int,
                       driver_number: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Fetch team radio communications for a session.

        Args:
            session_key: OpenF1 session key
            driver_number: Optional driver number to filter by

        Returns:
            List of team radio records, each containing:
                - date: ISO timestamp of the radio message
                - driver_number: Driver's car number
                - recording_url: URL to the audio file

        Raises:
            OpenF1APIError: If the API request fails

        Example:
            >>> client = OpenF1Client()
            >>> radio = client.get_team_radio(9472, driver_number=1)
            >>> for clip in radio:
            ...     print(f"Driver {clip['driver_number']}: {clip['recording_url']}")
        """
        params = {'session_key': session_key}
        if driver_number is not None:
            params['driver_number'] = driver_number

        return self._make_request('team_radio', params)

    def get_intervals(self, session_key: int,
                      driver_number: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Fetch interval/gap data for a session.

        Args:
            session_key: OpenF1 session key
            driver_number: Optional driver number to filter by

        Returns:
            List of interval records, each containing:
                - date: ISO timestamp
                - driver_number: Driver's car number
                - gap_to_leader: Gap to race leader in seconds (or None)
                - interval: Interval to car ahead in seconds (or None)

        Raises:
            OpenF1APIError: If the API request fails

        Example:
            >>> client = OpenF1Client()
            >>> intervals = client.get_intervals(9472, driver_number=44)
            >>> for interval in intervals[-5:]:
            ...     print(f"Gap to leader: {interval.get('gap_to_leader')}s")
        """
        params = {'session_key': session_key}
        if driver_number is not None:
            params['driver_number'] = driver_number

        return self._make_request('intervals', params)

    def get_pit_stops(self, session_key: int,
                      driver_number: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Fetch pit stop data for a session.

        Args:
            session_key: OpenF1 session key
            driver_number: Optional driver number to filter by

        Returns:
            List of pit stop records, each containing:
                - date: ISO timestamp when entering pit lane
                - driver_number: Driver's car number
                - pit_duration: Total time in pit lane (seconds)
                - lap_number: Lap number of the pit stop

        Raises:
            OpenF1APIError: If the API request fails

        Example:
            >>> client = OpenF1Client()
            >>> pit_stops = client.get_pit_stops(9472)
            >>> for stop in pit_stops:
            ...     print(f"Driver {stop['driver_number']} pitted on lap {stop.get('lap_number')}")
        """
        params = {'session_key': session_key}
        if driver_number is not None:
            params['driver_number'] = driver_number

        return self._make_request('pit', params)

    def get_drivers(self, session_key: int,
                    driver_number: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Fetch driver information for a session.

        Args:
            session_key: OpenF1 session key
            driver_number: Optional driver number to filter by

        Returns:
            List of driver records with name, team, and number information
        """
        params = {'session_key': session_key}
        if driver_number is not None:
            params['driver_number'] = driver_number

        return self._make_request('drivers', params)

    def get_position(self, session_key: int,
                     driver_number: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Fetch position data for a session.

        Args:
            session_key: OpenF1 session key
            driver_number: Optional driver number to filter by

        Returns:
            List of position records over time
        """
        params = {'session_key': session_key}
        if driver_number is not None:
            params['driver_number'] = driver_number

        return self._make_request('position', params)

    def clear_cache(self) -> int:
        """
        Clear all cached API responses.

        Returns:
            Number of cache entries removed
        """
        if self.cache:
            return self.cache.clear()
        return 0


def align_openf1_timestamp(openf1_timestamp: str,
                           fastf1_session_start: datetime,
                           fastf1_t_min: float) -> float:
    """
    Align an OpenF1 timestamp with a FastF1 timeline.

    OpenF1 uses absolute ISO timestamps (e.g., "2024-03-10T15:23:45.123Z")
    while FastF1 telemetry uses session-relative times starting from t_min.

    This function converts OpenF1 timestamps to the FastF1 timeline reference
    used in the race replay frames.

    Args:
        openf1_timestamp: ISO format timestamp from OpenF1 API
        fastf1_session_start: The session start datetime from FastF1 (session.t0_date)
        fastf1_t_min: The minimum time value used to normalize the FastF1 timeline
                      (global_t_min from telemetry processing)

    Returns:
        Time in seconds relative to the FastF1 replay timeline

    Example:
        >>> from datetime import datetime
        >>> # Assuming FastF1 session started at 2024-03-10T15:00:00Z
        >>> session_start = datetime.fromisoformat("2024-03-10T15:00:00+00:00")
        >>> t_min = 100.0  # First telemetry point was at 100 seconds into session
        >>>
        >>> # OpenF1 radio message at 15:02:30
        >>> openf1_ts = "2024-03-10T15:02:30.000Z"
        >>> replay_time = align_openf1_timestamp(openf1_ts, session_start, t_min)
        >>> print(f"Radio message at replay time: {replay_time:.1f}s")
        Radio message at replay time: 50.0s
    """
    # Parse OpenF1 timestamp
    # Handle both formats: with 'Z' suffix and with timezone offset
    timestamp_str = openf1_timestamp.replace('Z', '+00:00')

    try:
        openf1_time = datetime.fromisoformat(timestamp_str)
    except ValueError:
        # Try parsing without timezone
        try:
            openf1_time = datetime.fromisoformat(timestamp_str.split('+')[0])
            # Assume UTC
            from datetime import timezone
            openf1_time = openf1_time.replace(tzinfo=timezone.utc)
        except ValueError as e:
            raise ValueError(f"Could not parse timestamp '{openf1_timestamp}': {e}")

    # Make fastf1_session_start timezone-aware if it isn't
    if fastf1_session_start.tzinfo is None:
        from datetime import timezone
        fastf1_session_start = fastf1_session_start.replace(tzinfo=timezone.utc)

    # Calculate seconds since session start
    delta = openf1_time - fastf1_session_start
    seconds_since_start = delta.total_seconds()

    # Adjust for FastF1 timeline normalization
    # FastF1 timeline starts at 0, but actual session data might start at t_min
    replay_time = seconds_since_start - fastf1_t_min

    return replay_time


def align_openf1_data_with_timeline(openf1_data: List[Dict[str, Any]],
                                    fastf1_session_start: datetime,
                                    fastf1_t_min: float,
                                    timestamp_field: str = 'date') -> List[Dict[str, Any]]:
    """
    Align a list of OpenF1 data records with the FastF1 timeline.

    Adds a 'replay_time' field to each record indicating when it should
    appear in the race replay.

    Args:
        openf1_data: List of records from OpenF1 API
        fastf1_session_start: Session start datetime from FastF1
        fastf1_t_min: Minimum time value for timeline normalization
        timestamp_field: Name of the timestamp field in the records

    Returns:
        Input data with 'replay_time' field added to each record

    Example:
        >>> radio_data = client.get_team_radio(session_key)
        >>> aligned = align_openf1_data_with_timeline(
        ...     radio_data, session.t0_date, global_t_min
        ... )
        >>> for clip in aligned:
        ...     if 0 <= clip['replay_time'] <= max_replay_time:
        ...         print(f"Radio at {clip['replay_time']:.1f}s")
    """
    aligned_data = []

    for record in openf1_data:
        record_copy = record.copy()

        timestamp = record.get(timestamp_field)
        if timestamp:
            try:
                replay_time = align_openf1_timestamp(
                    timestamp,
                    fastf1_session_start,
                    fastf1_t_min
                )
                record_copy['replay_time'] = replay_time
            except (ValueError, TypeError) as e:
                # If timestamp parsing fails, set replay_time to None
                record_copy['replay_time'] = None
                record_copy['_alignment_error'] = str(e)
        else:
            record_copy['replay_time'] = None

        aligned_data.append(record_copy)

    return aligned_data


def get_openf1_session_key_from_fastf1(fastf1_session) -> Optional[int]:
    """
    Get the OpenF1 session key from a FastF1 session object.

    This is a convenience function that extracts the necessary information
    from a FastF1 session and queries OpenF1 for the matching session key.

    Args:
        fastf1_session: A loaded FastF1 session object

    Returns:
        OpenF1 session key, or None if not found

    Example:
        >>> import fastf1
        >>> session = fastf1.get_session(2024, 1, 'R')
        >>> session.load()
        >>> key = get_openf1_session_key_from_fastf1(session)
    """
    try:
        # Extract session info
        year = int(fastf1_session.event['EventDate'].year)
        round_num = int(fastf1_session.event['RoundNumber'])
        session_name = fastf1_session.name

        # Map FastF1 session name to session type
        session_type_map = {
            'Race': 'Race',
            'Sprint': 'Sprint',
            'Qualifying': 'Qualifying',
            'Sprint Qualifying': 'Sprint Qualifying',
            'Sprint Shootout': 'Sprint Shootout',
            'Practice 1': 'Practice 1',
            'Practice 2': 'Practice 2',
            'Practice 3': 'Practice 3',
        }

        session_type = session_type_map.get(session_name)
        if session_type is None:
            return None

        client = OpenF1Client()
        return client.get_session_key(year, round_num, session_type)

    except (AttributeError, KeyError, TypeError) as e:
        print(f"Warning: Could not extract session info from FastF1 session: {e}")
        return None


# Module-level convenience functions

_default_client: Optional[OpenF1Client] = None


def get_default_client() -> OpenF1Client:
    """Get or create the default OpenF1 client instance."""
    global _default_client
    if _default_client is None:
        _default_client = OpenF1Client()
    return _default_client


def fetch_team_radio(session_key: int,
                     driver_number: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Convenience function to fetch team radio data using the default client.

    Args:
        session_key: OpenF1 session key
        driver_number: Optional driver number filter

    Returns:
        List of team radio records
    """
    return get_default_client().get_team_radio(session_key, driver_number)


def fetch_intervals(session_key: int,
                    driver_number: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Convenience function to fetch interval data using the default client.

    Args:
        session_key: OpenF1 session key
        driver_number: Optional driver number filter

    Returns:
        List of interval records
    """
    return get_default_client().get_intervals(session_key, driver_number)


def fetch_pit_stops(session_key: int,
                    driver_number: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Convenience function to fetch pit stop data using the default client.

    Args:
        session_key: OpenF1 session key
        driver_number: Optional driver number filter

    Returns:
        List of pit stop records
    """
    return get_default_client().get_pit_stops(session_key, driver_number)


if __name__ == '__main__':
    # Simple test/demo when run directly
    print("OpenF1 Client Module")
    print("=" * 50)

    client = OpenF1Client()

    # Example: Get 2024 Bahrain GP Race session
    print("\nFetching session key for 2024 Bahrain GP Race...")
    try:
        session_key = client.get_session_key(2024, 1, 'Race')
        if session_key:
            print(f"Session key: {session_key}")

            # Fetch some data
            print("\nFetching team radio clips...")
            radio = client.get_team_radio(session_key)
            print(f"Found {len(radio)} radio clips")

            print("\nFetching pit stop data...")
            pits = client.get_pit_stops(session_key)
            print(f"Found {len(pits)} pit stops")

            print("\nFetching interval data...")
            intervals = client.get_intervals(session_key)
            print(f"Found {len(intervals)} interval records")
        else:
            print("Session not found")

    except OpenF1APIError as e:
        print(f"API Error: {e}")
