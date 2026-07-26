import logging
import random

import streamlit as st

from hint_coach import suggest_next_guess
from personas import PERSONAS, apply_persona

# Log coach warnings/errors (bad state, contradictory hints) to the console
# so failures are recorded with a reason rather than silently swallowed.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)


@st.cache_resource
def get_retriever():
    """Load the RAG knowledge base once. Returns None if it fails to load."""
    try:
        from retriever import Retriever

        return Retriever()
    except Exception as exc:  # noqa: BLE001 - the game works without RAG
        logging.getLogger("app").warning("Knowledge base unavailable: %s", exc)
        return None

def get_range_for_difficulty(difficulty: str):
    if difficulty == "Easy":
        return 1, 20
    if difficulty == "Normal":
        return 1, 50
    if difficulty == "Hard":
        return 1, 100
    return 1, 100


def parse_guess(raw: str):
    if raw is None:
        return False, None, "Enter a guess."

    if raw == "":
        return False, None, "Enter a guess."

    try:
        if "." in raw:
            value = int(float(raw))
        else:
            value = int(raw)
    except Exception:
        return False, None, "That is not a number."

    return True, value, None


def check_guess(guess, secret):
    if guess == secret:
        return "Win", "🎉 Correct!"

    try:
        if guess > secret:
            return "Too High", "📈 Go LOWER!"
        else:
            return "Too Low", "📉 Go HIGHER!"
    except TypeError:
        s = int(secret)
        if guess == s:
            return "Win", "🎉 Correct!"
        if guess > s:
            return "Too High", "📈 Go LOWER!"
        return "Too Low", "📉 Go HIGHER!"


def update_score(current_score: int, outcome: str, attempt_number: int):
    if outcome == "Win":
        points = 100 - 10 * attempt_number
        if points < 10:
            points = 10
        return current_score + points

    if outcome == "Too High":
        return current_score - 5

    if outcome == "Too Low":
        return current_score - 5

    return current_score

st.set_page_config(page_title="Glitchy Guesser", page_icon="🎮")

st.title("🎮 Game Glitch Investigator")
st.caption("An AI-generated guessing game. Something is off.")

st.sidebar.header("Settings")

difficulty = st.sidebar.selectbox(
    "Difficulty",
    ["Easy", "Normal", "Hard"],
    index=1,
)

coach_persona = st.sidebar.selectbox(
    "Coach tone",
    list(PERSONAS.keys()),
    index=0,
    help="Persona/tone specialization: same advice, different voice.",
)
st.sidebar.caption(PERSONAS[coach_persona])

attempt_limit_map = {
    "Easy": 6,
    "Normal": 8,
    "Hard": 5,
}
attempt_limit = attempt_limit_map[difficulty]

low, high = get_range_for_difficulty(difficulty)

st.sidebar.caption(f"Range: {low} to {high}")
st.sidebar.caption(f"Attempts allowed: {attempt_limit}")

if "secret" not in st.session_state:
    st.session_state.secret = random.randint(low, high)

if "attempts" not in st.session_state:
    st.session_state.attempts = 0

if "score" not in st.session_state:
    st.session_state.score = 0

if "status" not in st.session_state:
    st.session_state.status = "playing"

if "history" not in st.session_state:
    st.session_state.history = []

# Parallel history of (guess, outcome) pairs that the AI coach reasons over.
if "coach_history" not in st.session_state:
    st.session_state.coach_history = []

st.subheader("Make a guess")

st.info(
    f"Guess a number between {low} and {high}. "
    f"Attempts left: {attempt_limit - st.session_state.attempts}"
)

with st.expander("Developer Debug Info"):
    st.write("Secret:", st.session_state.secret)
    st.write("Attempts:", st.session_state.attempts)
    st.write("Score:", st.session_state.score)
    st.write("Difficulty:", difficulty)
    st.write("History:", st.session_state.history)

raw_guess = st.text_input(
    "Enter your guess:",
    key=f"guess_input_{difficulty}"
)

col1, col2, col3 = st.columns(3)
with col1:
    submit = st.button("Submit Guess 🚀")
