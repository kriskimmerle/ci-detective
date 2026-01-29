#!/usr/bin/env python3
"""
ci-detective - CI failure pattern detector
Analyzes failed CI runs to find recurring issues
"""

import argparse
import json
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional


class GitHubActionsCollector:
    """Collects failed runs from GitHub Actions using gh CLI"""
    
    def __init__(self, repo: Optional[str] = None):
        self.repo = repo
    
    def check_gh_cli(self) -> bool:
        """Check if gh CLI is available"""
        try:
            subprocess.run(['gh', '--version'], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def get_failed_runs(self, limit: int = 50) -> List[Dict]:
        """Fetch recent failed workflow runs"""
        if not self.check_gh_cli():
            print("Error: gh CLI not found. Install from https://cli.github.com", file=sys.stderr)
            sys.exit(1)
        
        cmd = [
            'gh', 'run', 'list',
            '--status', 'failure',
            '--limit', str(limit),
            '--json', 'databaseId,name,headBranch,event,conclusion,createdAt,workflowName'
        ]
        
        if self.repo:
            cmd.extend(['--repo', self.repo])
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return json.loads(result.stdout)
        except subprocess.CalledProcessError as e:
            print(f"Error fetching runs: {e.stderr}", file=sys.stderr)
            return []
    
    def get_run_logs(self, run_id: int) -> Optional[str]:
        """Fetch logs for a specific run"""
        cmd = ['gh', 'run', 'view', str(run_id), '--log-failed']
        
        if self.repo:
            cmd.extend(['--repo', self.repo])
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return result.stdout
        except subprocess.CalledProcessError:
            return None


class PatternDetector:
    """Detects common failure patterns in CI logs"""
    
    # Common CI failure patterns (regex patterns)
    PATTERNS = {
        'flaky_test': [
            r'FAILED.*\(flaky\)',
            r'Test failed on first attempt but passed on retry',
            r'intermittent failure',
        ],
        'timeout': [
            r'timeout',
            r'timed out after \d+',
            r'ETIMEDOUT',
            r'connection timeout',
        ],
        'dependency_error': [
            r'Could not resolve',
            r'Failed to download',
            r'No matching distribution',
            r'Unable to locate package',
            r'ENOTFOUND.*registry',
            r'404.*package not found',
        ],
        'out_of_memory': [
            r'Out of memory',
            r'OOM',
            r'Cannot allocate memory',
            r'Killed.*memory',
        ],
        'permission_denied': [
            r'Permission denied',
            r'EACCES',
            r'Access denied',
            r'insufficient permissions',
        ],
        'connection_error': [
            r'Connection refused',
            r'ECONNREFUSED',
            r'Failed to connect',
            r'Network is unreachable',
        ],
        'assertion_error': [
            r'AssertionError',
            r'assert.*failed',
            r'Expected.*but got',
        ],
        'compilation_error': [
            r'compilation failed',
            r'syntax error',
            r'SyntaxError',
            r'parse error',
        ],
    }
    
    def detect_patterns(self, logs: str) -> Dict[str, int]:
        """Detect patterns in log content"""
        import re
        
        matches = defaultdict(int)
        logs_lower = logs.lower()
        
        for pattern_name, pattern_list in self.PATTERNS.items():
            for pattern in pattern_list:
                if re.search(pattern, logs_lower, re.IGNORECASE):
                    matches[pattern_name] += 1
                    break  # Count each pattern type once per log
        
        return dict(matches)


def analyze_failures(repo: Optional[str] = None, limit: int = 50):
    """Analyze recent CI failures"""
    print(f"🔍 Analyzing last {limit} failed CI runs...\n")
    
    collector = GitHubActionsCollector(repo)
    detector = PatternDetector()
    
    # Fetch failed runs
    runs = collector.get_failed_runs(limit)
    
    if not runs:
        print("No failed runs found or unable to fetch runs.")
        return
    
    print(f"Found {len(runs)} failed runs\n")
    
    # Analyze patterns across all runs
    all_patterns = Counter()
    workflow_failures = Counter()
    branch_failures = Counter()
    
    analyzed_count = 0
    
    for i, run in enumerate(runs, 1):
        run_id = run['databaseId']
        workflow = run.get('workflowName', 'unknown')
        branch = run.get('headBranch', 'unknown')
        
        workflow_failures[workflow] += 1
        branch_failures[branch] += 1
        
        # Fetch and analyze logs (sample first 10 for MVP to avoid rate limiting)
        if analyzed_count < 10:
            print(f"  [{i}/{len(runs)}] Analyzing run {run_id} ({workflow})...", end='\r')
            logs = collector.get_run_logs(run_id)
            
            if logs:
                patterns = detector.detect_patterns(logs)
                all_patterns.update(patterns)
                analyzed_count += 1
    
    print("\n")
    
    # Report findings
    print("=" * 60)
    print("📊 ANALYSIS RESULTS")
    print("=" * 60)
    
    if all_patterns:
        print("\n🔴 Top Failure Patterns:")
        for pattern, count in all_patterns.most_common(5):
            print(f"  • {pattern.replace('_', ' ').title()}: {count} occurrences")
    
    print("\n⚙️  Most Failing Workflows:")
    for workflow, count in workflow_failures.most_common(5):
        print(f"  • {workflow}: {count} failures")
    
    print("\n🌿 Most Failing Branches:")
    for branch, count in branch_failures.most_common(5):
        print(f"  • {branch}: {count} failures")
    
    print("\n" + "=" * 60)
    print(f"\n💡 Analyzed {analyzed_count} run logs out of {len(runs)} failed runs")


def main():
    parser = argparse.ArgumentParser(
        description='Detect patterns in CI failures',
        epilog='Find recurring issues in your CI pipeline'
    )
    
    parser.add_argument(
        '--repo', '-r',
        help='GitHub repository (owner/name), uses current if omitted'
    )
    parser.add_argument(
        '--limit', '-l',
        type=int,
        default=50,
        help='Number of recent failed runs to analyze (default: 50)'
    )
    
    args = parser.parse_args()
    
    analyze_failures(repo=args.repo, limit=args.limit)


if __name__ == '__main__':
    main()
