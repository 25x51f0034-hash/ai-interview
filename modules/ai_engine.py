import os
import re
import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")  # change in .env if you get a "model not found" error

STYLE = "Use simple, natural English. Be concise."

# Extra instructions for each interview type
TYPE_HINTS = {
    "HR Interview": "Focus on behavior, motivation, teamwork and communication. Prefer STAR-style (Situation, Task, Action, Result) topics.",
    "Technical Interview": "Focus on core concepts, projects, SQL, and problem solving for the role.",
    "Coding Round": "Ask a short Python coding problem the candidate can solve in 5-10 lines. Ask them to write the code and explain it.",
}


def ask_ai(prompt, retries=4):
    """Sends a prompt to the AI. Retries when the server is busy (503/429)."""
    for attempt in range(retries):
        try:
            response = client.models.generate_content(model=MODEL, contents=prompt)
            return response.text
        except errors.ServerError:
            # 5xx = Google's servers are busy; wait longer each time
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt * 2)  # waits 2s, 4s, 8s
        except errors.ClientError as e:
            # 429 = rate limit; any other 4xx is our mistake, so fail fast
            if getattr(e, "code", None) == 429 and attempt < retries - 1:
                time.sleep(10)
            else:
                raise


def first_question(role, interview_type, resume_text, job_description):
    prompt = f"""You are a real {interview_type} interviewer hiring a {role}.
{TYPE_HINTS.get(interview_type, "")}
Candidate resume: {resume_text or "not provided"}
Job description: {job_description or "not provided"}
Ask ONE opening interview question. Output only the question. {STYLE}"""
    return ask_ai(prompt)


def follow_up_question(role, interview_type, resume_text, history):
    past = "\n".join(f"Q: {h['question']}\nA: {h['answer']}" for h in history)
    prompt = f"""You are a {interview_type} interviewer hiring a {role}.
{TYPE_HINTS.get(interview_type, "")}
Resume: {resume_text or "not provided"}
Interview so far:
{past}

Ask ONE next question. Base it on the candidate's last answer, or if that
was weak or vague, probe deeper. Sometimes ask an unexpected question.
Do not repeat earlier questions. Output only the question. {STYLE}"""
    return ask_ai(prompt)


def evaluate_answer(role, interview_type, question, answer):
    prompt = f"""You are a {interview_type} interview coach for a {role} candidate.
{TYPE_HINTS.get(interview_type, "")}
Question: {question}
Candidate answer: {answer}

Reply in exactly this format:
SCORE: X/10
GOOD: one sentence
IMPROVE: two short bullet points
BETTER ANSWER: a stronger sample answer in 60-80 words (for coding questions, give corrected code plus a one-line explanation)
{STYLE}"""
    return ask_ai(prompt)


def revision_sheet(role, history):
    past = "\n".join(
        f"Q: {h['question']}\nA: {h['answer']}\nFeedback: {h['feedback']}" for h in history
    )
    prompt = f"""A candidate practiced for a {role} interview:
{past}

Write a one-page last-minute revision sheet with:
1. Top 3 strengths
2. Top 3 weak areas
3. 5 key points to remember
4. 3 tips for confidence and communication
{STYLE}"""
    return ask_ai(prompt)