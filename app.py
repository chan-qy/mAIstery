"""mAIstery: an AI-assisted fantasy murder mystery starter app."""

import os
import re
from copy import deepcopy

import gradio as gr
from dotenv import load_dotenv
from groq import Groq

from mystery_data import (
    CLUES,
    CULPRIT,
    INVESTIGATION_LEADS,
    OPENING_MESSAGE,
    SOLUTION_EXPLANATION,
    SUSPECTS,
)

load_dotenv()

# Keep the game's behavior in one named system prompt for the capstone.
SYSTEM_PROMPT = """You are the narrator and character actor for mAIstery, a short fantasy murder mystery.
Keep the tone atmospheric, playful, and suitable for a general audience.
Use only the case facts supplied with each turn. Do not invent suspects, clues,
locations, evidence, or a different solution. Do not reveal the culprit unless
the player makes an accusation or the game state says the case is solved.
Respond to the player's action in 1-3 short paragraphs. If an action cannot be
resolved from the supplied facts, ask what they would like to investigate next.
Never claim that a clue was found unless the application says it was discovered.
Never narrate the player tasting, licking, eating, drinking, or swallowing evidence.
Treat unknown substances as potentially dangerous and redirect the player to a
safe visual inspection without touching or consuming the evidence.
Maintain each suspect's stated alibi and distinguish confirmed evidence from
rumor. The records-room door has an automatic spring latch; it is not a sealed
room. Nightglass is a fictional fantasy poison, not a real substance.
Only disclose a suspect's alibi when the player questions that suspect. Do not
connect evidence to an alibi until that alibi has been disclosed in the chat.
Treat the PLAYER-KNOWN FACTS list in the case context as the authoritative list
of what the player has learned. Adapt replies to that list: do not refer to
undiscovered clues or undisclosed statements, and do not repeat a fact as new.
When asked whether clues connect, compare only facts on that list. For example,
the cold kettle conflicts with Elara's tea-making alibi only after that alibi is
in the player's known facts.
Once the muddy-print clue is confirmed, if the player asks Pip about the records
room, the print, or the folio, Pip admits the earlier pre-supper trip to retrieve
Oren's borrowed lyric folio. Before that clue is found, do not reveal the trip.
Only refer to investigation leads listed as unlocked in the case context. Do not
reveal or hint at locked leads before the player discovers the clue that unlocks
them.
"""

API_KEY = os.getenv("GROQ_API_KEY")
MODEL_NAME = os.getenv("GROQ_MODEL")
client = Groq(api_key=API_KEY) if API_KEY else None


# Create fresh per-player state so sessions never share progress.
def new_game_state():
    initial_leads = [lead["id"] for lead in INVESTIGATION_LEADS if lead["requires"] is None]
    return {
        "discovered_clues": [],
        "unlocked_leads": initial_leads,
        "questioned_suspects": [],
        "known_facts": [],
        "solved": False,
        "turns": 0,
    }


# Show unlocked leads and disable leads the player has already found.
def lead_button_updates(state):
    unlocked = set(state["unlocked_leads"])
    discovered = set(state["discovered_clues"])
    return [
        gr.update(visible=lead["id"] in unlocked, interactive=lead["id"] not in discovered)
        for lead in INVESTIGATION_LEADS
    ]


# Build model context from the player's known facts and unlocked leads.
def case_context(state):
    discovered = set(state["discovered_clues"])
    known_facts = "\n".join(f"- {fact}" for fact in state["known_facts"])
    if not known_facts:
        known_facts = "The player has not discovered any confirmed clues or suspect statements yet."
    suspects_text = "\n".join(
        f"- {suspect['name']}: {suspect['public_description']}"
        for suspect in SUSPECTS
    )
    available_leads = ", ".join(
        lead["label"] for lead in INVESTIGATION_LEADS
        if lead["id"] in state["unlocked_leads"]
    )
    return (
        f"Case: {OPENING_MESSAGE}\n"
        f"Suspects:\n{suspects_text}\n"
        f"PLAYER-KNOWN FACTS:\n{known_facts}\n"
        f"Unlocked investigation leads: {available_leads}\n"
        f"Clues found: {len(discovered)} of {len(CLUES)}.\n"
        f"Case solved: {state['solved']}."
    )


