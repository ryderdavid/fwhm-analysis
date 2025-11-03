#!/usr/bin/env python3
"""
FWHM Analysis Tool for Astronomical LIGHT Files

This script analyzes FWHM values from LIGHT files, parsing filenames and FITS headers
to create time-series visualizations with statistical analysis.

Modular design allows reuse of components for other astronomical data analysis tasks.
"""

import os
import re
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Tuple
import argparse

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from astropy.io import fits
from matplotlib.patches import Rectangle


# ==============================================================================
# DATA COLLECTION MODULE
# ==============================================================================

def find_light_files(root_path: str, target_filter: Optional[str] = None) -> List[Path]:
    """
    Recursively find all LIGHT files in the directory tree.

    Parameters:
    -----------
    root_path : str
        Root directory to search
    target_filter : str, optional
        Filter by target name (directory or filename must contain this string)

    Returns:
    --------
    List[Path]
        List of paths to LIGHT files
    """
    root = Path(root_path)
    files = []

    for file_path in root.rglob("*"):
        if file_path.is_file():
            # Check if it's a LIGHT file (common extensions)
            if any(pattern in file_path.name.upper() for pattern in ['LIGHT', '_L_', '.FIT', '.FITS']):
                # Apply target filter if specified
                if target_filter is None or target_filter.lower() in str(file_path).lower():
                    files.append(file_path)

    return files


