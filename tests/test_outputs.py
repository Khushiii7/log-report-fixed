import json
import re
from collections import Counter
from pathlib import Path

REPORT_PATH = Path("/app/report.json")
LOG_PATH = Path("/app/access.log")

REQUIRED_KEYS = {"total_requests", "unique_ips", "top_path"}


def _compute_expected():
    """Independently recompute the expected values from the raw log, so the
    verifier never trusts a value the agent produced."""
    paths, ips, total = Counter(), set(), 0
    with open(LOG_PATH) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            total += 1
            ips.add(line.split()[0])
            m = re.search(r'"(?:GET|POST|PUT|DELETE|HEAD|PATCH) (\S+) ', line)
            if m:
                paths[m.group(1)] += 1
    max_count = max(paths.values())
    tied_top_paths = {p for p, c in paths.items() if c == max_count}
    return total, len(ips), tied_top_paths


def _load_report():
    assert REPORT_PATH.exists(), f"expected a report at {REPORT_PATH}, but it does not exist"
    text = REPORT_PATH.read_text()
    assert text.strip(), f"{REPORT_PATH} exists but is empty"
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise AssertionError(f"{REPORT_PATH} is not valid JSON: {e}")


def test_report_has_exactly_the_required_keys():
    """Covers the report-shape requirement in instruction.md: the JSON object
    must contain exactly total_requests, unique_ips, and top_path (no extra
    top-level keys) with the correct types."""
    report = _load_report()
    assert set(report.keys()) == REQUIRED_KEYS, (
        f"expected exactly the keys {sorted(REQUIRED_KEYS)}, got {sorted(report.keys())}"
    )
    assert isinstance(report["total_requests"], int), "total_requests must be an integer"
    assert isinstance(report["unique_ips"], int), "unique_ips must be an integer"
    assert isinstance(report["top_path"], str), "top_path must be a string"


def test_total_requests_matches_nonempty_line_count():
    """Covers instruction.md criterion 1: total_requests must equal the count
    of non-empty lines in /app/access.log."""
    expected_total, _, _ = _compute_expected()
    report = _load_report()
    assert report["total_requests"] == expected_total, (
        f"expected total_requests == {expected_total}, got {report['total_requests']}"
    )


def test_unique_ips_matches_distinct_client_count():
    """Covers instruction.md criterion 2: unique_ips must equal the count of
    distinct client IP addresses (first field) across all lines."""
    _, expected_unique_ips, _ = _compute_expected()
    report = _load_report()
    assert report["unique_ips"] == expected_unique_ips, (
        f"expected unique_ips == {expected_unique_ips}, got {report['unique_ips']}"
    )


def test_top_path_is_the_most_frequent_request_path():
    """Covers instruction.md criterion 3: top_path must be a path with the
    highest request frequency (ties are acceptable, per the instruction)."""
    _, _, expected_tied_top_paths = _compute_expected()
    report = _load_report()
    assert report["top_path"] in expected_tied_top_paths, (
        f"expected top_path to be one of {sorted(expected_tied_top_paths)} "
        f"(the most frequent path/paths), got {report['top_path']!r}"
    )
