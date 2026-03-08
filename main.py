import os
import csv
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import pickle

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

def authenticate():
    creds = None
    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.pickle", "wb") as token:
            pickle.dump(creds, token)
    return build("drive", "v3", credentials=creds)

def get_file_extension(filename):
    _, ext = os.path.splitext(filename)
    return ext if ext else "N/A"

def bytes_to_readable(size_bytes):
    if size_bytes is None:
        return "N/A"
    size_bytes = int(size_bytes)
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"

def list_files_recursive(service, folder_id, folder_path=""):
    results = []
    page_token = None

    while True:
        response = service.files().list(
            q=f"'{folder_id}' in parents and trashed=false",
            spaces="drive",
            fields="nextPageToken, files(id, name, mimeType, size)",
            pageToken=page_token,
            pageSize=1000,
        ).execute()

        for file in response.get("files", []):
            if file["mimeType"] == "application/vnd.google-apps.folder":
                subfolder_path = f"{folder_path}/{file['name']}" if folder_path else file["name"]
                results.extend(list_files_recursive(service, file["id"], subfolder_path))
            else:
                results.append({
                    "file_name": file["name"],
                    "file_folder": folder_path or "/",
                    "file_size": bytes_to_readable(file.get("size")),
                    "file_extension": get_file_extension(file["name"]),
                })

        page_token = response.get("nextPageToken")
        if not page_token:
            break

    return results

def main():
    # Replace with your target folder ID (from the Google Drive URL)
    TARGET_FOLDER_ID = "YOUR_FOLDER_ID_HERE"
    OUTPUT_FILE = "drive_index.csv"

    print("Authenticating...")
    service = authenticate()

    print(f"Scanning folder: {TARGET_FOLDER_ID}")
    files = list_files_recursive(service, TARGET_FOLDER_ID)

    print(f"Found {len(files)} files. Writing to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["file_name", "file_folder", "file_size", "file_extension"])
        writer.writeheader()
        writer.writerows(files)

    print(f"Done! {OUTPUT_FILE} created with {len(files)} entries.")

if __name__ == "__main__":
    main()