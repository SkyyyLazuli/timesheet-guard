import re
from collections import defaultdict
from datetime import date, time
from itertools import combinations
from typing import Literal, Self

from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator, model_validator

app = FastAPI(title="Timesheet Guard", version="0.2.0")

Interval = tuple[int, int]


class Entry(BaseModel):
    day: date
    project: str = Field(min_length=1, max_length=80, pattern=r"\S")
    start: time = Field(description="Local start time in HH:MM format", examples=["09:00"])
    end: time = Field(description="Local end time in HH:MM format", examples=["10:30"])

    @field_validator("day", mode="before")
    @classmethod
    def validate_date_format(cls, value: object) -> object:
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("Use a calendar date in YYYY-MM-DD format")
        return value

    @field_validator("start", "end", mode="before")
    @classmethod
    def validate_time_format(cls, value: object) -> object:
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}", value):
            raise ValueError("Use local times in HH:MM format, without seconds or offsets")
        return value

    @model_validator(mode="after")
    def validate_interval(self) -> Self:
        if self.end <= self.start:
            raise ValueError("End must be after start on the same day")
        return self


class AuditRequest(BaseModel):
    entries: list[Entry] = Field(min_length=1, max_length=100)
    daily_threshold_minutes: int = Field(
        default=480, strict=True, ge=1, le=1440,
        description="Warn when unique working minutes on a date exceed this threshold.",
    )


class OverlapIssue(BaseModel):
    type: Literal["overlap"] = "overlap"
    entries: tuple[int, int]
    day: date


class DailyHoursWarning(BaseModel):
    type: Literal["daily_hours_exceeded"] = "daily_hours_exceeded"
    day: date
    unique_minutes: int
    threshold_minutes: int


class AuditResult(BaseModel):
    ready_for_review: bool
    submitted_minutes: int
    minutes_by_project: dict[str, int]
    minutes_by_day: dict[date, int]
    issues: list[OverlapIssue]
    unique_minutes: int
    unique_minutes_by_project: dict[str, int]
    unique_minutes_by_day: dict[date, int]
    daily_threshold_minutes: int
    warnings: list[DailyHoursWarning]


def minutes(value: time) -> int:
    return value.hour * 60 + value.minute


def count_unique_minutes(intervals: list[Interval]) -> int:
    """Count the union of intervals from one date."""
    total = 0
    covered_until = 0
    for start, end in sorted(intervals):
        # Count only the part of this interval beyond the time already covered.
        total += max(0, end - max(start, covered_until))
        covered_until = max(covered_until, end)
    return total


@app.get("/")
def home():
    return {"service": "Timesheet Guard", "docs": "/docs", "purpose": "Check time entries before submission"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/audit")
def audit(payload: AuditRequest) -> AuditResult:
    submitted_by_project: dict[str, int] = defaultdict(int)
    submitted_by_day: dict[date, int] = defaultdict(int)
    intervals_by_day: dict[date, list[Interval]] = defaultdict(list)
    intervals_by_project_day: dict[tuple[str, date], list[Interval]] = defaultdict(list)

    for entry in payload.entries:
        project = entry.project.strip()
        start, end = minutes(entry.start), minutes(entry.end)
        duration = end - start
        submitted_by_project[project] += duration
        submitted_by_day[entry.day] += duration
        intervals_by_day[entry.day].append((start, end))
        intervals_by_project_day[project, entry.day].append((start, end))

    issues = []
    for (i, left), (j, right) in combinations(enumerate(payload.entries), 2):
        if left.day == right.day and left.start < right.end and right.start < left.end:
            issues.append(OverlapIssue(entries=(i + 1, j + 1), day=left.day))

    unique_by_day = {
        day: count_unique_minutes(intervals) for day, intervals in intervals_by_day.items()
    }
    unique_by_project: dict[str, int] = defaultdict(int)
    for (project, _day), intervals in intervals_by_project_day.items():
        unique_by_project[project] += count_unique_minutes(intervals)

    warnings = [
        DailyHoursWarning(
            day=day, unique_minutes=total, threshold_minutes=payload.daily_threshold_minutes
        )
        for day, total in sorted(unique_by_day.items())
        if total > payload.daily_threshold_minutes
    ]

    return AuditResult(
        ready_for_review=not issues,
        submitted_minutes=sum(submitted_by_day.values()),
        minutes_by_project=submitted_by_project,
        minutes_by_day=submitted_by_day,
        issues=issues,
        unique_minutes=sum(unique_by_day.values()),
        unique_minutes_by_project=unique_by_project,
        unique_minutes_by_day=unique_by_day,
        daily_threshold_minutes=payload.daily_threshold_minutes,
        warnings=warnings,
    )
