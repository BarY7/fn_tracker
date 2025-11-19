"""
Data normalization utilities for Clash Royale API responses.
Flattens nested structures and ensures consistent formatting for Flutter/Dart.
"""
from typing import Any, Dict, List, Optional


def normalize_card_data(card: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize card data from Clash Royale API.

    Flattens nested structures and ensures consistent field naming.

    Args:
        card: Raw card data from API

    Returns:
        Normalized card data
    """
    normalized = {
        "id": card.get("id"),
        "name": card.get("name"),
        "max_level": card.get("maxLevel"),
        "max_evolution_level": card.get("maxEvolutionLevel"),
        "elixir_cost": card.get("elixirCost"),
        "rarity": card.get("rarity"),
    }

    # Flatten icon URLs
    if "iconUrls" in card and card["iconUrls"]:
        icon_urls = card["iconUrls"]
        normalized["icon_url_medium"] = icon_urls.get("medium", "")
        normalized["icon_url_evolution_medium"] = icon_urls.get("evolutionMedium", "")

    return {k: v for k, v in normalized.items() if v is not None}


def normalize_player_data(player: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize player profile data from Clash Royale API.

    Args:
        player: Raw player data from API

    Returns:
        Normalized player data
    """
    normalized = {
        "tag": player.get("tag"),
        "name": player.get("name"),
        "exp_level": player.get("expLevel"),
        "trophies": player.get("trophies"),
        "best_trophies": player.get("bestTrophies"),
        "wins": player.get("wins"),
        "losses": player.get("losses"),
        "battle_count": player.get("battleCount"),
        "three_crown_wins": player.get("threeCrownWins"),
        "challenge_cards_won": player.get("challengeCardsWon"),
        "challenge_max_wins": player.get("challengeMaxWins"),
        "tournament_cards_won": player.get("tournamentCardsWon"),
        "tournament_battle_count": player.get("tournamentBattleCount"),
        "role": player.get("role"),
        "donations": player.get("donations"),
        "donations_received": player.get("donationsReceived"),
        "total_donations": player.get("totalDonations"),
        "war_day_wins": player.get("warDayWins"),
        "clan_cards_collected": player.get("clanCardsCollected"),
        "star_points": player.get("starPoints"),
        "exp_points": player.get("expPoints"),
    }

    # Flatten clan data if present
    if "clan" in player and player["clan"]:
        clan = player["clan"]
        normalized["clan_tag"] = clan.get("tag")
        normalized["clan_name"] = clan.get("name")
        normalized["clan_badge_id"] = clan.get("badgeId")

    # Flatten arena data
    if "arena" in player and player["arena"]:
        arena = player["arena"]
        normalized["arena_id"] = arena.get("id")
        normalized["arena_name"] = arena.get("name")

    # Flatten league statistics
    if "leagueStatistics" in player and player["leagueStatistics"]:
        league_stats = player["leagueStatistics"]
        normalized["current_season_trophies"] = league_stats.get("currentSeason", {}).get("trophies")
        normalized["current_season_best_trophies"] = league_stats.get("currentSeason", {}).get("bestTrophies")
        normalized["best_season_id"] = league_stats.get("bestSeason", {}).get("id")
        normalized["best_season_trophies"] = league_stats.get("bestSeason", {}).get("trophies")
        normalized["previous_season_id"] = league_stats.get("previousSeason", {}).get("id")
        normalized["previous_season_trophies"] = league_stats.get("previousSeason", {}).get("trophies")
        normalized["previous_season_rank"] = league_stats.get("previousSeason", {}).get("rank")

    # Add cards as a sub-array (keep as is for flexibility)
    if "cards" in player:
        normalized["cards"] = [normalize_player_card(card) for card in player["cards"]]

    # Add current favourite card
    if "currentFavouriteCard" in player and player["currentFavouriteCard"]:
        fav_card = player["currentFavouriteCard"]
        normalized["current_favourite_card_id"] = fav_card.get("id")
        normalized["current_favourite_card_name"] = fav_card.get("name")

    # Remove None values
    return {k: v for k, v in normalized.items() if v is not None}


def normalize_player_card(card: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize player card data.

    Args:
        card: Raw card data from player profile

    Returns:
        Normalized card data
    """
    return {
        "id": card.get("id"),
        "name": card.get("name"),
        "level": card.get("level"),
        "max_level": card.get("maxLevel"),
        "count": card.get("count"),
        "rarity": card.get("rarity"),
        "evolution_level": card.get("evolutionLevel"),
        "star_level": card.get("starLevel"),
    }


def normalize_chest_data(chest: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize upcoming chest data.

    Args:
        chest: Raw chest data from API

    Returns:
        Normalized chest data
    """
    return {
        "index": chest.get("index"),
        "name": chest.get("name"),
    }


def normalize_chests_response(chests_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Normalize the full chests API response.

    Args:
        chests_data: Raw chests data from API

    Returns:
        List of normalized chests
    """
    if "items" in chests_data:
        return [normalize_chest_data(chest) for chest in chests_data["items"]]
    return []