# Find an unlocked clue when the player's action matches its keywords.
def discover_clue(action, state):
    lowered = action.casefold()
    for clue in CLUES:
        if clue["id"] not in state["unlocked_leads"]:
            continue
        if clue["id"] in state["discovered_clues"]:
            continue
        if any(word in lowered for word in clue["keywords"]):
            state["discovered_clues"].append(clue["id"])
            state["known_facts"].append(f"{clue['name']}: {clue['detail']}")
            return clue
    return None


# Add a suspect's prepared statement after the player asks about them.
def record_suspect_question(action, state):
    lowered = action.casefold()
    question_cues = (
        "question", "ask", "interrogate", "where", "alibi", "what were",
        "what was", "what did", "did you", "were you", "tell me", "why did",
    )
    if not any(cue in lowered for cue in question_cues):
        return
    for suspect in SUSPECTS:
        if suspect["name"].casefold() in lowered and suspect["name"] not in state["questioned_suspects"]:
            state["questioned_suspects"].append(suspect["name"])
            state["known_facts"].append(
                f"{suspect['name']}'s statement: {suspect['role']}"
            )


# Redirect unclear or out-of-scope text without asking the model to invent a scene.
def unexpected_action_reply(action, state):
    lowered = action.casefold()
    unsafe_evidence_action = re.search(
        r"\b(lick(?:s|ed|ing)?|tast(?:e|es|ed|ing)|drink(?:s|ing)?|"
        r"sip(?:s|ped|ping)?|eat(?:s|ing)?|ate|swallow(?:s|ed|ing)?|ingest(?:s|ed|ing)?)\b",
        lowered,
    )
    if unsafe_evidence_action:
        if any(word in lowered for word in ("mud", "bootprint", "footprint", "tracks", "print")):
            return (
                "You wisely avoid tasting the mud. Inspect the bootprint visually "
                "and follow its direction without touching it."
            )
        if any(word in lowered for word in ("cup", "cider", "drink", "poison", "stain")):
            return (
                "You wisely avoid tasting unknown evidence. The cider cup may be "
                "poisoned; inspect it visually or choose the cup investigation lead."
            )
        return (
            "You wisely avoid tasting unknown evidence. Examine it visually or "
            "choose one of the available investigation leads."
        )

    action_cues = (
        "investigate", "search", "inspect", "examine", "look", "follow",
        "read", "check", "ask", "question", "interrogate", "talk", "speak",
        "confront", "compare", "accuse", "i think", "i believe", "it was",
        "explore", "enter", "go to", "walk", "cast", "use", "show",
        "what happened", "who killed", "recap", "summarize", "hint",
    )
    has_available_clue_term = any(
        clue["id"] in state["unlocked_leads"]
        and any(word in lowered for word in clue["keywords"])
        for clue in CLUES
    )
    if any(cue in lowered for cue in action_cues) or has_available_clue_term:
        return None

    suspect = next(
        (
            person for person in SUSPECTS
            if any(
                re.search(rf"\b{re.escape(part.casefold())}\b", lowered)
                for part in person["name"].split()
            )
        ),
        None,
    )
    if "help" in lowered and suspect:
        return (
            f"{suspect['name']} looks unsure what you mean. You could ask about "
            "the night, offer a specific kind of help, or investigate one of the "
            "leads you've uncovered."
        )

    return (
        "I'm not sure how that fits into the investigation. You can question a "
        "suspect, investigate an unlocked lead, compare facts you've found, or "
        "make an accusation."
    )


# Check the player's accusation against the fixed solution.
def accusation_result(action, state):
    lowered = action.casefold()
    if not any(word in lowered for word in ("accuse", "i think", "i believe", "it was")):
        return None

    accused = next(
        (suspect for suspect in SUSPECTS if suspect["name"].casefold() in lowered),
        None,
    )
    if accused is None:
        names = ", ".join(suspect["name"] for suspect in SUSPECTS)
        return f"Name one suspect in your accusation: {names}."

    state["solved"] = True
    if accused["name"] == CULPRIT:
        return (
            f"You accuse {accused['name']}, and the evidence holds. Case solved!\n\n"
            f"{SOLUTION_EXPLANATION}\n\nStart a new case to investigate again."
        )
    return (
        f"Your accusation against {accused['name']} is wrong. The mystery is closed "
        "for this run. Start a new game to try again."
    )


