#!/usr/bin/env python3
"""
check-workspace.py — Vibe-DeFi workspace validation script

Usage:
  python scripts/check-workspace.py --verbose
  python scripts/check-workspace.py --json
  python scripts/check-workspace.py --no-color
  python scripts/check-workspace.py --check-all
"""

import os
import sys
import json
import subprocess

VERBOSE = '--verbose' in sys.argv
JSON_OUT = '--json' in sys.argv
NO_COLOR = '--no-color' in sys.argv
CHECK_ALL = '--check-all' in sys.argv

if NO_COLOR:
    C = dict(reset='', bold='', green='', yellow='', red='', cyan='', blue='')
else:
    C = dict(
        reset='\x1b[0m', bold='\x1b[1m',
        green='\x1b[32m', yellow='\x1b[33m',
        red='\x1b[31m', cyan='\x1b[36m',
        blue='\x1b[34m',
    )

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def info(msg):
    if VERBOSE:
        print(f"{C['cyan']}[INFO]{C['reset']} {msg}")


def ok(msg):
    print(f"{C['green']}✓{C['reset']} {msg}")


def warn(msg):
    print(f"{C['yellow']}⚠{C['reset']} {msg}")


def err(msg):
    print(f"{C['red']}✗{C['reset']} {msg}")


def check_dir(dirname, label):
    full = os.path.join(ROOT, dirname)
    if not os.path.isdir(full):
        err(f"Missing directory: {label} ({dirname})")
        return False
    info(f"Found directory: {label} ({dirname})")
    return True


def check_file(filepath, label):
    full = os.path.join(ROOT, filepath)
    if not os.path.isfile(full):
        err(f"Missing file: {label} ({filepath})")
        return False
    info(f"Found file: {label} ({filepath})")
    return True


def run_npm_test():
    try:
        result = subprocess.run(
            ['npm', 'test', '--', '--run'],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        return result.returncode == 0, result.stdout + result.stderr
    except Exception as e:
        return False, str(e)


def run_lint():
    try:
        result = subprocess.run(
            ['npx', 'eslint', '.', '--max-warnings=0'],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        return result.returncode == 0, result.stdout + result.stderr
    except Exception as e:
        return False, str(e)


def emit_json(results):
    """Output machine-readable JSON to stdout."""
    if JSON_OUT:
        print(json.dumps(results, indent=2, default=str))


def main():
    print(f"{C['bold']}Vibe-DeFi — Workspace Check{C['reset']}\n")

    results = {
        'passed': True,
        'directories': {},
        'files': {},
        'packages': {},
        'errors': [],
        'warnings': [],
        'test_result': None,
        'lint_result': None,
    }

    results['directories'] = {
        'apps/web/src': check_dir('apps/web/src', 'Web app source'),
        'apps/api/src': check_dir('apps/api/src', 'API source'),
        'packages': check_dir('packages', 'Packages'),
    }

    results['files'] = {
        'package.json': check_file('package.json', 'Root package manifest'),
        'tsconfig.json': check_file('tsconfig.json', 'TypeScript config'),
        'turbo.json': check_file('turbo.json', 'Turborepo config'),
    }

    pkgs_dir = os.path.join(ROOT, 'packages')
    if os.path.isdir(pkgs_dir):
        for pkg in sorted(os.listdir(pkgs_dir)):
            pkg_json = os.path.join(pkgs_dir, pkg, 'package.json')
            exists = os.path.isfile(pkg_json)
            results['packages'][pkg] = exists
            if exists:
                ok(f"Package: {pkg}")
            else:
                warn(f"Package directory missing package.json: {pkg}")

    if CHECK_ALL:
        info("\n--- Running Tests ---")
        tests_ok, test_out = run_npm_test()
        results['test_result'] = {'passed': tests_ok, 'output': test_out[:500]}
        if tests_ok:
            ok("All tests passed")
        else:
            err("Tests failed")
            if VERBOSE:
                print(test_out[:2000])

        info("\n--- Running Lint ---")
        lint_ok, lint_out = run_lint()
        results['lint_result'] = {'passed': lint_ok, 'output': lint_out[:500]}
        if lint_ok:
            ok("Lint passed")
        else:
            warn("Lint had issues")
            if VERBOSE:
                print(lint_out[:2000])

    print('')

    dirs_ok = all(v is not False for v in results['directories'].values())
    files_ok = all(v is not False for v in results['files'].values())
    if dirs_ok and files_ok:
        ok("Workspace structure looks good")

    results['passed'] = dirs_ok and files_ok
    emit_json(results)

    sys.exit(0 if results['passed'] else 1)


if __name__ == '__main__':
    main()