with col2:
    new_game = st.button("New Game 🔁")
with col3:
    show_hint = st.checkbox("Show hint", value=True)

if new_game:
    st.session_state.attempts = 0
    st.session_state.status = "playing"
    st.session_state.secret = random.randint(low, high)
    st.session_state.history = []
    st.session_state.coach_history = []
    st.success("New game started.")
    st.rerun()

if st.session_state.status != "playing":
    if st.session_state.status == "won":
        st.success("You already won. Start a new game to play again.")
    else:
        st.error("Game over. Start a new game to try again.")
    st.stop()

if submit:
    st.session_state.attempts += 1

    ok, guess_int, err = parse_guess(raw_guess)

    if not ok:
        st.session_state.history.append(raw_guess)
        st.error(err)
    else:
        st.session_state.history.append(guess_int)

        if st.session_state.attempts % 2 == 0:
            secret = str(st.session_state.secret)
        else:
            secret = st.session_state.secret

        outcome, message = check_guess(guess_int, secret)

        # Record the (guess, outcome) pair so the AI coach can learn from it.
        st.session_state.coach_history.append((guess_int, outcome))

        if show_hint:
            diff = abs(guess_int - st.session_state.secret)
            if outcome == "Win":
                st.success(message)
            elif diff <= 3:
                st.error("🔥 Burning hot! " + message)
            elif diff <= 10:
                st.warning("🌡️ Warm! " + message)
            elif diff <= 25:
                st.info("❄️ Cold. " + message)
            else:
                st.info("🧊 Freezing! " + message)

        st.session_state.score = update_score(
            current_score=st.session_state.score,
            outcome=outcome,
            attempt_number=st.session_state.attempts,
        )

        if outcome == "Win":
            st.balloons()
            st.session_state.status = "won"
            st.success(
                f"You won! The secret was {st.session_state.secret}. "
                f"Final score: {st.session_state.score}"
            )
        else:
            if st.session_state.attempts >= attempt_limit:
                st.session_state.status = "lost"
                st.error(
                    f"Out of attempts! "
                    f"The secret was {st.session_state.secret}. "
                    f"Score: {st.session_state.score}"
                )

if st.session_state.status == "playing":
    st.divider()
    st.subheader("🤖 AI Hint Coach")
    try:
        hint = suggest_next_guess(
            low,
            high,
            st.session_state.coach_history,
            retriever=get_retriever(),
            difficulty=difficulty,
        )
        st.write(apply_persona(hint, coach_persona))
        cols = st.columns(3)
        cols[0].metric("Suggested guess", hint.suggestion)
        cols[1].metric("Confidence", f"{hint.confidence:.0%}")
        cols[2].metric("Range left", f"{hint.low}–{hint.high}")
        st.progress(hint.confidence, text=f"Strategy: {hint.strategy}")
        if hint.retrieved_note:
            with st.expander(f"📚 Strategy from the playbook ({hint.retrieved_source})"):
                st.write(hint.retrieved_note)
    except Exception as exc:  # noqa: BLE001 - keep the game playable
        logging.getLogger("app").exception("Hint coach failed: %s", exc)
        st.warning("The hint coach is unavailable right now — keep guessing!")

if st.session_state.history:
    st.divider()
    st.subheader("📊 Guess History")
    history_data = []
    for i, g in enumerate(st.session_state.history, 1):
        if isinstance(g, int):
            diff = abs(g - st.session_state.secret)
            if diff == 0:
                proximity = "🎯 Exact"
            elif diff <= 3:
                proximity = "🔥 Hot"
            elif diff <= 10:
                proximity = "🌡️ Warm"
            elif diff <= 25:
                proximity = "❄️ Cold"
            else:
                proximity = "🧊 Freezing"
            history_data.append({"#": i, "Guess": g, "Proximity": proximity})
        else:
            history_data.append({"#": i, "Guess": g, "Proximity": "⚠️ Invalid"})
    st.table(history_data)

st.divider()
st.caption("Built by an AI that claims this code is production-ready.")