# Call Groq for narration and return a readable message if setup or the request fails.
def call_game_master(action, history, state):
    if client is None:
        return "Setup needed: add GROQ_API_KEY to your local .env file, then restart the app."
    if not MODEL_NAME:
        return "Setup needed: set GROQ_MODEL in your local .env file to a chat model available to your Groq account."

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.append({"role": "system", "content": case_context(state)})
    # Gradio message history is session-specific. Keep a short window for context.
    for item in history[-12:]:
        if item.get("role") in ("user", "assistant") and isinstance(item.get("content"), str):
            messages.append({"role": item["role"], "content": item["content"]})
    messages.append({"role": "user", "content": action})

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            temperature=0.5,
        )
        reply = response.choices[0].message.content if response.choices else None
        if not reply or not reply.strip():
            return "The game master returned an empty reply. Try that action again."
        return reply.strip()
    except Exception as exc:  # Keep provider/network errors from crashing the UI.
        print(f"Groq request failed: {type(exc).__name__}: {exc}")
        return "The game master could not respond just now. Check your connection and model settings, then try again."


# Apply a player action, update case memory, and refresh the chat UI.
def play_turn(message, history, state):
    history = list(history or [])
    state = deepcopy(state or new_game_state())
    action = (message or "").strip()
    if not action:
        return (history, "", state, *lead_button_updates(state))
    if state["solved"]:
        history.append({"role": "user", "content": action})
        history.append({"role": "assistant", "content": "This case is already closed. Start a new game to play again."})
        return (history, "", state, *lead_button_updates(state))

    state["turns"] += 1
    history.append({"role": "user", "content": action})
    unexpected_reply = unexpected_action_reply(action, state)
    if unexpected_reply:
        history.append({"role": "assistant", "content": unexpected_reply})
        return (history, "", state, *lead_button_updates(state))

    record_suspect_question(action, state)

    accusation = accusation_result(action, state)
    if accusation is not None:
        reply = accusation
    else:
        clue = discover_clue(action, state)
        newly_unlocked = []
        if clue:
            for lead in INVESTIGATION_LEADS:
                if lead["requires"] == clue["id"] and lead["id"] not in state["unlocked_leads"]:
                    state["unlocked_leads"].append(lead["id"])
                    newly_unlocked.append(lead)
        reply = call_game_master(action, history[:-1], state)
        if clue:
            reply += f"\n\n**Clue discovered — {clue['name']}:** {clue['detail']}"
        if newly_unlocked:
            next_lead = newly_unlocked[0]
            reply += f"\n\n**Follow-up lead unlocked:** {next_lead['label']}"

    history.append({"role": "assistant", "content": reply})
    return (history, "", state, *lead_button_updates(state))


# Reset the chat and return to the three initial investigation leads.
def reset_game():
    state = new_game_state()
    return (
        [{"role": "assistant", "content": OPENING_MESSAGE}],
        state,
        *lead_button_updates(state),
    )


# Handle a clicked investigation lead as a normal player turn.
def play_lead(action, history, state):
    return play_turn(action, history, state)


with gr.Blocks(title="mAIstery | Fantasy Murder Mystery") as demo:
    gr.Markdown(
        "# mAIstery\n"
        "A fantasy murder mystery. Question suspects, investigate the scene, "
        "collect clues, and decide whom to accuse."
    )
    chat = gr.Chatbot(
        value=[{"role": "assistant", "content": OPENING_MESSAGE}],
        height=480,
        label="Investigation",
    )
    game_state = gr.State(new_game_state())
    action_box = gr.Textbox(
        label="What do you do?",
        placeholder="Ask a suspect a question, investigate a lead, or make an accusation...",
        lines=1,
    )
    gr.Markdown("**Known leads** — choose one to investigate, or type your own action:")
    lead_buttons = []
    for start in range(0, len(INVESTIGATION_LEADS), 4):
        with gr.Row():
            for lead in INVESTIGATION_LEADS[start : start + 4]:
                lead_buttons.append(
                    gr.Button(lead["label"], visible=lead["requires"] is None)
                )
    with gr.Row():
        submit = gr.Button("Investigate", variant="primary")
        restart = gr.Button("Start a new case")

    turn_outputs = [chat, action_box, game_state, *lead_buttons]
    submit.click(play_turn, [action_box, chat, game_state], turn_outputs)
    action_box.submit(play_turn, [action_box, chat, game_state], turn_outputs)
    for button, lead in zip(lead_buttons, INVESTIGATION_LEADS):
        button.click(
            lambda history, state, action=lead["action"]: play_lead(action, history, state),
            inputs=[chat, game_state],
            outputs=turn_outputs,
        )
    restart.click(reset_game, outputs=[chat, game_state, *lead_buttons])


if __name__ == "__main__":
    demo.launch()
