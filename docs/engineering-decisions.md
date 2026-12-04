# Engineering decisions

## Keep the original claims visible

Submitted time is the sum of every entry's duration, including duplicates. Unique time measures coverage of the timeline. Group by date before taking a union so that 09:00 Monday and 09:00 Tuesday count independently. To produce a project's unique total, take the union within each project and date, then sum its dates. A shared minute appears in both projects' totals. Choosing which project should receive a disputed minute requires information the API does not have.

## Report every pair, including nested entries

Two intervals on the same date overlap exactly when `left.start < right.end` and `right.start < left.end`. The half-open convention allows 09:00–10:00 followed by 10:00–11:00. Comparing every pair preserves input positions and reports each conflicting pair once. The batch cap of 100 bounds the work at 4,950 comparisons and the potential number of reported pairs. A larger batch limit would require reviewing both computation and response size.

For unique minutes, sort by start and retain the furthest end already covered. For 09:00–13:00, 10:00–11:00 and 12:00–14:00, the contributions are 240, 0 and 60 minutes. Moving the furthest end back to 11:00 would double-count part of the last interval. Sorting costs O(n log n), followed by one scan per group. The complete audit is O(n²) because it reports pairs.

## Make overtime an explicit policy

Use integer minutes and compare each day's unique total strictly above the configured threshold. At the default, 480 is within the boundary and 481 warns. Two identical five-hour entries produce 600 submitted minutes, 300 unique minutes, one overlap and zero overtime warnings. An unbroken nine-hour shift produces one warning and remains ready for review. The current per-request threshold fits an exploratory review tool. A company-wide policy would require a trusted setting.

## Keep the demonstrator stateless

Requests represent one submitter and local wall-clock dates. There is no employee directory, storage, or payroll approval. These constraints keep the business rules deterministic and make the API reproducible with synthetic records. Overnight shifts, timezone transitions and correction history would require explicit domain rules and additional data.

## What the tests establish

The pytest suite covers the HTTP contract for interval validation, health, dates, duplicates, nested and adjacent entries, totals, input limits, and threshold behavior. The earlier 500-batch check used a per-minute reference to cross-check totals and pairs. Gateway publication, OAuth2 and subscription behavior require integration checks outside the backend test suite.
