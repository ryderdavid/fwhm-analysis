# FWHM Analysis Tools

A comprehensive suite of Python tools for analyzing Full Width at Half Maximum (FWHM) values in astronomical LIGHT files, with statistical analysis, visualization, and data management capabilities.

## Overview

This project provides modular tools for astrophotographers to analyze seeing conditions, identify outliers, and optimize frame selection based on FWHM measurements embedded in FITS filenames and headers.

## Features

- **Time Series Analysis**: Visualize FWHM trends over observation sessions
- **Statistical Analysis**: Calculate mean, median, standard deviation, and outlier detection
- **Outlier Management**: Identify, copy, or delete poor-quality frames based on FWHM thresholds
- **Custom Analytics**: Advanced analysis including hourly trends, target comparisons, and session quality
- **PixInsight Integration**: Works with files processed by PixInsight SubframeSelector
- **Modular Design**: Reusable components for custom astronomical data workflows

## Installation

### Requirements

- Python 3.7+
- Dependencies listed in `requirements.txt`

### Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/fwhm-analysis.git
cd fwhm-analysis

# Install dependencies
pip install -r requirements.txt
```

## Usage

### 1. Basic FWHM Analysis (`fwhm_analysis.py`)

Analyze FWHM values across all LIGHT files and generate comprehensive visualizations.

```bash
# Analyze all LIGHT files
python fwhm_analysis.py /path/to/capture/library

# Filter by target
python fwhm_analysis.py /path/to/capture/library --target "M31"

# Save plot to file
python fwhm_analysis.py /path/to/capture/library --output fwhm_plot.png

# Export data to CSV
python fwhm_analysis.py /path/to/capture/library --csv fwhm_data.csv
```

**Output:**
- Statistical summary (mean, median, std, min, max)
- Time series plot with sigma bands
- Histogram with probability distribution
- Outlier identification (>3σ)

### 2. Copy Outliers (`copy_outliers.py`)

Identify high-FWHM outliers and copy them to a separate folder for review.

```bash
# Copy outliers (>3σ above mean)
python copy_outliers.py /path/to/capture/library --target "M33"

# Use custom sigma threshold
python copy_outliers.py /path/to/capture/library --target "M33" --sigma 2.0

# Flag outliers in both directions (high and low)
python copy_outliers.py /path/to/capture/library --target "M33" --both-directions
```

**Output:**
- Creates an `Outliers` folder in the target directory
- Copies outlier files for manual review
- Preserves original files

### 3. Delete Outliers (`delete_outliers.py`)

Permanently delete poor-quality frames with high FWHM values.

**⚠️ WARNING: This script permanently deletes files. Always use --dry-run first!**

```bash
# Preview what would be deleted (RECOMMENDED FIRST)
python delete_outliers.py /path/to/capture/library --target "M33" --dry-run

# Actually delete outliers (>2σ above mean)
python delete_outliers.py /path/to/capture/library --target "M33"

# Use different sigma threshold
python delete_outliers.py /path/to/capture/library --target "M33" --sigma 3.0
```

**Safety Features:**
- Requires explicit confirmation
- Dry-run mode for preview
- Only deletes high FWHM outliers (above mean)

### 4. Custom Analysis Examples (`fwhm_custom_analysis_examples.py`)

Advanced analytics for in-depth seeing condition analysis.

```bash
# Run all analyses
python fwhm_custom_analysis_examples.py /path/to/capture/library --target "M31"

# Run specific analysis
python fwhm_custom_analysis_examples.py /path/to/capture/library --analysis 1
```

**Available Analyses:**
1. **FWHM by Hour**: Identify best imaging hours during the night
2. **Target Comparison**: Compare seeing conditions across different targets
3. **Best Sessions**: Rank imaging sessions by quality
4. **Long-Term Trends**: Detect seasonal patterns over weeks/months
5. **High-Quality Frames**: Export integration lists of best frames
6. **Correlation Analysis**: Analyze FWHM vs time, date, and other factors

## File Naming Convention

The tools expect FITS files with FWHM values in the filename:

```
2025-11-02-18-15-22_FILTER_H_ANGLE_179.67_FWHM_4.31_TEMP_-10.10_1200.00s_0046.fits
```

Supported FWHM patterns:
- `FWHM_3.0547`
- `FWHM3.0547`
- `fwhm=3.0547`
- `_fwhm_3.0547`

## Modular Components

The `fwhm_analysis.py` script provides reusable modules:

### Data Collection
```python
from fwhm_analysis import collect_fwhm_data, find_light_files, parse_fwhm_from_filename
```

### Statistical Analysis
```python
from fwhm_analysis import calculate_statistics, identify_outliers
```

### Visualization
```python
from fwhm_analysis import create_fwhm_plot, print_summary
```

## Project Structure

```
fwhm-analysis/
├── fwhm_analysis.py                  # Core analysis and visualization
├── copy_outliers.py                  # Copy outliers to review folder
├── delete_outliers.py                # Permanently delete outliers
├── fwhm_custom_analysis_examples.py  # Advanced analytics suite
├── requirements.txt                  # Python dependencies
└── README.md                         # This file
```

## Use Cases

### Frame Selection for Stacking
1. Run basic analysis to understand FWHM distribution
2. Use custom analysis #5 to export high-quality frame list
3. Import list into PixInsight or other stacking software

### Outlier Removal
1. Run `copy_outliers.py` to review questionable frames
2. Manually verify outliers in review folder
3. Run `delete_outliers.py` to clean up original library

### Session Planning
1. Use custom analysis #1 to identify best imaging hours
2. Use custom analysis #4 to track seasonal trends
3. Schedule future sessions during optimal conditions

### Equipment Evaluation
1. Compare FWHM across different targets/dates
2. Correlate with equipment changes or maintenance
3. Identify long-term performance trends

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

## License

MIT License - feel free to use and modify for your astrophotography workflow.

## Author

Created for managing astronomical imaging data and optimizing frame selection workflows.

## Acknowledgments

- Built for use with PixInsight SubframeSelector output
- Designed for FITS file workflows common in astrophotography
- Inspired by the need for efficient seeing condition analysis
