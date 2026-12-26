"""Run as a daily Render Cron Job to refresh administrator-approved directory sources.
Command: python scripts/refresh_institution_sources.py
The crawler checks robots.txt, rejects non-public destinations, and only visits
HTTPS URLs explicitly entered by an administrator in Institution Discovery Desk.
"""
import app

found, errors = app._discover_from_approved_sources(max_sources=50)
print(f"Institution discovery refresh complete: {found} candidate observations; {errors} source errors.")
