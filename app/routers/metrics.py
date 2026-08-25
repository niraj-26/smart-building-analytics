"""
Deprecated compatibility module.

All analytics endpoints are now defined in app.routers.analytics.
This module is intentionally not included by app.main to avoid
duplicate /metrics routes and conflicting response schemas.
"""
