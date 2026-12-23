from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

if __name__ == "__main__":
    flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
    credentials = flow.run_local_server(port=8080, access_type="offline", prompt="consent")
    if not credentials.refresh_token:
        raise SystemExit("Google did not return a refresh token. Revoke the app's access and repeat with consent=consent.")
    print("\nCopy this refresh token into GitHub repository secret YOUTUBE_REFRESH_TOKEN:\n")
    print(credentials.refresh_token)
    print("\nDo not commit client_secret.json or paste the token into chat.")
