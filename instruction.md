There's an Apache-style access log at /app/access.log. Parse it and write a JSON summary report to /app/report.json.

Each non-empty line in the log looks like this:

192.168.0.1 - - [16/Jun/2026:10:00:01 +0000] "GET /index.html HTTP/1.1" 200 1024

The report you write to /app/report.json must be a single JSON object with exactly these three keys:

1. `total_requests` — an integer count of the non-empty lines in the log.
2. `unique_ips` — an integer count of distinct client IP addresses (the first field on each line).
3. `top_path` — a string giving the request path (e.g. `/index.html`) that appears most often across all requests. If there's a tie for most frequent, any one of the tied paths is acceptable.

Write the file with plain `json.dump` or equivalent — no extra top-level keys, and the three keys above must be present with the correct types (two integers, one string).

You have 120 seconds to complete this task.
