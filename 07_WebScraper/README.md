# 07 - Google Automation Web Scraper

A basic web automation script using **Selenium WebDriver** to interact with Google Search via the Microsoft Edge browser.

## 📝 Code Overview
*   **Browser Initialization**: Launches an automated instance of the Microsoft Edge browser.
*   **Cookie Consent Handling**: Automatically finds and clicks the Google cookie consent button (`ID: L2AGLb`) to proceed to the search page.
*   **Search Automation**: Locates the search input field, types a query ("Dane"), and submits it using the `ENTER` key.
*   **Execution Pause**: Uses `input()` to keep the browser window open for inspection before closing the script.
*   **Testing Layer (Commented)**: Contains a drafted boilerplate for cross-browser testing using `pytest`.

## 🛠️ Prerequisites
This script requires Selenium and PyAutoGUI. Install them via pip:
```bash
pip install selenium pyautogui
```
*Note: Ensure you have the Microsoft Edge browser installed on your operating system.*

## 🚀 How to Run
Run the script directly from your terminal:
```bash
python scraper.py
```
