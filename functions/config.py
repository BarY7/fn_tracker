"""
Configuration settings for Clash Royale API backend.
"""
import os

# Clash Royale API Configuration
CLASH_ROYALE_API_BASE_URL = "https://api.clashroyale.com/v1"
CLASH_ROYALE_API_TOKEN = os.environ.get("CLASH_ROYALE_API_TOKEN", "")

# Cache TTL (Time To Live) in seconds
PLAYER_CACHE_TTL = 300  # 5 minutes
CHESTS_CACHE_TTL = 300  # 5 minutes

# Firestore Collection Names
COLLECTION_CARDS = "cards"
COLLECTION_PLAYERS = "players"
SUBCOLLECTION_CHESTS = "upcoming_chests"

# API Request Configuration
API_TIMEOUT = 10  # seconds
MAX_RETRIES = 3
