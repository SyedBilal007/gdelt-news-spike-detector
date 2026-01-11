"""
Fetch GDELT news data from the GDELT 2.1 DOC API.

This module provides functionality to fetch daily article counts for a given
keyword from the GDELT DOC API using the timelinevolraw mode.
"""

import requests
import pandas as pd
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import urlencode, urlparse, urlunparse
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def build_gdelt_url(
    keyword: str,
    timespan: str
) -> str:
    """
    Build the GDELT DOC API URL with query parameters safely using urllib.parse.
    
    Args:
        keyword: Search keyword
        timespan: Time span in format like "30d" for 30 days
    
    Returns:
        Complete URL string with encoded query parameters
    """
    base_url = "https://api.gdeltproject.org/api/v2/doc/doc"
    
    # Build query parameters
    params = {
        "query": keyword,
        "mode": "timelinevolraw",
        "format": "json",
        "timespan": timespan
    }
    
    # Use urlencode to safely encode parameters
    query_string = urlencode(params)
    
    # Construct full URL
    parsed_url = urlparse(base_url)
    full_url = urlunparse((
        parsed_url.scheme,
        parsed_url.netloc,
        parsed_url.path,
        parsed_url.params,
        query_string,
        parsed_url.fragment
    ))
    
    return full_url


def fetch_gdelt_data(
    keyword: str = "Pakistan",
    days: int = 30,
    max_retries: int = 3,
    retry_delay: float = 2.0,
    dry_run: bool = False
) -> pd.DataFrame:
    """
    Fetch daily article counts for a keyword from GDELT DOC API using timelinevolraw mode.
    
    Args:
        keyword: Search keyword (default: "Pakistan")
        days: Number of days to look back (default: 30)
        max_retries: Maximum number of retry attempts (default: 3)
        retry_delay: Delay between retries in seconds (default: 2.0)
        dry_run: If True, print URL and return empty DataFrame without making request
    
    Returns:
        DataFrame with columns: date, count
    """
    # Format timespan (e.g., "30d")
    timespan = f"{days}d"
    
    # Build URL safely
    url = build_gdelt_url(keyword, timespan)
    
    if dry_run:
        logger.info("DRY RUN MODE: Request URL (not making actual API call):")
        print(f"\n{url}\n")
        return pd.DataFrame(columns=["date", "count"])
    
    # Retry logic
    for attempt in range(max_retries):
        try:
            logger.info(f"Fetching GDELT data for '{keyword}' (attempt {attempt + 1}/{max_retries})...")
            
            # DEBUG: Print final request URL
            print(f"DEBUG: Request URL: {url}")
            
            response = requests.get(url, timeout=30)
            
            # DEBUG: Print HTTP status code
            print(f"DEBUG: HTTP Status Code: {response.status_code}")
            
            response.raise_for_status()
            
            data = response.json()
            
            # DEBUG: Print top-level JSON keys
            print(f"DEBUG: Top-level JSON keys: {list(data.keys())}")
            
            # timelinevolraw mode returns data in timeline format
            if "timeline" not in data:
                logger.warning(f"No 'timeline' key in response. Available keys: {list(data.keys())}")
                print(f"DEBUG: Full response structure: {str(data)[:500]}")
                return pd.DataFrame(columns=["date", "count"])
            
            timeline = data["timeline"]
            
            # DEBUG: Print timeline info
            print(f"DEBUG: Timeline type: {type(timeline)}, Length: {len(timeline) if isinstance(timeline, (list, dict)) else 'N/A'}")
            
            if not timeline:
                logger.warning("Timeline is empty")
                return pd.DataFrame(columns=["date", "count"])
            
            # Handle timeline format: timeline is a list, each item has 'data' key
            timeline_data = []
            if isinstance(timeline, list):
                # Extract data from each timeline item
                for item in timeline:
                    if isinstance(item, dict) and "data" in item:
                        timeline_data.extend(item["data"])
                    elif isinstance(item, dict):
                        # If the item itself is a data record
                        timeline_data.append(item)
            elif isinstance(timeline, dict):
                # Some API responses wrap timeline in a dict
                if "data" in timeline:
                    timeline_data = timeline["data"]
                else:
                    logger.warning(f"Timeline is a dict but no 'data' key. Keys: {list(timeline.keys())}")
                    return pd.DataFrame(columns=["date", "count"])
            else:
                logger.warning(f"Timeline is not a list or dict. Type: {type(timeline)}")
                return pd.DataFrame(columns=["date", "count"])
            
            if not timeline_data:
                logger.warning("No timeline data found")
                return pd.DataFrame(columns=["date", "count"])
            
            # DEBUG: Print first 3 timeline records
            print(f"DEBUG: First 3 timeline records:")
            for i, item in enumerate(timeline_data[:3]):
                print(f"  [{i}] {item}")
            
            # Convert to DataFrame
            records = []
            for item in timeline_data:
                if isinstance(item, dict):
                    # Try different possible key names
                    date_val = item.get("date") or item.get("Date") or item.get("datetime")
                    value_val = item.get("value") or item.get("Value") or item.get("count") or item.get("Count")
                    
                    if date_val and value_val is not None:
                        records.append({
                            "date": date_val,
                            "count": value_val
                        })
            
            if not records:
                logger.warning("No valid records found in timeline data")
                print(f"DEBUG: Sample timeline item structure: {timeline_data[0] if timeline_data else 'N/A'}")
                return pd.DataFrame(columns=["date", "count"])
            
            df = pd.DataFrame(records)
            
            # Convert date string to datetime then to date
            # Try ISO format first (e.g., 20251213T000000Z)
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
            if df["date"].isna().all():
                # Try format without T and Z (YYYYMMDDHHMMSS)
                df["date"] = pd.to_datetime(df["date"], format="%Y%m%d%H%M%S", errors="coerce")
            if df["date"].isna().all():
                # Try just date format (YYYYMMDD)
                df["date"] = pd.to_datetime(df["date"], format="%Y%m%d", errors="coerce")
            
            df = df.dropna(subset=["date"])
            
            if df.empty:
                logger.warning("All dates failed to parse")
                return pd.DataFrame(columns=["date", "count"])
            
            df["date"] = df["date"].dt.date
            
            # Sort by date
            df = df.sort_values("date").reset_index(drop=True)
            
            # Ensure count is numeric
            df["count"] = pd.to_numeric(df["count"], errors="coerce").fillna(0).astype(int)
            
            logger.info(f"Fetched {len(df)} days of data, {df['count'].sum()} total articles")
            return df
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed (attempt {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(retry_delay * (attempt + 1))  # Exponential backoff
            else:
                logger.error("Max retries reached. Returning empty DataFrame.")
                return pd.DataFrame(columns=["date", "count"])
        except (KeyError, ValueError, pd.errors.EmptyDataError) as e:
            logger.error(f"Error parsing response: {e}")
            logger.debug(f"Response content: {data if 'data' in locals() else 'N/A'}")
            return pd.DataFrame(columns=["date", "count"])
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame(columns=["date", "count"])
    
    return pd.DataFrame(columns=["date", "count"])


if __name__ == "__main__":
    # Test/dry-run function
    import argparse
    
    parser = argparse.ArgumentParser(description="Test GDELT API URL construction")
    parser.add_argument("--keyword", type=str, default="Pakistan", help="Search keyword")
    parser.add_argument("--days", type=int, default=30, help="Number of days")
    parser.add_argument("--dry-run", action="store_true", help="Print URL without making request")
    
    args = parser.parse_args()
    
    url = build_gdelt_url(
        keyword=args.keyword,
        timespan=f"{args.days}d"
    )
    
    print(f"\nGenerated URL:\n{url}\n")
    
    if args.dry_run:
        print("Dry-run mode: URL printed above, no API call made.")
    else:
        print("Use --dry-run flag to test URL construction without making API call.")
