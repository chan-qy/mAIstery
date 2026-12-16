"""mAIstery: an AI-assisted fantasy murder mystery starter app."""

import os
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


def new_game_state():
    """Return fresh per-player state; never share progress between sessions."""
    initial_leads = [lead["id"] for lead in INVESTIGATION_LEADS if lead["requires"] is None]
    return {
        "discovered_clues": [],
        "unlocked_leads": initial_leads,
        "questioned_suspects": [],
        "known_facts": [],
        "solved": False,
        "turns": 0,
    }


def lead_button_updates(state):
    """Update which investigation buttons are visible and already completed."""
    unlocked = set(state["unlocked_leads"])
    discovered = set(state["discovered_clues"])
    return [
        gr.update(visible=lead["id"] in unlocked, interactive=lead["id"] not in discovered)
        for lead in INVESTIGATION_LEADS
    ]


def case_context(state):
    """Build the model context from the player's current knowledge and leads."""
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


def discover_clue(action, state):
    """Unlock a prewritten clue when the player investigates its keywords."""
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


def record_suspect_question(action, state):
    """Make a suspect's prepared alibi available to the narrator after questioning."""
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


def accusation_result(action, state):
    """Check an explicit accusation against the fixed solution in Python."""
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


def call_game_master(action, history, state):
    """Call the configured AI model and return a clear user-facing error on failure."""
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


def play_turn(message, history, state):
    """Apply one player action, update case memory, and return the chat UI state."""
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


def reset_game():
    """Start a fresh case with only the three initial investigation leads."""
    state = new_game_state()
    return (
        [{"role": "assistant", "content": OPENING_MESSAGE}],
        state,
        *lead_button_updates(state),
    )


def play_lead(action, history, state):
    """Run one of the visible investigation options as a normal player turn."""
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
        lines=2,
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
