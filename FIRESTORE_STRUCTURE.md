# Firestore Data Structure

This document describes the Firestore database structure used by the Clash Royale Stats Backend.

## Collections

### 1. `cards` Collection

Stores all Clash Royale card data. Updated daily by the `sync_cards` function.

**Document ID**: Card ID (string)

**Fields**:
```
{
  "id": number,
  "name": string,
  "max_level": number,
  "max_evolution_level": number,
  "elixir_cost": number,
  "rarity": string,
  "icon_url_medium": string,
  "icon_url_evolution_medium": string,
  "last_updated": timestamp
}
```

**Example Document** (`cards/26000000`):
```json
{
  "id": 26000000,
  "name": "Knight",
  "max_level": 15,
  "max_evolution_level": 1,
  "elixir_cost": 3,
  "rarity": "Common",
  "icon_url_medium": "https://api-assets.clashroyale.com/cards/300/jAj1Q5rclXxU9kVImGqSJxa4wEMfEhvwNQ_4jiGUuqg.png",
  "icon_url_evolution_medium": "https://api-assets.clashroyale.com/cards/300/...",
  "last_updated": "2025-11-19T00:00:00+00:00"
}
```

**Indexes**: None required (simple queries only)

---

### 2. `players` Collection

Stores cached player profile data. Updated on-demand with 5-minute TTL.

**Document ID**: Player tag (without #, uppercase)

**Fields**:
```
{
  "tag": string,
  "name": string,
  "exp_level": number,
  "trophies": number,
  "best_trophies": number,
  "wins": number,
  "losses": number,
  "battle_count": number,
  "three_crown_wins": number,
  "challenge_cards_won": number,
  "challenge_max_wins": number,
  "tournament_cards_won": number,
  "tournament_battle_count": number,
  "role": string,
  "donations": number,
  "donations_received": number,
  "total_donations": number,
  "war_day_wins": number,
  "clan_cards_collected": number,
  "star_points": number,
  "exp_points": number,
  "clan_tag": string,
  "clan_name": string,
  "clan_badge_id": number,
  "arena_id": number,
  "arena_name": string,
  "current_season_trophies": number,
  "current_season_best_trophies": number,
  "best_season_id": string,
  "best_season_trophies": number,
  "previous_season_id": string,
  "previous_season_trophies": number,
  "previous_season_rank": number,
  "current_favourite_card_id": number,
  "current_favourite_card_name": string,
  "cards": array,
  "last_updated": timestamp
}
```

**Example Document** (`players/2PP`):
```json
{
  "tag": "#2PP",
  "name": "Player Name",
  "exp_level": 50,
  "trophies": 5234,
  "best_trophies": 5678,
  "wins": 1234,
  "losses": 567,
  "clan_tag": "#ABC123",
  "clan_name": "Best Clan",
  "arena_name": "Ultimate Champion",
  "cards": [
    {
      "id": 26000000,
      "name": "Knight",
      "level": 15,
      "max_level": 15,
      "count": 9999,
      "rarity": "Common"
    }
  ],
  "last_updated": "2025-11-19T12:30:00+00:00"
}
```

**Indexes**: None required

---

### 3. `players/{player_tag}/upcoming_chests` Subcollection

Stores cached upcoming chest data for each player. Updated on-demand with 5-minute TTL.

**Document ID**: `chests` (fixed)

**Fields**:
```
{
  "chests": array,
  "last_updated": timestamp
}
```

**Example Document** (`players/2PP/upcoming_chests/chests`):
```json
{
  "chests": [
    {
      "index": 0,
      "name": "Silver Chest"
    },
    {
      "index": 1,
      "name": "Gold Chest"
    },
    {
      "index": 2,
      "name": "Silver Chest"
    },
    {
      "index": 9,
      "name": "Giant Chest"
    }
  ],
  "last_updated": "2025-11-19T12:35:00+00:00"
}
```

**Indexes**: None required

---

## Cache Strategy

### Cache TTL (Time To Live)

- **Cards**: 24 hours (updated by scheduled function)
- **Player Profiles**: 5 minutes
- **Upcoming Chests**: 5 minutes

### Cache Validation

All cached documents include a `last_updated` timestamp field. The cache is considered valid if:

```python
current_time - last_updated < TTL
```

If the cache is expired or doesn't exist, the function fetches fresh data from the Clash Royale API.

---

## Security Rules

Recommended Firestore Security Rules:

```javascript
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {

    // Allow read access to cards for all authenticated users
    match /cards/{cardId} {
      allow read: if request.auth != null;
      allow write: if false; // Only cloud functions can write
    }

    // Allow read access to player data for authenticated users
    match /players/{playerTag} {
      allow read: if request.auth != null;
      allow write: if false; // Only cloud functions can write

      // Allow read access to upcoming chests
      match /upcoming_chests/{document=**} {
        allow read: if request.auth != null;
        allow write: if false; // Only cloud functions can write
      }
    }
  }
}
```

---

## Query Examples

### Firestore Queries from Flutter

```dart
// Get all cards
final cardsSnapshot = await FirebaseFirestore.instance
    .collection('cards')
    .get();

// Get specific card
final knightDoc = await FirebaseFirestore.instance
    .collection('cards')
    .doc('26000000')
    .get();

// Get player profile (from cache)
final playerDoc = await FirebaseFirestore.instance
    .collection('players')
    .doc('2PP')
    .get();

// Get upcoming chests (from cache)
final chestsDoc = await FirebaseFirestore.instance
    .collection('players')
    .doc('2PP')
    .collection('upcoming_chests')
    .doc('chests')
    .get();
```

**Note**: While you can read cached data directly from Firestore, it's recommended to use the Cloud Functions for consistency and to ensure data freshness.

---

## Data Size Estimates

### Storage Estimates

- **Cards**: ~110 cards × ~500 bytes = ~55 KB total
- **Player Profile**: ~5-10 KB per player
- **Upcoming Chests**: ~1 KB per player

### Read/Write Operations

**Daily Operations (estimated for 1000 active users)**:
- Cards sync: 110 writes/day
- Player profiles: 1000 users × (12 fetches/day / 5-min cache) = ~2000 reads, 2000 writes/day
- Upcoming chests: Similar to player profiles

**Monthly cost estimate**: Very low (well within free tier for small apps)

---

## Maintenance

### Cleanup Old Data

Consider implementing a cleanup function to remove stale player data:

```python
@scheduler_fn.on_schedule(schedule="0 2 * * 0")  # Weekly
def cleanup_old_players(event):
    # Delete player documents older than 30 days
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)

    old_docs = db.collection('players').where(
        'last_updated', '<', cutoff_date
    ).stream()

    for doc in old_docs:
        doc.reference.delete()
```

---

## Indexing

Currently, no composite indexes are required. If you add complex queries in the future, Firebase will prompt you to create the necessary indexes.

---

## Backup

Enable automatic backups in Firebase Console:
1. Go to Firestore Database
2. Click on "Backups" tab
3. Enable automated backups

Recommended schedule: Daily backups with 7-day retention.
