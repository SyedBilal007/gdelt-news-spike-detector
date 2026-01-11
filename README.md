# GDELT News Spike Detector

## Project Overview

A Python data engineering project that automatically detects days with unusually high news coverage for any keyword by analyzing the GDELT global news database. The tool identifies media attention spikes using statistical methods and generates visual analytics reports.

## What It Does

- Fetches daily article counts from the GDELT 2.1 DOC API for any search keyword
- Detects statistical spikes (days with coverage > mean + 2 standard deviations)
- Computes z-scores for all days to quantify deviations from normal coverage
- Generates annotated visualizations highlighting spike days
- Exports results to CSV for further analysis

## How It Works

1. **Data Collection**: Queries the GDELT DOC API using `timelinevolraw` mode to retrieve daily article volume counts
2. **Statistical Analysis**: Computes mean and standard deviation of daily counts, then calculates z-scores
3. **Spike Detection**: Flags days where article count exceeds the threshold (mean + 2×std)
4. **Visualization**: Creates annotated line charts with spike days highlighted and threshold lines displayed

## Installation

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Usage Examples

**Example 1: Analyze Pakistan news coverage (last 30 days)**
```bash
python -m src.main --keyword "Pakistan" --days 30
```

**Example 2: Analyze climate change coverage (last 60 days)**
```bash
python -m src.main --keyword "climate change" --days 60
```

**Additional options:**
- `--threshold N`: Adjust spike detection sensitivity (default: 2.0 standard deviations)
- `--start-date YYYY-MM-DD`: Custom start date
- `--end-date YYYY-MM-DD`: Custom end date
- `--dry-run`: Print API request URL without making the call

## Output Files

The script generates two output files:

1. **CSV File** (`data/{keyword}_article_counts.csv`):
   - Columns: `date`, `count`, `mean`, `std`, `z_score`, `is_spike`
   - Contains daily article counts with statistical analysis

2. **Plot** (`outputs/news_spikes_{keyword}_{start_date}_{end_date}.png`):
   - Line chart showing daily article counts over time
   - Spike days highlighted with red triangular markers
   - Mean and threshold lines displayed
   - High-resolution PNG (300 DPI)

**Example outputs:**
- `data/pakistan_article_counts.csv`
- `outputs/news_spikes_pakistan_20251212_20260111.png`

## Screenshot

![News Spike Detection Visualization](outputs/news_spikes_pakistan_20251212_20260111.png)

*Example visualization showing daily article counts for "Pakistan" with spike days annotated (red markers indicate days exceeding the statistical threshold).*

## Tech Stack

- **Python 3.8+** - Core programming language
- **pandas** - Data manipulation and analysis
- **numpy** - Numerical computations
- **matplotlib** - Data visualization
- **requests** - HTTP API calls
- **GDELT 2.1 DOC API** - Data source (public API)

## Future Improvements

- **Top Headlines Extraction**: Display the most relevant headlines for detected spike days
- **Sentiment Analysis Layer**: Integrate sentiment scores to distinguish positive vs. negative news spikes
- **Streamlit Dashboard**: Build an interactive web interface for real-time spike monitoring and keyword comparison
- **Multi-keyword Comparison**: Compare coverage trends across multiple keywords simultaneously
- **Time Series Forecasting**: Predict future spikes using ARIMA or LSTM models
- **Database Storage**: Store historical data for long-term trend analysis
- **Alert System**: Email/Slack notifications when spikes are detected

## Requirements

```
pandas>=2.0.0
numpy>=1.24.0
matplotlib>=3.7.0
requests>=2.31.0
```

## License

This is a portfolio project for demonstration purposes.

## References

- [GDELT Project](https://www.gdeltproject.org/)
- [GDELT DOC API Documentation](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/)
