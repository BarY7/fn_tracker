# Quick Start Guide

Get your Clash Royale Stats Backend up and running in 5 minutes!

## Step 1: Get Your API Token

1. Visit [Clash Royale Developer Portal](https://developer.clashroyale.com/)
2. Create an account and login
3. Create a new API Key
4. Add your IP address to the whitelist
5. Copy your API token

## Step 2: Set Up Firebase Project

### Create Firebase Project

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Click "Add project"
3. Enter project name: `clash-royale-stats` (or your preferred name)
4. Disable Google Analytics (optional for this project)
5. Click "Create project"

### Enable Firestore

1. In Firebase Console, go to "Firestore Database"
2. Click "Create database"
3. Start in **production mode**
4. Choose a location close to your users
5. Click "Enable"

### Configure Billing (Required for Cloud Functions)

1. Go to "Settings" → "Usage and billing"
2. Click "Modify plan"
3. Select "Blaze" (Pay as you go)
   - Don't worry: You get generous free tier
   - Set up budget alerts if desired

## Step 3: Update Project Configuration

Edit `.firebaserc` and replace `your-project-id` with your actual Firebase project ID:

```json
{
  "projects": {
    "default": "clash-royale-stats"
  }
}
```

## Step 4: Deploy Functions

### Install Firebase CLI

```bash
npm install -g firebase-tools
```

### Login to Firebase

```bash
firebase login
```

### Set Your API Token

```bash
firebase functions:config:set clash_royale.api_token="YOUR_ACTUAL_TOKEN"
```

### Deploy

```bash
firebase deploy --only functions
```

Wait 2-3 minutes for deployment to complete.

## Step 5: Test Your Functions

### Test from Firebase Console

1. Go to Firebase Console → Functions
2. Click on `get_player_profile`
3. Click "Logs" to see when it's ready

### Test from Flutter

```dart
import 'package:cloud_functions/cloud_functions.dart';

// Initialize Firebase first
await Firebase.initializeApp();

// Call the function
final functions = FirebaseFunctions.instance;
final result = await functions.httpsCallable('get_player_profile').call({
  'player_tag': '#2PP',  // Use a real player tag
});

print(result.data);
```

### Test Manually with cURL

```bash
# Get your project ID
firebase use

# Call the function (replace with your function URL)
curl -X POST \
  https://us-central1-YOUR_PROJECT_ID.cloudfunctions.net/get_player_profile \
  -H 'Content-Type: application/json' \
  -d '{"data":{"player_tag":"#2PP"}}'
```

## Step 6: Verify Data in Firestore

1. Go to Firebase Console → Firestore Database
2. You should see:
   - `cards` collection (populated after first `sync_cards` run)
   - `players` collection (populated after calling `get_player_profile`)

## Trigger First Card Sync

The `sync_cards` function runs daily at midnight, but you can trigger it manually:

### Option 1: Wait for Scheduled Run

Just wait until midnight UTC - it will run automatically.

### Option 2: Manually Trigger (Advanced)

```bash
# Using gcloud CLI
gcloud functions call sync_cards --data '{}'
```

Or from Firebase Console:
1. Go to Cloud Scheduler (in Google Cloud Console)
2. Find `firebase-schedule-sync_cards`
3. Click "RUN NOW"

## Common Issues

### "Insufficient permissions" Error

Make sure Firestore is enabled and you've upgraded to Blaze plan.

### "Invalid API token" Error

- Check token is correctly set: `firebase functions:config:get`
- Verify IP whitelist on Clash Royale Developer Portal
- Ensure token hasn't expired

### Functions Not Appearing

- Wait a few minutes after deployment
- Check deployment logs: `firebase functions:log`
- Verify billing is enabled

### CORS Errors from Flutter

Functions are callable, not HTTP endpoints. Use `firebase_functions` package, not http requests.

## Next Steps

1. **Set up Security Rules**: See `README.md` for recommended rules
2. **Implement Authentication**: Add Firebase Auth to your Flutter app
3. **Monitor Usage**: Set up budget alerts in Google Cloud
4. **Add More Functions**: Battle logs, clan stats, etc.

## Costs

With moderate usage (< 1000 active users):
- **Free tier covers**: 2M function invocations/month
- **Firestore**: 50K reads, 20K writes per day for free
- **Expected cost**: $0-5/month for small apps

## Support

- [Firebase Documentation](https://firebase.google.com/docs)
- [Clash Royale API Docs](https://developer.clashroyale.com/api-docs)
- [Flutter Firebase Setup](https://firebase.flutter.dev/)

## Success Checklist

- [ ] Firebase project created
- [ ] Firestore enabled
- [ ] Blaze plan activated
- [ ] API token obtained
- [ ] Functions deployed successfully
- [ ] Test function call works
- [ ] Cards synced to Firestore
- [ ] Flutter app can call functions

---

**Congratulations!** Your Clash Royale Stats Backend is now live! 🎉
