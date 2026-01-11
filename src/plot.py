"""
Visualization utilities for spike detection results.

This module provides functionality to create matplotlib visualizations
of daily article counts with spike days annotated.
"""

import matplotlib.pyplot as plt
import pandas as pd
from typing import Optional
from datetime import date
import os

def plot_spikes(
    df: pd.DataFrame,
    keyword: str,
    output_dir: str = "outputs",
    output_filename: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> str:
    """
    Create a line chart of daily article counts with spike days annotated.
    
    Args:
        df: DataFrame with columns: date, count, is_spike (and optionally z_score)
        keyword: Search keyword for the title
        output_dir: Directory to save the plot (default: "outputs")
        output_filename: Optional custom filename (overrides default naming)
        start_date: Start date for filename (default: first date in DataFrame)
        end_date: End date for filename (default: last date in DataFrame)
    
    Returns:
        Path to the saved plot file
    """
    if df.empty:
        raise ValueError("DataFrame is empty, cannot create plot")
    
    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)
    
    # Determine output filename
    if output_filename is None:
        safe_keyword = keyword.replace(" ", "_").lower()
        
        # Use provided dates or infer from DataFrame
        if start_date is None:
            start_date_val = df["date"].min()
        else:
            start_date_val = start_date
        if end_date is None:
            end_date_val = df["date"].max()
        else:
            end_date_val = end_date
        
        # Format dates as YYYYMMDD
        # Handle date objects (from datetime.date) or date strings
        if isinstance(start_date_val, date):
            start_str = start_date_val.strftime("%Y%m%d")
        elif hasattr(start_date_val, 'strftime'):
            start_str = start_date_val.strftime("%Y%m%d")
        else:
            start_str = str(start_date_val).replace("-", "")[:8]  # Take first 8 chars (YYYYMMDD)
        
        if isinstance(end_date_val, date):
            end_str = end_date_val.strftime("%Y%m%d")
        elif hasattr(end_date_val, 'strftime'):
            end_str = end_date_val.strftime("%Y%m%d")
        else:
            end_str = str(end_date_val).replace("-", "")[:8]  # Take first 8 chars (YYYYMMDD)
        
        output_filename = f"news_spikes_{safe_keyword}_{start_str}_{end_str}.png"
    
    output_path = os.path.join(output_dir, output_filename)
    
    # Create figure
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # Plot all daily counts
    ax.plot(df["date"], df["count"], marker="o", markersize=4, linewidth=1.5, 
            color="steelblue", label="Daily Article Count", alpha=0.7)
    
    # Highlight spike days
    if "is_spike" in df.columns:
        spike_df = df[df["is_spike"]]
        if not spike_df.empty:
            ax.scatter(spike_df["date"], spike_df["count"], 
                      color="red", s=100, marker="^", zorder=5,
                      label="Spike Days", edgecolors="darkred", linewidths=1.5)
            
            # Annotate spike days with count values
            for _, row in spike_df.iterrows():
                ax.annotate(
                    f"{int(row['count'])}",
                    xy=(row["date"], row["count"]),
                    xytext=(5, 10),
                    textcoords="offset points",
                    fontsize=9,
                    fontweight="bold",
                    color="darkred",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="yellow", alpha=0.7)
                )
    
    # Add mean line if available
    if "mean" in df.columns and not df["mean"].isna().all():
        mean_val = df["mean"].iloc[0]
        ax.axhline(y=mean_val, color="gray", linestyle="--", linewidth=1.5,
                  label=f"Mean ({mean_val:.1f})", alpha=0.7)
        
        # Add threshold line (mean + 2*std)
        if "std" in df.columns and not df["std"].isna().all():
            std_val = df["std"].iloc[0]
            threshold_val = mean_val + 2 * std_val
            ax.axhline(y=threshold_val, color="orange", linestyle="--", 
                      linewidth=1.5, label=f"Spike Threshold ({threshold_val:.1f})", alpha=0.7)
    
    # Formatting
    ax.set_xlabel("Date", fontsize=12, fontweight="bold")
    ax.set_ylabel("Article Count", fontsize=12, fontweight="bold")
    ax.set_title(f"News Volume Spike Detection: '{keyword}'", fontsize=14, fontweight="bold", pad=15)
    ax.grid(True, alpha=0.3, linestyle="-", linewidth=0.5)
    ax.legend(loc="best", fontsize=10)
    
    # Rotate x-axis labels for better readability
    plt.xticks(rotation=45, ha="right")
    
    # Adjust layout to prevent label cutoff
    plt.tight_layout()
    
    # Save figure
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()
    
    return output_path
