"""
Firebase Cloud Functions for Clash Royale Stats Backend.

This module contains all the cloud functions for the Clash Royale stats app:
- sync_cards: Scheduled function to sync cards data every 24 hours
- get_player_profile: Callable function to fetch player profile with caching
- get_player_chests: Callable function to fetch upcoming chests with caching
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import firebase_admin
from firebase_admin import firestore, initialize_app
from firebase_functions import https_fn, scheduler_fn, options

from services.clash_royale_service import ClashRoyaleService, ClashRoyaleAPIError
from utils.cache import is_cache_valid, add_timestamp
from utils.data_normalizer import (
    normalize_card_data,
    normalize_player_data,
    normalize_chests_response
)
from config import (
    COLLECTION_CARDS,
    COLLECTION_PLAYERS,
    SUBCOLLECTION_CHESTS,
    PLAYER_CACHE_TTL,
    CHESTS_CACHE_TTL
)

# Initialize Firebase Admin SDK
firebase_admin.initialize_app()

# Initialize Firestore client
db = firestore.client()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# SCHEDULED FUNCTION: Sync Cards Data
# ============================================================================

@scheduler_fn.on_schedule(
    schedule="0 0 * * *",  # Run daily at midnight UTC
    timezone="UTC",
    memory=options.MemoryOption.MB_256,
    max_instances=1
)
def sync_cards(event: scheduler_fn.ScheduledEvent) -> None:
    """
    Scheduled function to sync cards data from Clash Royale API.

    Runs every 24 hours to keep card data up-to-date.
    Fetches all cards from the API, normalizes the data, and stores in Firestore.

    Args:
        event: The scheduled event that triggered this function
    """
    logger.info("Starting cards synchronization...")

    try:
        # Initialize service
        service = ClashRoyaleService()

        # Fetch cards from API
        logger.info("Fetching cards from Clash Royale API...")
        cards_response = service.get_cards()

        if "items" not in cards_response:
            logger.error("Invalid response format: 'items' key not found")
            return

        cards = cards_response["items"]
        logger.info(f"Fetched {len(cards)} cards from API")

        # Batch write to Firestore
        batch = db.batch()
        cards_ref = db.collection(COLLECTION_CARDS)

        success_count = 0
        for card in cards:
            try:
                # Normalize card data
                normalized_card = normalize_card_data(card)

                # Add timestamp
                normalized_card = add_timestamp(normalized_card)

                # Use card ID as document ID
                card_id = str(normalized_card["id"])
                doc_ref = cards_ref.document(card_id)

                batch.set(doc_ref, normalized_card, merge=True)
                success_count += 1

            except Exception as e:
                logger.error(f"Error processing card {card.get('id', 'unknown')}: {str(e)}")
                continue

        # Commit batch
        batch.commit()
        logger.info(f"Successfully synced {success_count} cards to Firestore")

        # Clean up
        service.close()

    except ClashRoyaleAPIError as e:
        logger.error(f"Clash Royale API error during sync: {str(e)}")
        raise

    except Exception as e:
        logger.error(f"Unexpected error during cards sync: {str(e)}")
        raise


# ============================================================================
# CALLABLE FUNCTION: Get Player Profile
# ============================================================================

@https_fn.on_call(
    memory=options.MemoryOption.MB_256,
    max_instances=10
)
def get_player_profile(req: https_fn.CallableRequest) -> Dict[str, Any]:
    """
    Callable function to fetch player profile with caching.

    Implements a 5-minute cache TTL. If cached data exists and is fresh,
    returns from cache. Otherwise, fetches from API, updates cache, and returns.

    Args:
        req: The callable request containing player_tag

    Returns:
        Dictionary containing player profile data and cache status

    Raises:
        https_fn.HttpsError: If validation fails or API error occurs
    """
    logger.info("get_player_profile called")

    # Validate request data
    if not req.data or "player_tag" not in req.data:
        raise https_fn.HttpsError(
            code=https_fn.FunctionsErrorCode.INVALID_ARGUMENT,
            message="Missing required parameter: player_tag"
        )

    player_tag = req.data["player_tag"]

    if not player_tag or not isinstance(player_tag, str):
        raise https_fn.HttpsError(
            code=https_fn.FunctionsErrorCode.INVALID_ARGUMENT,
            message="player_tag must be a non-empty string"
        )

    # Clean player tag (remove # and spaces)
    clean_tag = player_tag.replace("#", "").replace(" ", "").upper()

    logger.info(f"Fetching profile for player: {clean_tag}")

    try:
        # Check cache in Firestore
        player_ref = db.collection(COLLECTION_PLAYERS).document(clean_tag)
        player_doc = player_ref.get()

        if player_doc.exists:
            cached_data = player_doc.to_dict()
            last_updated = cached_data.get("last_updated")

            # Check if cache is still valid
            if is_cache_valid(last_updated, PLAYER_CACHE_TTL):
                logger.info(f"Cache hit for player {clean_tag}")
                return {
                    "data": cached_data,
                    "cache_hit": True,
                    "cached_at": last_updated.isoformat() if last_updated else None
                }

            logger.info(f"Cache expired for player {clean_tag}")

        else:
            logger.info(f"No cache found for player {clean_tag}")

        # Cache miss or expired - fetch from API
        service = ClashRoyaleService()

        try:
            player_data = service.get_player(clean_tag)
        except ClashRoyaleAPIError as e:
            service.close()
            raise https_fn.HttpsError(
                code=https_fn.FunctionsErrorCode.NOT_FOUND,
                message=f"Player not found or API error: {str(e)}"
            )

        # Normalize data
        normalized_data = normalize_player_data(player_data)

        # Add timestamp
        normalized_data = add_timestamp(normalized_data)

        # Save to Firestore
        player_ref.set(normalized_data, merge=True)

        logger.info(f"Successfully fetched and cached player {clean_tag}")

        # Clean up
        service.close()

        return {
            "data": normalized_data,
            "cache_hit": False,
            "cached_at": normalized_data["last_updated"].isoformat()
        }

    except https_fn.HttpsError:
        # Re-raise HttpsError as-is
        raise

    except Exception as e:
        logger.error(f"Unexpected error fetching player profile: {str(e)}")
        raise https_fn.HttpsError(
            code=https_fn.FunctionsErrorCode.INTERNAL,
            message=f"Internal error: {str(e)}"
        )


# ============================================================================
# CALLABLE FUNCTION: Get Player Upcoming Chests
# ============================================================================

@https_fn.on_call(
    memory=options.MemoryOption.MB_256,
    max_instances=10
)
def get_player_chests(req: https_fn.CallableRequest) -> Dict[str, Any]:
    """
    Callable function to fetch player's upcoming chests with caching.

    Implements a 5-minute cache TTL. If cached data exists and is fresh,
    returns from cache. Otherwise, fetches from API, updates cache, and returns.

    Args:
        req: The callable request containing player_tag

    Returns:
        Dictionary containing upcoming chests data and cache status

    Raises:
        https_fn.HttpsError: If validation fails or API error occurs
    """
    logger.info("get_player_chests called")

    # Validate request data
    if not req.data or "player_tag" not in req.data:
        raise https_fn.HttpsError(
            code=https_fn.FunctionsErrorCode.INVALID_ARGUMENT,
            message="Missing required parameter: player_tag"
        )

    player_tag = req.data["player_tag"]

    if not player_tag or not isinstance(player_tag, str):
        raise https_fn.HttpsError(
            code=https_fn.FunctionsErrorCode.INVALID_ARGUMENT,
            message="player_tag must be a non-empty string"
        )

    # Clean player tag (remove # and spaces)
    clean_tag = player_tag.replace("#", "").replace(" ", "").upper()

    logger.info(f"Fetching upcoming chests for player: {clean_tag}")

    try:
        # Check cache in Firestore subcollection
        # We'll store a single document called 'chests' in the subcollection
        chests_ref = (
            db.collection(COLLECTION_PLAYERS)
            .document(clean_tag)
            .collection(SUBCOLLECTION_CHESTS)
            .document("chests")
        )

        chests_doc = chests_ref.get()

        if chests_doc.exists:
            cached_data = chests_doc.to_dict()
            last_updated = cached_data.get("last_updated")

            # Check if cache is still valid
            if is_cache_valid(last_updated, CHESTS_CACHE_TTL):
                logger.info(f"Cache hit for chests of player {clean_tag}")
                return {
                    "data": cached_data.get("chests", []),
                    "cache_hit": True,
                    "cached_at": last_updated.isoformat() if last_updated else None
                }

            logger.info(f"Cache expired for chests of player {clean_tag}")

        else:
            logger.info(f"No cache found for chests of player {clean_tag}")

        # Cache miss or expired - fetch from API
        service = ClashRoyaleService()

        try:
            chests_data = service.get_player_upcoming_chests(clean_tag)
        except ClashRoyaleAPIError as e:
            service.close()
            raise https_fn.HttpsError(
                code=https_fn.FunctionsErrorCode.NOT_FOUND,
                message=f"Player not found or API error: {str(e)}"
            )

        # Normalize data
        normalized_chests = normalize_chests_response(chests_data)

        # Create document with chests and timestamp
        chests_document = {
            "chests": normalized_chests,
            "last_updated": datetime.now(timezone.utc)
        }

        # Save to Firestore
        chests_ref.set(chests_document)

        logger.info(f"Successfully fetched and cached {len(normalized_chests)} chests for player {clean_tag}")

        # Clean up
        service.close()

        return {
            "data": normalized_chests,
            "cache_hit": False,
            "cached_at": chests_document["last_updated"].isoformat()
        }

    except https_fn.HttpsError:
        # Re-raise HttpsError as-is
        raise

    except Exception as e:
        logger.error(f"Unexpected error fetching player chests: {str(e)}")
        raise https_fn.HttpsError(
            code=https_fn.FunctionsErrorCode.INTERNAL,
            message=f"Internal error: {str(e)}"
        )
