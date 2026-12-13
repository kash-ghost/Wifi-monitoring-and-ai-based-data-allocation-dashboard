"""
filter.py — Content Filtering Module (Part 2).

Simulates detection of 18+ websites or restricted domains.
Uses a simple blocklist and keyword matching.
Produces an action (e.g. flag user, throttle).
"""

from typing import Optional, List
from dataclasses import dataclass
import random

# A mock list of blocked domains and keywords
BLOCKED_DOMAINS = ["exampleadult.com", "nsfw-video-hub.net"]
BLOCKED_KEYWORDS = ["porn", "adult", "casino", "gamble"]

@dataclass
class FilterResult:
    is_blocked: bool
    reason: Optional[str] = None

def check_content(domain_or_url: str) -> FilterResult:
    """
    Checks if a domain or URL violates the content policy.
    """
    domain_lower = domain_or_url.lower()

    for blocked in BLOCKED_DOMAINS:
        if blocked in domain_lower:
            return FilterResult(is_blocked=True, reason="18+ Domain Match")

    for keyword in BLOCKED_KEYWORDS:
        if keyword in domain_lower:
            return FilterResult(is_blocked=True, reason=f"Restricted Keyword: {keyword}")

    return FilterResult(is_blocked=False)

def simulate_user_traffic_content() -> Optional[str]:
    """
    For simulation: randomly returns a visited domain.
    10% chance to visit a blocked site, 15% educational, otherwise normal.
    """
    rand = random.random()
    if rand < 0.10:
        return random.choice(BLOCKED_DOMAINS + ["adult-hub.com", "my-casino-bet.com"])
    elif rand < 0.25:
        return "edu-university.edu" # Education priority
    return "general-streaming.com"
