# Clash Royale Stats Backend

A high-performance caching backend for a Clash Royale stats mobile app, built with Firebase Cloud Functions (2nd Gen) and Firestore.

## Overview

This backend provides optimized API endpoints for a Flutter mobile app similar to "Stats Royale" or "Standard Stats". Instead of calling the Clash Royale API directly from mobile devices, this backend:

- Fetches data from the official Clash Royale API
- Normalizes and flattens nested JSON structures for easy Flutter/Dart consumption
- Implements intelligent caching with TTL (Time To Live) strategies
- Stores data in Firestore for fast, scalable access

## Features

- **Scheduled Card Sync**: Automatically syncs card data every 24 hours
- **Player Profile Caching**: 5-minute cache for player profiles
- **Upcoming Chests Caching**: 5-minute cache for upcoming chests
- **Error Handling**: Robust error handling with retry logic
- **Data Normalization**: Flattened data structures optimized for mobile apps
- **Scalable Architecture**: Built on Firebase Cloud Functions v2 with auto-scaling

## Tech Stack

- **Language**: Python 3.11
- **Platform**: Firebase Cloud Functions (2nd Gen)
- **Database**: Google Cloud Firestore
- **External API**: Official Clash Royale API
- **Libraries**: `firebase-admin`, `firebase-functions`, `requests`

## Project Structure

```
fn_tracker/
├── functions/
│   ├── main.py                      # Cloud Functions definitions
│   ├── config.py                    # Configuration settings
│   ├── requirements.txt             # Python dependencies
│   ├── services/
│   │   ├── __init__.py
│   │   └── clash_royale_service.py  # Clash Royale API service
│   └── utils/
│       ├── __init__.py
│       ├── cache.py                 # Caching utilities
│       └── data_normalizer.py       # Data normalization utilities
├── .env.example                     # Environment variables template
├── .gitignore
└── README.md
```

## Prerequisites

