"""
Service class for interacting with the Clash Royale API.
"""
import requests
from typing import Dict, Any, Optional
import logging
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import (
    CLASH_ROYALE_API_BASE_URL,
    CLASH_ROYALE_API_TOKEN,
    API_TIMEOUT,
    MAX_RETRIES
)

logger = logging.getLogger(__name__)


class ClashRoyaleAPIError(Exception):
    """Custom exception for Clash Royale API errors."""
    pass


class ClashRoyaleService:
    """
    Service for interacting with the Clash Royale API.

    Handles authentication, request formatting, error handling, and retry logic.
    """

    def __init__(self, api_token: Optional[str] = None):
        """
        Initialize the Clash Royale service.

        Args:
            api_token: API token for authentication. If None, uses config default.
        """
        self.base_url = CLASH_ROYALE_API_BASE_URL
        self.api_token = api_token or CLASH_ROYALE_API_TOKEN

        if not self.api_token:
            raise ValueError("Clash Royale API token is required")

        self.session = self._create_session()

    def _create_session(self) -> requests.Session:
        """
        Create a requests session with retry logic and authentication.

        Returns:
            Configured requests session
        """
        session = requests.Session()

        # Configure retry strategy
        retry_strategy = Retry(
            total=MAX_RETRIES,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"]
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("https://", adapter)
        session.mount("http://", adapter)

        # Set default headers
        session.headers.update({
            "Authorization": f"Bearer {self.api_token}",
            "Accept": "application/json"
        })

        return session

    def _make_request(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Make a request to the Clash Royale API.

        Args:
            endpoint: API endpoint (e.g., '/cards')
            params: Optional query parameters

        Returns:
            JSON response as dictionary

        Raises:
            ClashRoyaleAPIError: If the request fails
        """
        url = f"{self.base_url}{endpoint}"

        try:
            logger.info(f"Making request to: {endpoint}")
            response = self.session.get(url, params=params, timeout=API_TIMEOUT)
            response.raise_for_status()

            return response.json()

        except requests.exceptions.HTTPError as e:
            status_code = e.response.status_code
            error_msg = f"HTTP {status_code} error for {endpoint}"

            try:
                error_detail = e.response.json()
                error_msg += f": {error_detail}"
            except ValueError:
                error_msg += f": {e.response.text}"

            logger.error(error_msg)
            raise ClashRoyaleAPIError(error_msg) from e

        except requests.exceptions.Timeout as e:
            error_msg = f"Timeout error for {endpoint}"
            logger.error(error_msg)
            raise ClashRoyaleAPIError(error_msg) from e

        except requests.exceptions.RequestException as e:
            error_msg = f"Request error for {endpoint}: {str(e)}"
            logger.error(error_msg)
            raise ClashRoyaleAPIError(error_msg) from e

    def get_cards(self) -> Dict[str, Any]:
        """
        Fetch all cards from the Clash Royale API.

        Returns:
            Dictionary containing cards data

        Raises:
            ClashRoyaleAPIError: If the request fails
        """
        return self._make_request("/cards")

    def get_player(self, player_tag: str) -> Dict[str, Any]:
        """
        Fetch player profile by player tag.

        Args:
            player_tag: Player tag (with or without #)

        Returns:
            Dictionary containing player data

        Raises:
            ClashRoyaleAPIError: If the request fails
        """
        # Remove # if present and URL encode
        clean_tag = player_tag.replace("#", "")
        encoded_tag = requests.utils.quote(f"#{clean_tag}")

        return self._make_request(f"/players/{encoded_tag}")

    def get_player_upcoming_chests(self, player_tag: str) -> Dict[str, Any]:
        """
        Fetch upcoming chests for a player.

        Args:
            player_tag: Player tag (with or without #)

        Returns:
            Dictionary containing upcoming chests data

        Raises:
            ClashRoyaleAPIError: If the request fails
        """
        # Remove # if present and URL encode
        clean_tag = player_tag.replace("#", "")
        encoded_tag = requests.utils.quote(f"#{clean_tag}")

        return self._make_request(f"/players/{encoded_tag}/upcomingchests")

    def get_player_battle_log(self, player_tag: str) -> Dict[str, Any]:
        """
        Fetch battle log for a player.

        Args:
            player_tag: Player tag (with or without #)

        Returns:
            Dictionary containing battle log data

        Raises:
            ClashRoyaleAPIError: If the request fails
        """
        # Remove # if present and URL encode
        clean_tag = player_tag.replace("#", "")
        encoded_tag = requests.utils.quote(f"#{clean_tag}")

        return self._make_request(f"/players/{encoded_tag}/battlelog")

    def close(self):
        """Close the session."""
        if self.session:
            self.session.close()