def parse_fwhm_from_filename(filename: str) -> Optional[float]:
    """
    Extract FWHM value from filename.

    Looks for patterns like:
    - FWHM_3.0547
    - FWHM3.0547
    - fwhm=3.0547
    - _3.0547_ (if preceded by FWHM-like context)

    Parameters:
    -----------
    filename : str
        Filename to parse

    Returns:
    --------
    float or None
        FWHM value if found, None otherwise
    """
    # Try various common FWHM patterns
    patterns = [
        r'FWHM[_=\s]*([0-9]+\.?[0-9]*)',  # FWHM_3.0547, FWHM=3.0547
        r'fwhm[_=\s]*([0-9]+\.?[0-9]*)',  # fwhm_3.0547, fwhm=3.0547
        r'_fwhm_([0-9]+\.?[0-9]*)',       # _fwhm_3.0547
    ]

    for pattern in patterns:
        match = re.search(pattern, filename, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                continue

    return None


def read_fits_datetime(file_path: Path) -> Optional[datetime]:
    """
    Read observation datetime from FITS header.

    Tries common datetime keywords:
    - DATE-OBS
    - DATE_OBS
    - DATE
    - DATETIME

    Parameters:
    -----------
    file_path : Path
        Path to FITS file

    Returns:
    --------
    datetime or None
        Observation datetime if found, None otherwise
    """
    try:
        with fits.open(file_path) as hdul:
            header = hdul[0].header

            # Try common datetime keywords
            datetime_keywords = ['DATE-OBS', 'DATE_OBS', 'DATE', 'DATETIME']

            for keyword in datetime_keywords:
                if keyword in header:
                    date_str = header[keyword]

                    # Try to parse various datetime formats
                    for fmt in [
                        '%Y-%m-%dT%H:%M:%S.%f',
                        '%Y-%m-%dT%H:%M:%S',
                        '%Y-%m-%d %H:%M:%S.%f',
                        '%Y-%m-%d %H:%M:%S',
                        '%Y-%m-%d',
                    ]:
                        try:
                            return datetime.strptime(date_str.split('.')[0] if '.' in date_str and 'T' in date_str else date_str, fmt)
                        except ValueError:
                            continue

            # If no datetime found, try to get from file modification time
            return None
    except Exception as e:
        print(f"Warning: Could not read FITS header from {file_path}: {e}")
        return None


def collect_fwhm_data(root_path: str, target_filter: Optional[str] = None) -> pd.DataFrame:
    """
    Collect FWHM data from all LIGHT files in directory tree.

    Parameters:
    -----------
    root_path : str
        Root directory to search
    target_filter : str, optional
        Filter by target name

    Returns:
    --------
    pd.DataFrame
        DataFrame with columns: filename, filepath, fwhm, datetime, target
    """
    print(f"Searching for LIGHT files in {root_path}...")
    if target_filter:
        print(f"Filtering by target: {target_filter}")

    files = find_light_files(root_path, target_filter)
    print(f"Found {len(files)} potential LIGHT files")

    data = []
    skipped = 0

    for file_path in files:
        fwhm = parse_fwhm_from_filename(file_path.name)

        if fwhm is None:
            skipped += 1
            continue

        obs_datetime = read_fits_datetime(file_path)

        # Extract target name from directory structure
        target = file_path.parent.name

        data.append({
            'filename': file_path.name,
            'filepath': str(file_path),
            'fwhm': fwhm,
            'datetime': obs_datetime if obs_datetime else datetime.fromtimestamp(file_path.stat().st_mtime),
            'target': target,
            'has_fits_datetime': obs_datetime is not None
        })

    print(f"Successfully parsed {len(data)} files with FWHM data")
    if skipped > 0:
        print(f"Skipped {skipped} files (no FWHM in filename)")

    df = pd.DataFrame(data)

    # Sort by datetime
    if not df.empty:
        df = df.sort_values('datetime').reset_index(drop=True)
        df['index'] = df.index

    return df


# ==============================================================================
# STATISTICAL ANALYSIS MODULE
# ==============================================================================

def calculate_statistics(df: pd.DataFrame, column: str = 'fwhm') -> dict:
    """
    Calculate statistical measures for a given column.

    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame containing the data
    column : str
        Column name to analyze

    Returns:
    --------
    dict
        Dictionary with statistical measures
    """
    values = df[column].dropna()

    return {
        'mean': values.mean(),
        'median': values.median(),
        'std': values.std(),
        'min': values.min(),
        'max': values.max(),
        'count': len(values),
        'sigma_1_lower': values.mean() - values.std(),
        'sigma_1_upper': values.mean() + values.std(),
        'sigma_2_lower': values.mean() - 2 * values.std(),
        'sigma_2_upper': values.mean() + 2 * values.std(),
        'sigma_3_lower': values.mean() - 3 * values.std(),
        'sigma_3_upper': values.mean() + 3 * values.std(),
    }


def identify_outliers(df: pd.DataFrame, column: str = 'fwhm',
                     threshold: float = 3.0) -> pd.DataFrame:
    """
    Identify outliers using standard deviation threshold.

    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame containing the data
    column : str
        Column name to analyze
    threshold : float
        Number of standard deviations for outlier detection

    Returns:
    --------
    pd.DataFrame
        DataFrame with additional 'is_outlier' column
    """
    stats = calculate_statistics(df, column)
    lower_bound = stats['mean'] - threshold * stats['std']
    upper_bound = stats['mean'] + threshold * stats['std']

    df = df.copy()
    df['is_outlier'] = (df[column] < lower_bound) | (df[column] > upper_bound)
    df['sigma_distance'] = np.abs((df[column] - stats['mean']) / stats['std'])

    return df


# ==============================================================================
# VISUALIZATION MODULE
# ==============================================================================

def create_fwhm_plot(df: pd.DataFrame, stats: dict, output_file: Optional[str] = None):
    """
    Create a comprehensive FWHM analysis plot similar to SubframeSelector.

    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame with FWHM data
    stats : dict
        Statistical measures from calculate_statistics()
    output_file : str, optional
        Path to save the figure
    """
    # Create figure with subplots
    fig = plt.figure(figsize=(16, 10))
    gs = fig.add_gridspec(2, 3, height_ratios=[2, 1], width_ratios=[3, 1, 1],
                          hspace=0.3, wspace=0.3)

    # Main time series plot
    ax_main = fig.add_subplot(gs[0, :2])

    # Histogram
    ax_hist = fig.add_subplot(gs[0, 2])

    # Statistics table
    ax_stats = fig.add_subplot(gs[1, :])
    ax_stats.axis('off')

    # Identify outliers (3-sigma)
    df_with_outliers = identify_outliers(df, 'fwhm', threshold=3.0)

    # Plot 1: FWHM time series
    ax_main.plot(df_with_outliers['index'], df_with_outliers['fwhm'],
                 'o-', color='#4A90E2', linewidth=1.5, markersize=4,
                 alpha=0.7, label='FWHM')

    # Mark outliers with red X
    outliers = df_with_outliers[df_with_outliers['is_outlier']]
    if not outliers.empty:
        ax_main.plot(outliers['index'], outliers['fwhm'],
                     'rx', markersize=10, markeredgewidth=2, label='Outliers (>3σ)')

    # Plot mean line
    ax_main.axhline(y=stats['mean'], color='#2C3E50', linestyle='-',
                    linewidth=2, label=f"Mean: {stats['mean']:.4f}")

    # Plot standard deviation bands
    colors_sigma = ['#95A5A6', '#7F8C8D', '#566573']
    for i in range(1, 4):
        lower = stats[f'sigma_{i}_lower']
        upper = stats[f'sigma_{i}_upper']

        ax_main.axhline(y=lower, color=colors_sigma[i-1], linestyle='--',
                        linewidth=1.5, alpha=0.7, label=f'±{i}σ')
        ax_main.axhline(y=upper, color=colors_sigma[i-1], linestyle='--',
                        linewidth=1.5, alpha=0.7)

        # Shade the region
        ax_main.fill_between(df_with_outliers['index'], lower, upper,
                             color=colors_sigma[i-1], alpha=0.05)

    ax_main.set_xlabel('Index (Time Sequence)', fontsize=12, fontweight='bold')
    ax_main.set_ylabel('FWHM', fontsize=12, fontweight='bold')
    ax_main.set_title('FWHM Time Series Analysis', fontsize=14, fontweight='bold', pad=20)
    ax_main.grid(True, alpha=0.3, linestyle=':', linewidth=0.5)
    ax_main.legend(loc='upper right', fontsize=9)

    # Plot 2: Histogram with probability distribution
    fwhm_values = df_with_outliers['fwhm'].dropna()

    # Create histogram
    n, bins, patches = ax_hist.hist(fwhm_values, bins=30, orientation='horizontal',
                                     color='#4A90E2', alpha=0.7, edgecolor='black')

    # Create cumulative probability curve
    ax_prob = ax_hist.twiny()
    sorted_fwhm = np.sort(fwhm_values)
    cumulative_prob = np.arange(1, len(sorted_fwhm) + 1) / len(sorted_fwhm)
    ax_prob.plot(cumulative_prob, sorted_fwhm, 'k-', linewidth=2, alpha=0.7)

    ax_hist.set_ylabel('FWHM', fontsize=12, fontweight='bold')
    ax_hist.set_xlabel('Count', fontsize=10)
    ax_prob.set_xlabel('Probability', fontsize=10)
    ax_hist.set_title('Distribution', fontsize=12, fontweight='bold')
    ax_hist.grid(True, alpha=0.3, axis='y')

    # Plot 3: Statistics table
    table_data = [
        ['Statistic', 'Value'],
        ['Count', f"{stats['count']}"],
        ['Mean', f"{stats['mean']:.4f}"],
        ['Median', f"{stats['median']:.4f}"],
        ['Std Dev', f"{stats['std']:.4f}"],
        ['Min', f"{stats['min']:.4f}"],
        ['Max', f"{stats['max']:.4f}"],
        ['Range', f"{stats['max'] - stats['min']:.4f}"],
        ['1σ Range', f"[{stats['sigma_1_lower']:.4f}, {stats['sigma_1_upper']:.4f}]"],
        ['2σ Range', f"[{stats['sigma_2_lower']:.4f}, {stats['sigma_2_upper']:.4f}]"],
        ['3σ Range', f"[{stats['sigma_3_lower']:.4f}, {stats['sigma_3_upper']:.4f}]"],
        ['Outliers (>3σ)', f"{len(outliers)} ({len(outliers)/len(df_with_outliers)*100:.1f}%)"],
    ]

    table = ax_stats.table(cellText=table_data, cellLoc='left', loc='center',
                           colWidths=[0.3, 0.3])
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 2)

    # Style the table
    for i in range(len(table_data)):
        cell = table[(i, 0)]
        if i == 0:
            cell.set_facecolor('#2C3E50')
            cell.set_text_props(weight='bold', color='white')
            table[(i, 1)].set_facecolor('#2C3E50')
            table[(i, 1)].set_text_props(weight='bold', color='white')
        else:
            cell.set_facecolor('#ECF0F1' if i % 2 == 0 else 'white')
            table[(i, 1)].set_facecolor('#ECF0F1' if i % 2 == 0 else 'white')

    # Add overall title
    fig.suptitle('FWHM Analysis - LIGHT Files', fontsize=16, fontweight='bold', y=0.98)

    plt.tight_layout()

    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"\nPlot saved to: {output_file}")

    plt.show()


