#!/usr/bin/env python3
"""
Delete FWHM outlier files from their original locations.
"""

import os
from pathlib import Path
import argparse

from fwhm_analysis import collect_fwhm_data, calculate_statistics


def delete_outliers(root_path: str, target_filter: str, sigma_threshold: float = 2.0,
                   dry_run: bool = False):
    """
    Delete FWHM outlier files from their original locations.

    Parameters:
    -----------
    root_path : str
        Root directory to search
    target_filter : str
        Target name to filter by
    sigma_threshold : float
        Number of standard deviations for outlier detection
    dry_run : bool
        If True, only show what would be deleted without actually deleting
    """
    print(f"Analyzing FWHM data for target: {target_filter}")
    print(f"Outlier threshold: >{sigma_threshold}σ ABOVE mean (high FWHM only)\n")

    # Collect data
    df = collect_fwhm_data(root_path, target_filter)

    if df.empty:
        print("No LIGHT files with FWHM data found!")
        return 1

    print(f"Found {len(df)} files with FWHM data")

    # Calculate statistics
    stats = calculate_statistics(df, 'fwhm')

    # Identify outliers (only upper tail - high FWHM)
    upper_limit = stats['mean'] + sigma_threshold * stats['std']
    df['is_outlier'] = df['fwhm'] > upper_limit
    df['sigma_distance'] = (df['fwhm'] - stats['mean']) / stats['std']
    outliers = df[df['is_outlier']].copy()

    print(f"Mean FWHM: {stats['mean']:.4f}")
    print(f"Std Dev: {stats['std']:.4f}")
    print(f"Upper limit: {upper_limit:.4f} (mean + {sigma_threshold}σ)")

    if outliers.empty:
        print(f"\nNo outliers found (all files ≤ mean + {sigma_threshold}σ)")
        return 0

    print(f"\nFound {len(outliers)} outliers ({len(outliers)/len(df)*100:.1f}%)")

    if dry_run:
        print("\n" + "="*70)
        print("DRY RUN - Files that WOULD be deleted:")
        print("="*70 + "\n")
    else:
        print("\n" + "="*70)
        print("DELETING outlier files from original locations:")
        print("="*70 + "\n")

    # Delete outlier files
    deleted_count = 0
    failed_count = 0

    for _, row in outliers.iterrows():
        file_path = Path(row['filepath'])

        if dry_run:
            print(f"WOULD DELETE: {file_path.name}")
            print(f"  Location: {file_path.parent}")
            print(f"  FWHM: {row['fwhm']:.4f} ({row['sigma_distance']:.2f}σ)")
            print()
            deleted_count += 1
        else:
            try:
                if file_path.exists():
                    file_path.unlink()
                    print(f"✓ Deleted: {file_path.name}")
                    print(f"  FWHM: {row['fwhm']:.4f} ({row['sigma_distance']:.2f}σ)")
                    deleted_count += 1
                else:
                    print(f"⚠ File not found: {file_path.name}")
                    failed_count += 1
            except Exception as e:
                print(f"✗ Failed to delete {file_path.name}: {e}")
                failed_count += 1

    print(f"\n{'='*70}")
    if dry_run:
        print(f"DRY RUN COMPLETE - {deleted_count} files would be deleted")
        print(f"\nTo actually delete these files, run without --dry-run")
    else:
        print(f"DELETION COMPLETE")
        print(f"Successfully deleted: {deleted_count}/{len(outliers)}")
        if failed_count > 0:
            print(f"Failed: {failed_count}")
    print(f"{'='*70}\n")

    return 0


def main():
    parser = argparse.ArgumentParser(
        description='Delete FWHM outlier files from their original locations',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
WARNING: This script PERMANENTLY DELETES files. Use --dry-run first!

Examples:
  # See what would be deleted (RECOMMENDED FIRST)
  python delete_outliers.py /path/to/data --target "M 33" --dry-run

  # Actually delete the files
  python delete_outliers.py /path/to/data --target "M 33"

  # Use different sigma threshold
  python delete_outliers.py /path/to/data --target "M 33" --sigma 3.0
        """
    )
    parser.add_argument('root_path', help='Root directory containing LIGHT files')
    parser.add_argument('--target', '-t', required=True, help='Target name to filter by')
    parser.add_argument('--sigma', '-s', type=float, default=2.0,
                       help='Sigma threshold for outliers (default: 2.0)')
    parser.add_argument('--dry-run', action='store_true',
                       help='Show what would be deleted without actually deleting')

    args = parser.parse_args()

    if not args.dry_run:
        print("\n" + "!"*70)
        print("WARNING: This will PERMANENTLY DELETE files!")
        print("!"*70)
        response = input("\nAre you sure you want to continue? (yes/no): ")
        if response.lower() != 'yes':
            print("\nOperation cancelled.")
            return 0
        print()

    return delete_outliers(args.root_path, args.target, args.sigma, args.dry_run)


if __name__ == '__main__':
    import sys
    sys.exit(main())
