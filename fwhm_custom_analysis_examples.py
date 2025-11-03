#!/usr/bin/env python3
"""
Example Custom Analyses Using FWHM Analysis Modules

This script demonstrates how to use the modular components from fwhm_analysis.py
for custom astronomical data analysis tasks.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# Import modular components
from fwhm_analysis import (
    collect_fwhm_data,
    calculate_statistics,
    identify_outliers,
    create_fwhm_plot
)


# ==============================================================================
# Example 1: Analyze FWHM Trends by Time of Night
# ==============================================================================

def analyze_fwhm_by_hour(root_path: str, target_filter: str = None):
    """
    Analyze how FWHM varies throughout the night.
    Useful for identifying optimal imaging hours.
    """
    print("\n" + "="*70)
    print("ANALYSIS 1: FWHM Trends by Hour of Night")
    print("="*70 + "\n")

    # Collect data
    df = collect_fwhm_data(root_path, target_filter)

    if df.empty:
        print("No data found!")
        return

    # Extract hour from datetime
    df['hour'] = df['datetime'].dt.hour

    # Calculate statistics by hour
    hourly_stats = df.groupby('hour')['fwhm'].agg([
        ('mean', 'mean'),
        ('std', 'std'),
        ('count', 'count'),
        ('min', 'min'),
        ('max', 'max')
    ]).reset_index()

    print("FWHM Statistics by Hour:")
    print(hourly_stats.to_string(index=False))

    # Find best hour
    best_hour = hourly_stats.loc[hourly_stats['mean'].idxmin()]
    print(f"\nBest Hour: {int(best_hour['hour'])}:00 (Mean FWHM: {best_hour['mean']:.4f})")

    # Visualize
    fig, ax = plt.subplots(figsize=(12, 6))

    ax.errorbar(hourly_stats['hour'], hourly_stats['mean'],
                yerr=hourly_stats['std'], fmt='o-', linewidth=2,
                markersize=8, capsize=5, capthick=2,
                label='Mean ± Std')

    ax.set_xlabel('Hour of Night', fontsize=12, fontweight='bold')
    ax.set_ylabel('FWHM', fontsize=12, fontweight='bold')
    ax.set_title('FWHM Variation Throughout the Night', fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3)
    ax.legend()

    plt.tight_layout()
    plt.savefig('fwhm_by_hour.png', dpi=150)
    print("\nPlot saved: fwhm_by_hour.png")
    plt.close()


# ==============================================================================
# Example 2: Compare Multiple Targets
# ==============================================================================

def compare_targets(root_path: str):
    """
    Compare FWHM statistics across different targets.
    Useful for understanding which targets had better seeing.
    """
    print("\n" + "="*70)
    print("ANALYSIS 2: Target Comparison")
    print("="*70 + "\n")

    # Collect all data
    df = collect_fwhm_data(root_path)

    if df.empty:
        print("No data found!")
        return

    # Calculate statistics by target
    target_stats = []
    for target in df['target'].unique():
        target_df = df[df['target'] == target]
        stats = calculate_statistics(target_df, 'fwhm')
        target_stats.append({
            'target': target,
            'count': stats['count'],
            'mean': stats['mean'],
            'std': stats['std'],
            'min': stats['min'],
            'max': stats['max']
        })

    stats_df = pd.DataFrame(target_stats).sort_values('mean')

    print("Target Statistics (sorted by mean FWHM):")
    print(stats_df.to_string(index=False))

    # Visualize
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

    # Bar plot of mean FWHM
    ax1.barh(stats_df['target'], stats_df['mean'], xerr=stats_df['std'],
             capsize=5, alpha=0.7, color='#4A90E2')
    ax1.set_xlabel('Mean FWHM', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Target', fontsize=12, fontweight='bold')
    ax1.set_title('Mean FWHM by Target', fontsize=14, fontweight='bold')
    ax1.grid(True, alpha=0.3, axis='x')

    # Box plot
    target_data = [df[df['target'] == target]['fwhm'].values
                   for target in stats_df['target']]
    ax2.boxplot(target_data, labels=stats_df['target'].values, vert=False)
    ax2.set_xlabel('FWHM', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Target', fontsize=12, fontweight='bold')
    ax2.set_title('FWHM Distribution by Target', fontsize=14, fontweight='bold')
    ax2.grid(True, alpha=0.3, axis='x')

    plt.tight_layout()
    plt.savefig('fwhm_target_comparison.png', dpi=150)
    print("\nPlot saved: fwhm_target_comparison.png")
    plt.close()


# ==============================================================================
# Example 3: Identify Best Imaging Sessions
# ==============================================================================

def find_best_sessions(root_path: str, target_filter: str = None, top_n: int = 5):
    """
    Identify the best imaging sessions (by date) based on mean FWHM.
    """
    print("\n" + "="*70)
    print(f"ANALYSIS 3: Top {top_n} Best Imaging Sessions")
    print("="*70 + "\n")

    # Collect data
    df = collect_fwhm_data(root_path, target_filter)

    if df.empty:
        print("No data found!")
        return

    # Extract date from datetime
    df['date'] = df['datetime'].dt.date

    # Calculate statistics by date
    session_stats = df.groupby('date')['fwhm'].agg([
        ('mean', 'mean'),
        ('std', 'std'),
        ('count', 'count'),
        ('min', 'min')
    ]).reset_index()

    # Sort by mean FWHM (lower is better)
    session_stats = session_stats.sort_values('mean')

    print(f"Top {top_n} Sessions (lowest mean FWHM):")
    print(session_stats.head(top_n).to_string(index=False))

    print(f"\nBottom {top_n} Sessions (highest mean FWHM):")
    print(session_stats.tail(top_n).to_string(index=False))

    return session_stats


# ==============================================================================
# Example 4: Detect FWHM Trends Over Long Periods
# ==============================================================================

def analyze_long_term_trends(root_path: str, target_filter: str = None):
    """
    Analyze FWHM trends over weeks/months to identify seasonal patterns.
    """
    print("\n" + "="*70)
    print("ANALYSIS 4: Long-Term FWHM Trends")
    print("="*70 + "\n")

    # Collect data
    df = collect_fwhm_data(root_path, target_filter)

    if df.empty:
        print("No data found!")
        return

    # Calculate rolling averages
    df = df.sort_values('datetime').reset_index(drop=True)
    df['date'] = df['datetime'].dt.date

    # Daily statistics
    daily_stats = df.groupby('date')['fwhm'].agg([
        ('mean', 'mean'),
        ('std', 'std'),
        ('count', 'count')
    ]).reset_index()

    # Calculate 7-day rolling average
    daily_stats['rolling_mean_7d'] = daily_stats['mean'].rolling(window=7, min_periods=1).mean()

    print("Date range:", daily_stats['date'].min(), "to", daily_stats['date'].max())
    print(f"Total days: {len(daily_stats)}")

    # Visualize
    fig, ax = plt.subplots(figsize=(14, 6))

    # Plot daily means
    ax.scatter(daily_stats['date'], daily_stats['mean'], alpha=0.4,
               s=50, label='Daily Mean')

    # Plot rolling average
    ax.plot(daily_stats['date'], daily_stats['rolling_mean_7d'],
            color='red', linewidth=2, label='7-Day Rolling Average')

    # Add overall mean
    overall_mean = df['fwhm'].mean()
    ax.axhline(y=overall_mean, color='green', linestyle='--',
               linewidth=2, label=f'Overall Mean: {overall_mean:.3f}')

    ax.set_xlabel('Date', fontsize=12, fontweight='bold')
    ax.set_ylabel('FWHM', fontsize=12, fontweight='bold')
    ax.set_title('Long-Term FWHM Trends', fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3)
    ax.legend()

    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig('fwhm_long_term_trends.png', dpi=150)
    print("\nPlot saved: fwhm_long_term_trends.png")
    plt.close()


# ==============================================================================
# Example 5: Filter and Export High-Quality Frames
# ==============================================================================

def export_high_quality_frames(root_path: str, target_filter: str = None,
                               sigma_threshold: float = 1.0, output_file: str = 'best_frames.csv'):
    """
    Export a list of high-quality frames (FWHM within sigma threshold of mean).
    Useful for creating integration lists.
    """
    print("\n" + "="*70)
    print(f"ANALYSIS 5: Export High-Quality Frames (≤{sigma_threshold}σ from mean)")
    print("="*70 + "\n")

    # Collect data
    df = collect_fwhm_data(root_path, target_filter)

    if df.empty:
        print("No data found!")
        return

    # Calculate statistics
    stats = calculate_statistics(df, 'fwhm')

    # Identify high-quality frames
    upper_limit = stats['mean'] + sigma_threshold * stats['std']
    high_quality = df[df['fwhm'] <= upper_limit].copy()

    print(f"Total frames: {len(df)}")
    print(f"High-quality frames: {len(high_quality)} ({len(high_quality)/len(df)*100:.1f}%)")
    print(f"FWHM threshold: ≤ {upper_limit:.4f}")
    print(f"Mean FWHM of selected frames: {high_quality['fwhm'].mean():.4f}")

    # Sort by FWHM (best first)
    high_quality = high_quality.sort_values('fwhm').reset_index(drop=True)

    # Export
    high_quality[['filename', 'filepath', 'fwhm', 'datetime', 'target']].to_csv(
        output_file, index=False
    )
    print(f"\nHigh-quality frame list exported to: {output_file}")

    # Show top 10
    print("\nTop 10 frames:")
    print(high_quality[['filename', 'fwhm']].head(10).to_string(index=False))

    return high_quality


# ==============================================================================
# Example 6: Correlation Analysis
# ==============================================================================

def analyze_fwhm_correlations(root_path: str, target_filter: str = None):
    """
    Analyze correlations between FWHM and other factors.
    """
    print("\n" + "="*70)
    print("ANALYSIS 6: FWHM Correlation Analysis")
    print("="*70 + "\n")

    # Collect data
    df = collect_fwhm_data(root_path, target_filter)

    if df.empty:
        print("No data found!")
        return

    # Add derived features
    df['hour'] = df['datetime'].dt.hour
    df['day_of_year'] = df['datetime'].dt.dayofyear
    df['time_since_start'] = (df['datetime'] - df['datetime'].min()).dt.total_seconds() / 3600

    # Calculate correlations
    correlations = {
        'Hour of Night': df[['hour', 'fwhm']].corr().iloc[0, 1],
        'Day of Year': df[['day_of_year', 'fwhm']].corr().iloc[0, 1],
        'Time Since First Frame': df[['time_since_start', 'fwhm']].corr().iloc[0, 1],
    }

    print("Correlations with FWHM:")
    for factor, corr in correlations.items():
        print(f"  {factor}: {corr:.4f}")

    # Visualize
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))

    # Hour vs FWHM
    axes[0].scatter(df['hour'], df['fwhm'], alpha=0.5)
    axes[0].set_xlabel('Hour of Night', fontweight='bold')
    axes[0].set_ylabel('FWHM', fontweight='bold')
    axes[0].set_title(f'Hour vs FWHM (r={correlations["Hour of Night"]:.3f})')
    axes[0].grid(True, alpha=0.3)

    # Day of year vs FWHM
    axes[1].scatter(df['day_of_year'], df['fwhm'], alpha=0.5)
    axes[1].set_xlabel('Day of Year', fontweight='bold')
    axes[1].set_ylabel('FWHM', fontweight='bold')
    axes[1].set_title(f'Day vs FWHM (r={correlations["Day of Year"]:.3f})')
    axes[1].grid(True, alpha=0.3)

    # Time since start vs FWHM
    axes[2].scatter(df['time_since_start'], df['fwhm'], alpha=0.5)
    axes[2].set_xlabel('Hours Since Session Start', fontweight='bold')
    axes[2].set_ylabel('FWHM', fontweight='bold')
    axes[2].set_title(f'Time vs FWHM (r={correlations["Time Since First Frame"]:.3f})')
    axes[2].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig('fwhm_correlations.png', dpi=150)
    print("\nPlot saved: fwhm_correlations.png")
    plt.close()


# ==============================================================================
# Main: Run All Examples
# ==============================================================================

def main():
    """Run all example analyses."""
    import argparse

    parser = argparse.ArgumentParser(
        description='Example custom FWHM analyses',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('root_path', help='Root directory containing LIGHT files')
    parser.add_argument('--target', '-t', help='Filter by target name')
    parser.add_argument('--analysis', '-a', type=int, choices=range(1, 7),
                       help='Run specific analysis (1-6), or all if not specified')

    args = parser.parse_args()

    analyses = {
        1: lambda: analyze_fwhm_by_hour(args.root_path, args.target),
        2: lambda: compare_targets(args.root_path),
        3: lambda: find_best_sessions(args.root_path, args.target),
        4: lambda: analyze_long_term_trends(args.root_path, args.target),
        5: lambda: export_high_quality_frames(args.root_path, args.target),
        6: lambda: analyze_fwhm_correlations(args.root_path, args.target),
    }

    if args.analysis:
        # Run specific analysis
        analyses[args.analysis]()
    else:
        # Run all analyses
        for i in range(1, 7):
            try:
                analyses[i]()
            except Exception as e:
                print(f"\nError in analysis {i}: {e}")
                continue

    print("\n" + "="*70)
    print("All analyses complete!")
    print("="*70 + "\n")


if __name__ == '__main__':
    import sys
    sys.exit(main())