def print_summary(df: pd.DataFrame, stats: dict, target_filter: Optional[str] = None):
    """
    Print a text summary of the analysis.

    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame with FWHM data
    stats : dict
        Statistical measures
    target_filter : str, optional
        Target filter used
    """
    print("\n" + "="*70)
    print("FWHM ANALYSIS SUMMARY")
    print("="*70)

    if target_filter:
        print(f"\nTarget Filter: {target_filter}")

    print(f"\nTotal Files Analyzed: {len(df)}")
    print(f"Date Range: {df['datetime'].min()} to {df['datetime'].max()}")

    print(f"\nFWHM Statistics:")
    print(f"  Mean:   {stats['mean']:.4f}")
    print(f"  Median: {stats['median']:.4f}")
    print(f"  Std:    {stats['std']:.4f}")
    print(f"  Min:    {stats['min']:.4f}")
    print(f"  Max:    {stats['max']:.4f}")

    print(f"\nStandard Deviation Ranges:")
    print(f"  1σ: [{stats['sigma_1_lower']:.4f}, {stats['sigma_1_upper']:.4f}]")
    print(f"  2σ: [{stats['sigma_2_lower']:.4f}, {stats['sigma_2_upper']:.4f}]")
    print(f"  3σ: [{stats['sigma_3_lower']:.4f}, {stats['sigma_3_upper']:.4f}]")

    # Count outliers
    df_outliers = identify_outliers(df, 'fwhm', threshold=3.0)
    outliers = df_outliers[df_outliers['is_outlier']]

    print(f"\nOutliers (>3σ): {len(outliers)} ({len(outliers)/len(df)*100:.1f}%)")

    if not outliers.empty:
        print("\nOutlier Files:")
        for _, row in outliers.iterrows():
            print(f"  {row['filename']}: FWHM={row['fwhm']:.4f} ({row['sigma_distance']:.2f}σ)")

    print("\n" + "="*70 + "\n")


