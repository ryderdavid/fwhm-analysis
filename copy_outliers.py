#!/usr/bin/env python3
"""
Copy FWHM outliers to a separate folder for review.
"""

import os
import shutil
from pathlib import Path
import argparse

from fwhm_analysis import collect_fwhm_data, identify_outliers, calculate_statistics
import pandas as pd


def copy_outliers_to_folder(root_path: str, target_filter: str, sigma_threshold: float = 3.0, upper_only: bool = True):
    """
    Identify FWHM outliers and copy them to an Outliers folder.

    Parameters:
    -----------
    root_path : str
        Root directory to search
    target_filter : str
        Target name to filter by
    sigma_threshold : float
        Number of standard deviations for outlier detection
    upper_only : bool
        If True, only flag high FWHM values (above mean). Default True.
    """
    print(f"Analyzing FWHM data for target: {target_filter}")
    if upper_only:
        print(f"Outlier threshold: >{sigma_threshold}σ ABOVE mean (high FWHM only)\n")
    else:
        print(f"Outlier threshold: >{sigma_threshold}σ from mean (both directions)\n")

    # Collect data
    df = collect_fwhm_data(root_path, target_filter)

    if df.empty:
        print("No LIGHT files with FWHM data found!")
        return 1

    print(f"Found {len(df)} files with FWHM data")

    # Calculate statistics
    stats = calculate_statistics(df, 'fwhm')

    # Identify outliers
    if upper_only:
        # Only flag files with FWHM above mean + threshold * sigma
        upper_limit = stats['mean'] + sigma_threshold * stats['std']
        df['is_outlier'] = df['fwhm'] > upper_limit
        df['sigma_distance'] = (df['fwhm'] - stats['mean']) / stats['std']
        outliers = df[df['is_outlier']].copy()
        print(f"Upper limit: {upper_limit:.4f} (mean + {sigma_threshold}σ)")
    else:
        df_with_outliers = identify_outliers(df, 'fwhm', threshold=sigma_threshold)
        outliers = df_with_outliers[df_with_outliers['is_outlier']]

    if outliers.empty:
        print(f"No outliers found (all files within ±{sigma_threshold}σ)")
        return 0

    print(f"\nFound {len(outliers)} outliers ({len(outliers)/len(df)*100:.1f}%)")

    # Find the target directory (common parent of all files)
    all_paths = [Path(fp) for fp in df['filepath']]

    # Find common parent directory
    common_parent = all_paths[0].parent
    for path in all_paths[1:]:
        # Find common ancestor
        while common_parent not in path.parents and common_parent != path.parent:
            common_parent = common_parent.parent
            if common_parent == Path('/'):
                break

    # Create Outliers folder in the target directory
    outliers_folder = common_parent / "Outliers"
    outliers_folder.mkdir(exist_ok=True)

    print(f"\nOutliers folder: {outliers_folder}")
    print(f"\nCopying {len(outliers)} outlier files...\n")

    # Copy outlier files
    copied_count = 0
    for _, row in outliers.iterrows():
        src_path = Path(row['filepath'])
        dst_path = outliers_folder / src_path.name

        try:
            shutil.copy2(src_path, dst_path)
            print(f"✓ {src_path.name} (FWHM={row['fwhm']:.4f}, {row['sigma_distance']:.2f}σ)")
            copied_count += 1
        except Exception as e:
            print(f"✗ Failed to copy {src_path.name}: {e}")

    print(f"\n{'='*70}")
    print(f"Successfully copied {copied_count}/{len(outliers)} outlier files")
    print(f"Location: {outliers_folder}")
    print(f"{'='*70}\n")

    return 0


def main():
    parser = argparse.ArgumentParser(description='Copy FWHM outlier files to Outliers folder')
    parser.add_argument('root_path', help='Root directory containing LIGHT files')
    parser.add_argument('--target', '-t', required=True, help='Target name to filter by')
    parser.add_argument('--sigma', '-s', type=float, default=3.0,
                       help='Sigma threshold for outliers (default: 3.0)')
    parser.add_argument('--both-directions', action='store_true',
                       help='Flag outliers in both directions (default: upper only)')

    args = parser.parse_args()

    return copy_outliers_to_folder(args.root_path, args.target, args.sigma,
                                   upper_only=not args.both_directions)


if __name__ == '__main__':
    import sys
    sys.exit(main())