1. **Firebase Project**: Create a project at [Firebase Console](https://console.firebase.google.com/)
2. **Clash Royale API Token**: Get your token from [Clash Royale Developer Portal](https://developer.clashroyale.com/)
3. **Firebase CLI**: Install the Firebase CLI tool
4. **Python 3.11**: Ensure Python 3.11 is installed

## Setup Instructions

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd fn_tracker
```

### 2. Install Firebase CLI

```bash
npm install -g firebase-tools
```

### 3. Login to Firebase

```bash
firebase login
```

### 4. Initialize Firebase (if not already done)

```bash
firebase init functions
```

Select:
- Python as the language
- Your existing Firebase project
- Do NOT overwrite existing files

### 5. Configure Environment Variables

Set your Clash Royale API token:

```bash
firebase functions:config:set clash_royale.api_token="YOUR_API_TOKEN_HERE"
```

For local testing, create a `.env` file:

```bash
cp .env.example .env
# Edit .env and add your API token
```

### 6. Install Python Dependencies

```bash
cd functions
pip install -r requirements.txt
```

### 7. Deploy to Firebase

```bash
firebase deploy --only functions
```

## Cloud Functions

### 1. `sync_cards` (Scheduled Function)

**Schedule**: Runs every 24 hours at midnight UTC

**Purpose**: Synchronizes all card data from the Clash Royale API to Firestore

**Firestore Structure**:
```
cards/
  {card_id}/
    - id
    - name
    - max_level
    - max_evolution_level
    - elixir_cost
    - rarity
    - icon_url_medium
    - icon_url_evolution_medium
    - last_updated
```

### 2. `get_player_profile` (Callable Function)

**Request Format**:
```json
{
  "player_tag": "#PLAYER_TAG"
}
```

**Response Format**:
```json
{
  "data": {
    "tag": "#PLAYER_TAG",
    "name": "Player Name",
    "exp_level": 50,
    "trophies": 5000,
    "best_trophies": 5500,
    "wins": 1000,
    "losses": 500,
    "clan_tag": "#CLAN_TAG",
    "clan_name": "Clan Name",
    "arena_name": "Arena Name",
    "cards": [...],
    "last_updated": "2025-11-19T00:00:00+00:00"
  },
  "cache_hit": false,
  "cached_at": "2025-11-19T00:00:00+00:00"
}
```

**Caching Strategy**:
- Cache TTL: 5 minutes
- Storage: `players/{player_tag}`

### 3. `get_player_chests` (Callable Function)

**Request Format**:
```json
{
  "player_tag": "#PLAYER_TAG"
}
```

**Response Format**:
```json
{
  "data": [
    {
      "index": 0,
      "name": "Silver Chest"
    },
    {
      "index": 1,
      "name": "Golden Chest"
    }
  ],
  "cache_hit": true,
  "cached_at": "2025-11-19T00:00:00+00:00"
}
```

**Caching Strategy**:
- Cache TTL: 5 minutes
- Storage: `players/{player_tag}/upcoming_chests/chests`

## Flutter Integration

### Add Firebase to Your Flutter App

```yaml
# pubspec.yaml
dependencies:
  firebase_core: ^latest_version
  cloud_functions: ^latest_version
```

### Example: Calling Cloud Functions from Flutter

```dart
import 'package:cloud_functions/cloud_functions.dart';

class ClashRoyaleService {
  final FirebaseFunctions functions = FirebaseFunctions.instance;

  Future<Map<String, dynamic>> getPlayerProfile(String playerTag) async {
    try {
      final result = await functions.httpsCallable('get_player_profile').call({
        'player_tag': playerTag,
      });

      return result.data as Map<String, dynamic>;
    } catch (e) {
      print('Error calling function: $e');
      rethrow;
    }
  }

  Future<List<dynamic>> getPlayerChests(String playerTag) async {
    try {
      final result = await functions.httpsCallable('get_player_chests').call({
        'player_tag': playerTag,
      });

      return result.data['data'] as List<dynamic>;
    } catch (e) {
      print('Error calling function: $e');
      rethrow;
    }
  }
}
```

## Data Normalization

All API responses are normalized to use `snake_case` for consistency with Python conventions. Nested objects are flattened where possible to simplify Flutter/Dart data access.

### Example Transformation

**Original API Response**:
```json
{
  "iconUrls": {
    "medium": "https://...",
    "evolutionMedium": "https://..."
  }
}
```

**Normalized**:
```json
{
  "icon_url_medium": "https://...",
  "icon_url_evolution_medium": "https://..."
}
```

## Configuration

Edit `functions/config.py` to customize:

- Cache TTL values
- Collection names
- API timeout settings
- Retry logic

## Error Handling

The backend implements comprehensive error handling:

- **API Errors**: Caught and returned with appropriate HTTP status codes
- **Validation Errors**: Invalid requests return `INVALID_ARGUMENT` errors
- **Retry Logic**: Automatic retries for transient failures (429, 500, 502, 503, 504)
- **Logging**: All errors are logged for debugging

## Local Testing

### Emulator Setup

```bash
firebase emulators:start
```

This starts:
- Functions Emulator (port 5001)
- Firestore Emulator (port 8080)

### Testing Functions Locally

```python
# In your Flutter app, point to the emulator
FirebaseFunctions.instance.useFunctionsEmulator('localhost', 5001);
```

## Monitoring

Monitor your functions in the [Firebase Console](https://console.firebase.google.com/):

- **Functions Dashboard**: View invocations, errors, and execution times
- **Firestore Console**: Monitor database reads/writes
- **Logs**: View detailed logs in Cloud Logging

## Cost Optimization

- **Caching**: 5-minute TTL reduces API calls and function invocations
- **Batch Operations**: Card sync uses batch writes for efficiency
- **Memory Configuration**: Functions use 256MB memory for cost-effectiveness
- **Max Instances**: Limited to prevent runaway costs

## Security Considerations

1. **Never commit API tokens** to version control
2. **Use Firebase Security Rules** to protect Firestore data
3. **Implement authentication** for callable functions in production
4. **Rate limiting**: Consider implementing rate limits for callable functions

## Future Enhancements

- Battle log caching and storage
- Clan statistics
- Tournament data
- Push notifications for chest ready events
- Analytics and statistics aggregation

## Troubleshooting

### Function Deployment Fails

- Check Python version: `python --version` (should be 3.11)
- Verify dependencies: `pip install -r requirements.txt`
- Check Firebase project: `firebase use --add`

### API Token Issues

- Verify token is set: `firebase functions:config:get`
- Check IP whitelist on Clash Royale Developer Portal
- Ensure token hasn't expired

### Cache Not Working

- Check Firestore indexes in Firebase Console
- Verify timestamp fields are being written
- Check TTL configuration in `config.py`

## License

MIT License - See LICENSE file for details

## Support

For issues and questions:
- Check Firebase documentation
- Review Clash Royale API documentation
- Open an issue in this repository