# ==============================================================================
# MAIN PROGRAM
# ==============================================================================

def main():
    """Main program entry point."""
    parser = argparse.ArgumentParser(
        description='Analyze FWHM values from astronomical LIGHT files',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze all LIGHT files
  python fwhm_analysis.py /Volumes/FileStore16/ASTRO/CAPTURE_LIBRARY

  # Filter by target
  python fwhm_analysis.py /Volumes/FileStore16/ASTRO/CAPTURE_LIBRARY --target "M31"

  # Save plot to file
  python fwhm_analysis.py /Volumes/FileStore16/ASTRO/CAPTURE_LIBRARY --output fwhm_plot.png

  # Export data to CSV
  python fwhm_analysis.py /Volumes/FileStore16/ASTRO/CAPTURE_LIBRARY --csv fwhm_data.csv
        """
    )

    parser.add_argument('root_path', help='Root directory containing LIGHT files')
    parser.add_argument('--target', '-t', help='Filter by target name (directory or filename)')
    parser.add_argument('--output', '-o', help='Output file for plot (e.g., fwhm_plot.png)')
    parser.add_argument('--csv', help='Export data to CSV file')
    parser.add_argument('--no-plot', action='store_true', help='Skip plotting (useful for data export only)')

    args = parser.parse_args()

    # Check if root path exists
    if not os.path.exists(args.root_path):
        print(f"Error: Path does not exist: {args.root_path}")
        return 1

    # Collect data
    df = collect_fwhm_data(args.root_path, args.target)

    if df.empty:
        print("No LIGHT files with FWHM data found!")
        return 1

    # Calculate statistics
    stats = calculate_statistics(df, 'fwhm')

    # Print summary
    print_summary(df, stats, args.target)

    # Export to CSV if requested
    if args.csv:
        df.to_csv(args.csv, index=False)
        print(f"Data exported to: {args.csv}")

    # Create plot
    if not args.no_plot:
        create_fwhm_plot(df, stats, args.output)

    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())
