"""
Main runner script for GDELT News Spike Detector.

This script orchestrates the entire pipeline:
1. Fetch data from GDELT DOC API
2. Analyze for spikes
3. Save results to CSV
4. Generate visualization
"""

import argparse
import sys
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from fetch_gdelt import fetch_gdelt_data
from analyze_spikes import analyze_spikes
from plot import plot_spikes
import pandas as pd
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="GDELT News Spike Detector - Analyze news volume spikes for a keyword",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Default: Analyze "Pakistan" for last 30 days
  python src/main.py

  # Custom keyword
  python src/main.py --keyword "India"

  # Custom date range
  python src/main.py --keyword "China" --days 60

  # Custom start and end dates
  python src/main.py --keyword "Russia" --start-date 2024-01-01 --end-date 2024-01-31

  # Adjust spike threshold
  python src/main.py --keyword "Pakistan" --threshold 2.5
        """
    )
    
    parser.add_argument(
        "--keyword",
        type=str,
        default="Pakistan",
        help="Search keyword (default: Pakistan)"
    )
    
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Number of days to look back from end date (default: 30)"
    )
    
    parser.add_argument(
        "--start-date",
        type=str,
        default=None,
        help="Start date in YYYY-MM-DD format (overrides --days if provided)"
    )
    
    parser.add_argument(
        "--end-date",
        type=str,
        default=None,
        help="End date in YYYY-MM-DD format (default: today)"
    )
    
    parser.add_argument(
        "--threshold",
        type=float,
        default=2.0,
        help="Number of standard deviations above mean for spike detection (default: 2.0)"
    )
    
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data",
        help="Directory for output CSV files (default: data)"
    )
    
    parser.add_argument(
        "--plot-dir",
        type=str,
        default="outputs",
        help="Directory for output plot files (default: outputs)"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print API request URL without making the actual API call"
    )
    
    return parser.parse_args()


def parse_date(date_str: str) -> datetime:
    """Parse date string in YYYY-MM-DD format."""
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"Invalid date format: {date_str}. Use YYYY-MM-DD format.")


def main():
    """Main execution function."""
    args = parse_args()
    
    # Parse dates (UTC)
    if args.end_date:
        end_date = parse_date(args.end_date)
    else:
        end_date = datetime.now(timezone.utc).replace(tzinfo=None)  # Remove timezone for API compatibility
    
    if args.start_date:
        start_date = parse_date(args.start_date)
    else:
        start_date = end_date - timedelta(days=args.days)
    
    if start_date >= end_date:
        logger.error("Start date must be before end date")
        sys.exit(1)
    
    logger.info(f"Analyzing keyword: '{args.keyword}'")
    logger.info(f"Date range: {start_date.date()} to {end_date.date()}")
    logger.info(f"Spike threshold: {args.threshold} standard deviations")
    
    # Step 1: Fetch data (or dry-run)
    if args.dry_run:
        logger.info("DRY RUN MODE: Building request URL (no API call will be made)...")
        # Calculate days if custom dates provided
        if args.start_date and args.end_date:
            days = (end_date - start_date).days
        else:
            days = args.days
        
        df = fetch_gdelt_data(
            keyword=args.keyword,
            days=days,
            dry_run=True
        )
        logger.info("Dry-run complete. URL printed above.")
        return
    
    # Ensure output directories exist
    os.makedirs(args.output_dir, exist_ok=True)
    os.makedirs(args.plot_dir, exist_ok=True)
    
    # Step 1: Fetch data
    logger.info("Step 1: Fetching data from GDELT DOC API...")
    # Calculate days if custom dates provided
    if args.start_date and args.end_date:
        days = (end_date - start_date).days
    else:
        days = args.days
    
    df = fetch_gdelt_data(
        keyword=args.keyword,
        days=days,
        dry_run=False
    )
    
    if df.empty:
        logger.error("No data fetched. Exiting.")
        sys.exit(1)
    
    logger.info(f"Fetched {len(df)} days of data")
    
    # Step 2: Analyze spikes
    logger.info("Step 2: Analyzing spikes...")
    df = analyze_spikes(df, threshold_std=args.threshold)
    
    spike_count = df["is_spike"].sum() if "is_spike" in df.columns else 0
    logger.info(f"Detected {spike_count} spike day(s)")
    
    # Step 3: Save to CSV
    csv_filename = f"{args.keyword.replace(' ', '_').lower()}_article_counts.csv"
    csv_path = os.path.join(args.output_dir, csv_filename)
    
    # Convert date to string for CSV export
    df_export = df.copy()
    df_export["date"] = df_export["date"].astype(str)
    
    df_export.to_csv(csv_path, index=False)
    logger.info(f"Step 3: Saved results to {csv_path}")
    
    # Step 4: Generate plot
    logger.info("Step 4: Generating visualization...")
    plot_path = plot_spikes(
        df=df,
        keyword=args.keyword,
        output_dir=args.plot_dir,
        start_date=start_date.date() if hasattr(start_date, 'date') else start_date,
        end_date=end_date.date() if hasattr(end_date, 'date') else end_date
    )
    logger.info(f"Saved plot to {plot_path}")
    
    # Summary statistics
    if not df.empty:
        logger.info("\n=== Summary Statistics ===")
        logger.info(f"Total days analyzed: {len(df)}")
        logger.info(f"Total articles: {df['count'].sum()}")
        logger.info(f"Mean articles per day: {df['count'].mean():.2f}")
        logger.info(f"Std dev: {df['count'].std():.2f}")
        logger.info(f"Max articles in a day: {df['count'].max()}")
        logger.info(f"Spike days: {spike_count}")
        
        if spike_count > 0:
            spike_days = df[df["is_spike"]]
            logger.info("\nSpike Days:")
            for _, row in spike_days.iterrows():
                logger.info(f"  {row['date']}: {row['count']} articles (z-score: {row['z_score']:.2f})")
    
    logger.info("\nAnalysis complete!")


if __name__ == "__main__":
    main()
