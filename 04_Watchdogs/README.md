# 04 - Outlook Email Watchdog

A Python automation script that monitors a specific Microsoft Outlook folder in real-time and triggers notifications when new emails arrive.

## 📝 Code Overview
* Integrates Python with the Windows COM layer using `pywin32` (`win32com.client` and `pythoncom`).
* Uses an event-driven class (`OutlookHandler`) to capture the `OnItemAdd` event whenever a new mail appears.
* Implements a message pump loop (`pythoncom.PumpWaitingMessages()`) to constantly listen for system events without freezing.
* Includes basic string filtering to flag specific keywords (e.g., "test") in email subjects.

## 🛠️ Prerequisites
This script requires **Microsoft Windows** and a local installation of **Microsoft Outlook**.

Install the required Windows extension package:
```bash
pip install pywin32
```

## 🚀 How to Run
1. Make sure your Microsoft Outlook application is open.
2. Run the script:
   ```bash
   python watchdog.py
   ```
