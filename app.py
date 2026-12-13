import streamlit as st
from modules.resume import extract_resume_text
from modules.ai_engine import (
    first_question, follow_up_question, evaluate_answer, revision_sheet,
)
from modules.feedback import save_session, load_sessions, get_score, count_fillers
from modules.voice import transcribe_audio, words_per_minute, pace_tip

TOTAL_QUESTIONS = 5
BUSY_MESSAGE = "The AI service is busy right now. Please wait a minute and try again."

st.set_page_config(page_title="AI Interview Buddy", page_icon="🎯")
st.title("🎯 AI Interview Buddy")

# ---------- Sidebar: inputs ----------
with st.sidebar:
    name = st.text_input("Your name")
    role = st.text_input("Job role (e.g. Python Developer)")
    interview_type = st.selectbox(
        "Interview type", ["HR Interview", "Technical Interview", "Coding Round"]
    )
    job_description = st.text_area("Job description (optional)")
    resume_file = st.file_uploader("Resume (PDF, optional)", type=["pdf"])
    start = st.button("Start Interview")

# ---------- Memory between clicks ----------
if "history" not in st.session_state:
    st.session_state.history = []
    st.session_state.question = None
    st.session_state.resume_text = ""
    st.session_state.report = None

# ---------- Start ----------
if start:
    if not (name and role):
        st.warning("Please enter your name and job role.")
    else:
        try:
            with st.spinner("Preparing your first question..."):
                resume_text = extract_resume_text(resume_file) if resume_file else ""
                question = first_question(role, interview_type, resume_text, job_description)
            # Only reset the session once the AI call has succeeded
            st.session_state.history = []
            st.session_state.report = None
            st.session_state.resume_text = resume_text
            st.session_state.question = question
        except Exception:
            st.error(BUSY_MESSAGE)

history = st.session_state.history
finished = len(history) >= TOTAL_QUESTIONS

tab_practice, tab_progress = st.tabs(["🎤 Practice", "📈 Progress"])

# =====================  PRACTICE TAB  =====================
with tab_practice:
    if st.session_state.question and not finished:
        st.subheader(f"Question {len(history) + 1} of {TOTAL_QUESTIONS}")
        st.write(st.session_state.question)

        n = len(history)
        mode = st.radio(
            "How do you want to answer?", ["🎙️ Speak", "⌨️ Type"],
            horizontal=True, key=f"mode_{n}",
        )

        if mode == "🎙️ Speak":
            audio = st.audio_input("Press the mic, answer out loud, then press stop", key=f"audio_{n}")
            # Transcribe each recording once
            if audio is not None and st.session_state.get(f"done_{n}") != audio.size:
                try:
                    with st.spinner("Listening to your answer..."):
                        text, duration = transcribe_audio(audio)
                    st.session_state[f"answer_{n}"] = text
                    st.session_state[f"wpm_{n}"] = words_per_minute(text, duration)
                    st.session_state[f"done_{n}"] = audio.size
                except Exception:
                    st.error("Could not process the recording. Please try again.")
            label = "Transcript (edit if it misheard anything)"
        else:
            label = "Your answer (you can paste code too)"

        answer = st.text_area(label, key=f"answer_{n}", height=200)
        wpm = st.session_state.get(f"wpm_{n}", 0) if mode == "🎙️ Speak" else 0

        if st.button("Submit answer"):
            if not answer.strip():
                st.warning("Please give an answer first.")
            else:
                try:
                    with st.spinner("Evaluating your answer..."):
                        feedback = evaluate_answer(role, interview_type, st.session_state.question, answer)
                        entry = {
                            "question": st.session_state.question,
                            "answer": answer,
                            "feedback": feedback,
                            "score": get_score(feedback),
                            "fillers": count_fillers(answer),
                            "wpm": wpm,
                        }
                        next_q = st.session_state.question
                        if len(history) + 1 < TOTAL_QUESTIONS:
                            next_q = follow_up_question(
                                role, interview_type, st.session_state.resume_text, history + [entry]
                            )
                    # Save results only after BOTH AI calls succeeded
                    history.append(entry)
                    st.session_state.question = next_q
                    st.rerun()
                except Exception:
                    st.error(BUSY_MESSAGE + " Your answer is still in the box.")

    # Previous answers and feedback
    for i, h in enumerate(history, start=1):
        with st.expander(f"Q{i}: {h['question']}", expanded=(i == len(history))):
            st.write("**Your answer:**")
            st.write(h["answer"])
            if h.get("score") is not None:
                st.metric("Score", f"{h['score']:.0f}/10")
            st.markdown(h["feedback"])
            if h.get("fillers"):
                items = ", ".join(f"{w} ×{c}" for w, c in h["fillers"].items())
                st.warning(f"Filler words used: {items}. Try pausing instead.")
            else:
                st.caption("No filler words detected. Nice!")
            if h.get("wpm"):
                st.info(pace_tip(h["wpm"]))

    # Final report
    if finished:
        scores = [h["score"] for h in history if h.get("score") is not None]
        if scores:
            st.success(f"Interview complete! Average score: {sum(scores) / len(scores):.1f}/10")
        else:
            st.success("Interview complete!")

        if st.button("Generate revision sheet and save session"):
            try:
                with st.spinner("Building your revision sheet..."):
                    report = revision_sheet(role, history)
                st.session_state.report = report
                save_session(name, role, interview_type, history)
            except Exception:
                st.error(BUSY_MESSAGE)

    if st.session_state.report:
        st.subheader("📝 Last-minute revision sheet")
        st.markdown(st.session_state.report)

# =====================  PROGRESS TAB  =====================
with tab_progress:
    sessions = load_sessions()
    if not sessions:
        st.info("No saved sessions yet. Finish an interview and click 'Generate revision sheet and save session'.")
    else:
        st.subheader("Average score per session")
        chart_data = {
            "Average score": [s["average_score"] or 0 for s in sessions]
        }
        st.line_chart(chart_data)

        st.subheader("Past sessions")
        for s in reversed(sessions):
            st.write(f"**{s['date']}** | {s['type']} | {s['role']} | Average: {s['average_score']}")