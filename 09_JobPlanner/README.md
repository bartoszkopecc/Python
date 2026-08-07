# 09 - Jira & Outlook Day Planner

An advanced desktop GUI application built with **CustomTkinter** that fetches active tasks from **Jira**, allows the user to time-budget them, and automatically generates an organized schedule inside the **Microsoft Outlook Calendar** while updating Jira estimations.

## 📝 Key Features
*   **Modern Desktop Interface**: Uses `customtkinter` for a responsive, dark/light mode adaptive UI.
*   **Jira API Integration**: Connects via the `jira` Python library to securely pull open issues assigned to the current user.
*   **Dynamic Time Budgeting**: Implements real-time time-remaining calculations with strict validation (caps the workday at 7 hours, accounting for lunch and planning breaks).
*   **Outlook Automation**: Connects to the local Windows Outlook instance using `pywin32` (`win32com.client`) to map out calendar appointments sequentially starting at 08:30 AM.
*   **Jira Work Estimations**: Automatically pushes the assigned minutes back to Jira as the `originalEstimate` field for each ticket.

## 🛠️ Prerequisites
This application requires **Windows**, a local installation of **Microsoft Outlook**, and a valid Jira API Token.

Install the required external libraries:
```bash
pip install customtkinter jira python-dotenv pywin32
```

## 🔑 Local Configuration
Before launching, you must add your Jira details to the main `.env` file in the root directory:
```text
JIRA_SERVER=https://atlassian.net
JIRA_USER=your-email@company.com
JIRA_TOKEN=your_jira_api_token
```

## 🚀 How to Run
Run the application directly via the terminal:
```bash
python job_planner.py
```
