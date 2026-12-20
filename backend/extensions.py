"""Shared objects created once and used everywhere."""
from .workers.job_runner import JobRunner

job_runner = JobRunner()
