# mAIstery

## 1. Project Title and Description

**mAIstery** is an AI-assisted fantasy murder mystery for players who enjoy role-playing and solving cases. Question suspects, investigate linked clues, and accuse the culprit before the watch arrives.

## 2. Problem Statement

mAIstery is a browser-based fantasy murder mystery where players explore a case, question suspects, and uncover linked clues before accusing someone. The AI narrates the investigation and plays the suspects, while the app tracks what the player has learned and keeps the mystery's culprit and evidence consistent.

## 3. Technology Stack

- Python 3.10 or newer
- Gradio for the web interface
- Groq Python SDK and the Groq chat-completions API for intent classification and AI narration
- `python-dotenv` for loading the API key from `.env`

## 4. Setup Instructions

1. Clone the public repository

2. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install the dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```
4. Obtain a Groq API key and the model from https://console.groq.com/

5. Create the local environment file and add your Groq credentials:

   ```powershell
   Copy-Item .env.example .env
   ```

   Edit `.env`, replacing the placeholder values for `GROQ_API_KEY` and `GROQ_MODEL`.

6. Start the application:

   ```powershell
   python app.py
   ```

7. Open the local Gradio URL printed in the terminal. Use **Start a new case** to reset the clues and game memory. Ask for a recap in your own words (for example, “what do I know so far?”) to see the clues and suspect statements recorded in the current case. The AI classifies the request by meaning; Python formats the recap directly from the `known_facts` list.

## 5. Usage Examples

**Example 1 — Find the poison clue**

- Input: `Inspect the stained cider cup`
- Output excerpt (the AI narration before this may vary): `Clue discovered — The stained cider cup: The blue-black residue is a fictional alchemical poison called nightglass. Its pigment matches the sealant on Elara's apothecary vials. Oren's cider carried the poison to him. Search the records-room hearth for the broken vial cap.` The app then unlocks `Search the hearth ash for a vial cap`.

**Example 2 — Make an incorrect accusation**

- Input: `I accuse Bram Coalhand`
- Output: `Your accusation against Bram Coalhand is wrong. The mystery is closed for this run. Start a new game to try again.`

## 6. Known Limitations

- Clue discovery uses keyword matching, so an action phrased with an unrecognized synonym may not find the intended clue; the visible lead buttons are the reliable path.
- Free-form text is classified by the AI before Python routes it, which adds a small amount of response time. If the classifier is unavailable, the app asks you to retry or choose a visible lead.
- AI-generated dialogue can vary or misunderstand a question. The clue facts and final culprit are controlled by the application, but dialogue is not fully deterministic.
- Game progress is kept for the current session and is not saved after restarting the app.

## 7. Future Improvements

- Save and resume cases with SQLite, keyed by a game/session ID.
- Add another case or a hint system that can explain connections without giving away the culprit.
- Add AI-generated room illustrations with clickable clue hotspots controlled by the app.
