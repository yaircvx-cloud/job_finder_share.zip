"""
Gmail OAuth — חד-פעמי
---------------------
הרץ את הסקריפט הזה פעם אחת כדי לאמת את Gmail.
ייפתח חלון דפדפן לאישור הגישה.
לאחר האישור, gmail_token.json יישמר ו-main.py יוכל לגשת ל-Gmail ישירות.

שימוש:
    python authenticate_gmail.py
"""

import os
import sys

_ROOT = os.path.dirname(os.path.abspath(__file__))
GMAIL_CREDENTIALS = os.path.join(_ROOT, "gmail_credentials.json")
GMAIL_TOKEN       = os.path.join(_ROOT, "gmail_token.json")
SCOPES            = ["https://www.googleapis.com/auth/gmail.readonly"]


def main():
    if not os.path.exists(GMAIL_CREDENTIALS):
        print("שגיאה: gmail_credentials.json לא נמצא בתיקיית הפרויקט.")
        sys.exit(1)

    if os.path.exists(GMAIL_TOKEN):
        print("gmail_token.json כבר קיים. אין צורך באימות מחדש.")
        print("כדי לאמת מחדש, מחק את הקובץ ורוץ שוב.")
        return

    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        print("שגיאה: חסרה ספריית google-auth-oauthlib")
        print("הרץ: pip install google-auth-oauthlib")
        sys.exit(1)

    print("פותח חלון דפדפן לאימות Gmail...")
    print("אשר/י את הגישה בדפדפן שנפתח.")
    flow = InstalledAppFlow.from_client_secrets_file(GMAIL_CREDENTIALS, SCOPES)
    creds = flow.run_local_server(port=0)

    with open(GMAIL_TOKEN, "w") as f:
        f.write(creds.to_json())

    print(f"\nהאימות הצליח! gmail_token.json נשמר.")
    print("כעת הרץ: python main.py — LinkedIn job alerts יתווספו לדוח.")


if __name__ == "__main__":
    main()
