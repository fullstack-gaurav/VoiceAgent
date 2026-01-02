"""Ingestion pipeline: enqueue docs, parse -> chunk -> extract -> merge under concurrency limits,
update DocStatus, retry failures.
"""
