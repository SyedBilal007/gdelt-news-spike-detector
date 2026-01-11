"""
Analyze news volume spikes in GDELT data.

This module provides functionality to detect spikes in daily article counts
using statistical methods (mean, standard deviation, z-scores).
"""

import pandas as pd
import numpy as np

def analyze_spikes(df: pd.DataFrame, threshold_std: float = 2.0) -> pd.DataFrame:
    """
    Analyze daily counts and detect spikes using statistical methods.
    
    A spike is defined as a day where count > mean + threshold_std * std.
    Also computes z-scores for all days.
    
    Args:
        df: DataFrame with columns: date, count
        threshold_std: Number of standard deviations above mean to consider a spike (default: 2.0)
    
    Returns:
        DataFrame with added columns: mean, std, z_score, is_spike
    """
    if df.empty or "count" not in df.columns:
        df["mean"] = np.nan
        df["std"] = np.nan
        df["z_score"] = np.nan
        df["is_spike"] = False
        return df
    
    # Compute statistics
    mean_count = df["count"].mean()
    std_count = df["count"].std()
    
    # Handle edge case where std is 0 (all counts are the same)
    if std_count == 0:
        df["mean"] = mean_count
        df["std"] = std_count
        df["z_score"] = 0.0
        df["is_spike"] = False
        return df
    
    # Compute z-scores
    df["mean"] = mean_count
    df["std"] = std_count
    df["z_score"] = (df["count"] - mean_count) / std_count
    
    # Identify spikes: count > mean + threshold_std * std
    threshold_value = mean_count + (threshold_std * std_count)
    df["is_spike"] = df["count"] > threshold_value
    
    return df
