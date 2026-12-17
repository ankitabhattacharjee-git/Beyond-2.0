
# ============================================================
# BEYOND 2.0 - ALL-IN-ONE CUSTOMIZABLE AI LEARNING ECOSYSTEM
# Full User Customization Across All 7 Modules + Unicode Math PDF
# ============================================================

import os
import json
import re
import time
import base64
import tempfile
import urllib.parse
from html import escape
import gradio as gr
from PIL import Image
from google import genai
from weasyprint import HTML

# ============================================================
# 1. GEMINI CONFIGURATION
# ============================================================

API_KEY = os.environ.get("GEMINI_API_KEY", "YOUR_API_KEY_HERE")


client = genai.Client(api_key=API_KEY)
MODEL_ID = "gemini-3.5-flash-lite"

LATEX_CONFIG = [
    {"left": "$$", "right": "$$", "display": True},
    {"left": "$", "right": "$", "display": False}
]

LANGUAGES = [
    "English", "বাংলা", "हिन्दी", "اردو",
    "नेपाली", "தமிழ்", "తెలుగు", "मराठी"
]

EXAMS = [
    "JEE Main", "JEE Advanced", "NEET", "CSIR NET", "UPSC",
    "WBJEE", "WBCS", "SSC CGL", "SSC CHSL",
    "Railway RRB NTPC", "Railway Group D", "IBPS Banking",
    "SBI Banking", "NDA", "CUET", "SAT", "IAT (IISER)",
    "Class 10 Board", "Class 12 Board", "Custom Exam"
]

EXAM_PATTERNS = {
    "JEE Main": "JEE Main style Physics, Chemistry and Mathematics with single-correct MCQs and numerical questions.",
    "JEE Advanced": "Challenging JEE Advanced style single-correct, multiple-correct, and numerical questions.",
    "NEET": "NEET style Physics, Chemistry and Biology single-correct MCQs.",
    "CSIR NET": "CSIR NET Part B & Part C analytical and research-level questions.",
    "UPSC": "UPSC Civil Services Prelims General Studies & CSAT objective questions, or Mains descriptive questions.",
    "WBJEE": "WBJEE style Physics, Chemistry and Mathematics MCQs.",
    "WBCS": "WBCS preliminary objective and descriptive practice questions.",
    "SSC CGL": "SSC CGL Quantitative Aptitude, Reasoning, English and General Awareness.",
    "SSC CHSL": "SSC CHSL Quantitative Aptitude, Reasoning, English and General Awareness.",
    "Railway RRB NTPC": "RRB NTPC Mathematics, General Intelligence, Awareness and Reasoning.",
    "Railway Group D": "Railway Group D Mathematics, General Science, Reasoning and Awareness.",
    "IBPS Banking": "IBPS Banking Reasoning, Quantitative Aptitude and English.",
    "SBI Banking": "SBI Banking Reasoning, Quantitative Aptitude and English.",
    "NDA": "NDA Mathematics and General Ability Test questions.",
    "CUET": "CUET subject-based and general test style questions.",
    "SAT": "SAT Digital style Reading/Writing and Math problem-solving questions.",
    "IAT (IISER)": "IISER Aptitude Test (IAT) conceptual Physics, Chemistry, Maths and Biology questions.",
    "Class 10 Board": "School board-style MCQ, short and long-answer questions.",
    "Class 12 Board": "School board-style MCQ, short-answer, long-answer and numerical questions.",
    "Custom Exam": "Follow the user's selected subject, question types, and custom instructions."
}

# ============================================================
# 2. FAST AI & LATEX-SAFE HELPERS
# ============================================================

def fix_latex_escapes(text):
    if not isinstance(text, str):
        return text
    replacements = {
        "\x0crac": "\\frac",
        "\x09heta": "\\theta",
        "\x09imes": "\\times",
        "\x09au": "\\tau",
        "\x09an": "\\tan",
        "\x08eta": "\\beta",
        "\x07lpha": "\\alpha",
        "\x0dho": "\\rho",
        "\x0dightarrow": "\\rightarrow",
        "\x09ext": "\\text"
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    text = text.replace("\\(", "$").replace("\\)", "$")
    text = text.replace("\\[", "$$").replace("\\]", "$$")
    return text

def sanitize_question_obj(q):
    for key in ["question", "solution"]:
        if key in q and isinstance(q[key], str):
            q[key] = fix_latex_escapes(q[key])
    if "options" in q and isinstance(q["options"], list):
        q["options"] = [fix_latex_escapes(opt) for opt in q["options"]]
    if isinstance(q.get("answer"), str):
        q["answer"] = fix_latex_escapes(q["answer"])
    return q

def ask_ai(prompt, image=None, max_tokens=3200, json_mode=False):
    try:
        config = {
            "temperature": 0.28,
            "max_output_tokens": max_tokens
        }
        if json_mode:
            config["response_mime_type"] = "application/json"

        contents = [prompt]
        if image is not None:
            contents.append(image)

        response = client.models.generate_content(
            model=MODEL_ID,
            contents=contents,
            config=config
        )
        return fix_latex_escapes(response.text or "")
    except Exception as error:
        raise RuntimeError(f"Gemini API Error: {type(error).__name__}: {error}")

def extract_json(text):
    if not text:
        raise ValueError("The AI returned an empty response.")
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    if start == -1:
        raise ValueError("No JSON object was found in the response.")
    snippet = cleaned[start:]
    # LaTeX-এর অপ্রত্যাশিত single backslash ঠিক করার জন্য
    snippet = re.sub(r'(?<!\\)\\(?!["\\/bfnrtu])', r'\\\\', snippet)
    decoder = json.JSONDecoder(strict=False)
    try:
        data, _ = decoder.raw_decode(snippet)
        return data
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid or incomplete JSON response: {error}")
        
def language_rule(language, is_json=False):
    esc = "escape every LaTeX backslash twice (e.g., \\\\frac{a}{b}, \\\\sqrt{x}, \\\\theta)" if is_json else "use standard single backslashes (e.g., \\frac{a}{b}, \\sqrt{x}, \\theta)"
    return (
        f"Write the response in {language}. Keep technical terms accurate. "
        f"Do NOT use \\text{{...}} inside math; write units directly (e.g., 8.31 J/mol K). "
        f"LATEX RULE: Wrap inline math in $...$ and block equations in $$...$$, and {esc}."
    )

def custom_pref_block(extra_pref):
    if extra_pref and str(extra_pref).strip():
        return f"\nUSER'S CUSTOM PREFERENCES & EXTRA REQUESTS (MUST FOLLOW STRICTLY):\n{str(extra_pref).strip()}\n"
    return ""

# ============================================================
# 3. TAB 1: CUSTOMIZABLE TEST SERIES + HTML-TO-PDF SCORECARD
# ============================================================

def generate_exam(
    exam, subject, chapter, mode, count_choice, custom_count,
    question_types, difficulty, language, timer_minutes, negative_marking, extra_pref
):
    try:
        count = int(custom_count or 5) if count_choice == "Custom" else int(count_choice)
        count = max(1, min(count, 25))

        if not question_types:
            raise ValueError("Select at least one question type.")

        pattern = EXAM_PATTERNS.get(exam, EXAM_PATTERNS["Custom Exam"])

        prompt = f"""
You are an expert exam setter. Generate exactly {count} ORIGINAL practice questions (never PYQs).
EXAM: {exam} ({pattern})
SUBJECT: {subject} | CHAPTER: {chapter} | DIFFICULTY: {difficulty}
QUESTION TYPES: {", ".join(question_types)}
{custom_pref_block(extra_pref)}
RULES:
- MCQ: 4 options ("A. ...", "B. ...", "C. ...", "D. ..."), answer is single letter ("A").
- Multiple Select: 4 options, answer is list like ["A", "C"].
- Numerical: answer is a number.
- Short Answer / Long Answer: concise model answer & key marking points.
- Return valid JSON only:
{{"questions": [{{"type": "MCQ", "question": "...", "options": ["A. ...", "B. ...", "C. ...", "D. ..."], "answer": "A", "solution": "...", "marks": 4}}]}}

{language_rule(language, is_json=True)}
"""
        raw = ask_ai(prompt, max_tokens=4500, json_mode=True)
        data = extract_json(raw)
        questions = data.get("questions", [])

        if not isinstance(questions, list) or not questions:
            raise ValueError("The AI did not return a valid question list.")

        questions = [sanitize_question_obj(q) for q in questions[:count]]

        for q in questions:
            for field in ["type", "question", "answer", "solution"]:
                if field not in q:
                    raise ValueError(f"A generated question is missing: {field}")
            q.setdefault("options", [])
            q.setdefault("marks", 4 if exam in ["JEE Main", "JEE Advanced", "NEET"] else 1)

        state = {
            "questions": questions,
            "answers": [""] * len(questions),
            "index": 0,
            "mode": mode,
            "exam": exam,
            "subject": subject,
            "chapter": chapter,
            "language": language,
            "timer_minutes": int(timer_minutes or 0),
            "start_time": time.time(),
            "negative": float(negative_marking or 0)
        }
        q_md, r_upd, m_upd, t_upd, st = render_question(state)
        return q_md, r_upd, m_upd, t_upd, st, "", "", "", gr.update(value=None, visible=False)

    except Exception as error:
        error_message = f"## ⚠️ Test Generation Failed\n\n**Details:** {str(error)}"
        return (
            error_message,
            gr.update(choices=[], value=None, visible=False),
            gr.update(choices=[], value=[], visible=False),
            gr.update(value="", visible=False),
            None, "", "", "", gr.update(value=None, visible=False)
        )

def render_question(state):
    if not state or not state.get("questions"):
        return (
            "No active test.",
            gr.update(choices=[], visible=False),
            gr.update(choices=[], visible=False),
            gr.update(value="", visible=False),
            state
        )

    index = state["index"]
    question = state["questions"][index]
    q_type = question.get("type", "MCQ")
    options = question.get("options", [])

    options_md = ""
    if options:
        options_md = "\n\n**Options:**\n" + "\n".join([f"- {opt}" for opt in options])

    display = (
        f"### 📌 Question {index + 1} of {len(state['questions'])}  |  **[{q_type}]**  |  **+{question.get('marks', 1)} Marks**\n\n"
        f"{question.get('question', '')}"
        f"{options_md}"
    )

    radio_visible = q_type in ["MCQ", "Single Correct"]
    multi_visible = q_type in ["Multiple Select", "Multiple Correct"]
    text_visible = not radio_visible and not multi_visible

    letter_choices = ["A", "B", "C", "D"][:len(options)] if options else ["A", "B", "C", "D"]

    return (
        display,
        gr.update(choices=letter_choices, value=None, visible=radio_visible),
        gr.update(choices=letter_choices, value=[], visible=multi_visible),
        gr.update(value="", visible=text_visible),
        state
    )

def normalize_answer(value):
    val = str(value or "").strip().lower()
    if len(val) > 2 and val[1] == ".":
        val = val[0]
    return val.replace(" ", "")

def compare_answer(user_answer, correct_answer, question_type):
    if isinstance(correct_answer, list):
        user_values = user_answer if isinstance(user_answer, list) else [user_answer]
        return sorted(normalize_answer(v) for v in user_values) == sorted(normalize_answer(v) for v in correct_answer)

    if question_type == "Numerical":
        try:
            u_num = float(str(user_answer).replace(",", ""))
            c_num = float(str(correct_answer).replace(",", ""))
            return abs(u_num - c_num) <= max(0.01, abs(c_num) * 0.005)
        except (ValueError, TypeError):
            return False

    return normalize_answer(user_answer) == normalize_answer(correct_answer)

def save_current_answer(state, radio_answer, multi_answer, text_answer):
    question = state["questions"][state["index"]]
    q_type = question.get("type", "MCQ")
    if q_type in ["MCQ", "Single Correct"]:
        ans = radio_answer or ""
    elif q_type in ["Multiple Select", "Multiple Correct"]:
        ans = multi_answer or []
    else:
        ans = text_answer or ""
    state["answers"][state["index"]] = ans
    return ans

def grade_written(question, student_answer, language):
    prompt = f"""
Evaluate this student's answer concisely.
QUESTION: {question.get("question", "")}
MODEL ANSWER: {question.get("answer", "")}
STUDENT ANSWER: {student_answer}
MAX MARKS: {question.get("marks", 5)}
Return JSON: {{"score": 0, "feedback": "...", "missing_points": "...", "improvement": "..."}}
{language_rule(language, is_json=True)}
"""
    try:
        raw = ask_ai(prompt, max_tokens=700, json_mode=True)
        data = extract_json(raw)
        maximum = float(question.get("marks", 5))
        score = max(0.0, min(float(data.get("score", 0)), maximum))
        return {
            "score": score,
            "maximum": maximum,
            "feedback": fix_latex_escapes(data.get("feedback", "")),
            "missing_points": fix_latex_escapes(data.get("missing_points", "")),
            "improvement": fix_latex_escapes(data.get("improvement", ""))
        }
    except Exception as error:
        return {
            "score": 0,
            "maximum": float(question.get("marks", 5)),
            "feedback": f"Evaluation note: {error}",
            "missing_points": "",
            "improvement": ""
        }

def latex_to_html_math(text):
    s = escape(str(text or ""))
    s = s.replace("$$", "").replace("$", "")
    s = re.sub(r"\\?(?:text|mathrm|mathbf|operatorname)\{([^}]*)\}", r" \1", s)
    for _ in range(3):
        s = re.sub(
            r"\\frac\{([^{}]+)\}\{([^{}]+)\}",
            r'<span class="frac"><span class="num">\1</span><span class="den">\2</span></span>',
            s
        )
    s = re.sub(r"\\sqrt\{([^{}]+)\}", r"√(\1)", s)
    s = re.sub(r"_\{([^{}]+)\}", r"<sub>\1</sub>", s)
    s = re.sub(r"_([a-zA-Z0-9])", r"<sub>\1</sub>", s)
    s = re.sub(r"\^\{([^{}]+)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"\^([a-zA-Z0-9\-+])", r"<sup>\1</sup>", s)

    replacements = {
        "\\theta": "θ", "\\alpha": "α", "\\beta": "β",
        "\\gamma": "γ", "\\Delta": "Δ", "\\delta": "δ",
        "\\pi": "π", "\\infty": "∞", "\\eta": "η",
        "\\lambda": "λ", "\\mu": "μ", "\\rho": "ρ",
        "\\omega": "ω", "\\Omega": "Ω", "\\sigma": "σ",
        "\\times": "×", "\\cdot": "·", "\\pm": "±",
        "\\leq": "≤", "\\geq": "≥", "\\neq": "≠",
        "\\approx": "≈", "\\rightarrow": "→", "\\Rightarrow": "⇒",
        "\\ln": "ln", "\\log": "log", "\\sin": "sin",
        "\\cos": "cos", "\\tan": "tan",
        "\\left": "", "\\right": "", "\\": ""
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    return s.replace("\n", "<br>")

def build_detailed_pdf(meta, rows):
    safe_exam = re.sub(r"[^a-zA-Z0-9_-]", "_", meta["exam"])
    path = os.path.join(tempfile.gettempdir(), f"Beyond2_Report_{safe_exam}_{int(time.time())}.pdf")

    cards_html = ""
    for item in rows:
        q_html = latex_to_html_math(item["question"])
        opts_html = ""
        if item["options"]:
            opts_list = "".join([f"<li>{latex_to_html_math(o)}</li>" for o in item["options"]])
            opts_html = f'<ul class="opts">{opts_list}</ul>'
        u_html = latex_to_html_math(item["user_ans"])
        c_html = latex_to_html_math(item["correct_ans"])
        sol_html = latex_to_html_math(item["solution"])

        badge_cls = "badge-ok" if "Correct" in item["status"] else ("badge-no" if "Incorrect" in item["status"] else "badge-neu")

        cards_html += f"""
        <div class="q-card">
            <div class="q-head">
                <span>Q{item['num']} &bull; {escape(item['type'])}</span>
                <span class="badge {badge_cls}">{escape(item['status'])} | Marks: {escape(item['marks_awarded'])}</span>
            </div>
            <div class="q-body">{q_html}</div>
            {opts_html}
            <div class="ans-bar">
                <div><strong>Your Answer:</strong> {u_html}</div>
                <div><strong>Correct Answer:</strong> {c_html}</div>
            </div>
            <div class="sol-box">
                <strong>Step-by-Step Solution:</strong><br>{sol_html}
            </div>
        </div>
        """

    full_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        @page {{ size: A4; margin: 14mm; }}
        body {{
            font-family: 'Noto Sans', 'Noto Sans Bengali', 'Lohit Bengali', 'DejaVu Sans', sans-serif;
            color: #0f172a;
            font-size: 10.5pt;
            line-height: 1.55;
        }}
        .header {{
            background: linear-gradient(135deg, #0f172a, #1e3a8a, #065f46);
            color: #ffffff;
            padding: 18px 20px;
            border-radius: 12px;
            margin-bottom: 14px;
        }}
        .header h1 {{ margin: 0 0 4px 0; font-size: 18pt; }}
        .header p {{ margin: 0; font-size: 9.5pt; color: #e2e8f0; }}
        table.summary {{
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 16px;
            font-size: 9.8pt;
        }}
        table.summary td {{
            border: 1px solid #cbd5e1;
            padding: 7px 10px;
        }}
        table.summary td.lbl {{
            background: #e0e7ff;
            font-weight: bold;
            color: #1e3a8a;
            width: 18%;
        }}
        .sec-title {{
            font-size: 12pt;
            font-weight: bold;
            color: #065f46;
            border-bottom: 2px solid #10b981;
            padding-bottom: 4px;
            margin-bottom: 12px;
        }}
        .q-card {{
            border: 1px solid #cbd5e1;
            border-left: 4px solid #1e3a8a;
            border-radius: 8px;
            padding: 11px 13px;
            margin-bottom: 12px;
            page-break-inside: avoid;
        }}
        .q-head {{
            display: flex;
            justify-content: space-between;
            font-weight: bold;
            color: #1e3a8a;
            margin-bottom: 6px;
            font-size: 10pt;
        }}
        .badge {{
            padding: 2px 8px;
            border-radius: 6px;
            font-size: 9pt;
        }}
        .badge-ok {{ background: #dcfce7; color: #166534; }}
        .badge-no {{ background: #fee2e2; color: #991b1b; }}
        .badge-neu {{ background: #f1f5f9; color: #334155; }}
        .q-body {{ font-weight: 600; margin-bottom: 6px; }}
        ul.opts {{ margin: 4px 0 8px 18px; padding: 0; }}
        ul.opts li {{ margin-bottom: 2px; }}
        .ans-bar {{
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            padding: 6px 10px;
            border-radius: 6px;
            margin-bottom: 6px;
            font-size: 9.8pt;
        }}
        .sol-box {{
            background: #f0fdf4;
            border-left: 3px solid #16a34a;
            padding: 7px 10px;
            border-radius: 6px;
            font-size: 9.8pt;
        }}
        .frac {{
            display: inline-block;
            vertical-align: middle;
            text-align: center;
            font-size: 0.88em;
            margin: 0 2px;
        }}
        .frac > span {{ display: block; padding: 0 3px; }}
        .frac span.num {{ border-bottom: 1px solid #0f172a; }}
    </style>
    </head>
    <body>
        <div class="header">
            <h1>BEYOND 2.0 — Official Examination Report & Scorecard</h1>
            <p>AI-Powered All-India Test Series &bull; Complete Solutions & Performance Analytics</p>
        </div>
        <table class="summary">
            <tr>
                <td class="lbl">Exam</td><td>{escape(meta['exam'])}</td>
                <td class="lbl">Subject</td><td>{escape(meta['subject'])}</td>
            </tr>
            <tr>
                <td class="lbl">Chapter</td><td>{escape(meta['chapter'])}</td>
                <td class="lbl">Mode</td><td>{escape(meta['mode'])}</td>
            </tr>
            <tr>
                <td class="lbl">Total Score</td><td><strong>{meta['score']:.2f} / {meta['max_score']:.2f}</strong></td>
                <td class="lbl">Accuracy</td><td><strong>{meta['accuracy']:.1f}%</strong></td>
            </tr>
            <tr>
                <td class="lbl">Breakdown</td><td>Correct: {meta['correct']} | Wrong: {meta['wrong']} | Skipped: {meta['unanswered']}</td>
                <td class="lbl">Time Taken</td><td>{meta['elapsed']:.1f} mins ({escape(meta['timer_note'])})</td>
            </tr>
        </table>
        <div class="sec-title">Detailed Question-by-Question Analysis, Answers & Solutions</div>
        {cards_html}
    </body>
    </html>
    """

    HTML(string=full_html).write_pdf(path)
    return path

def build_full_report(state):
    elapsed = (time.time() - state["start_time"]) / 60
    timer_limit = state["timer_minutes"]

    score = 0.0
    maximum_score = 0.0
    correct_count = 0
    wrong_count = 0
    unanswered_count = 0
    report_md_blocks = []
    pdf_rows = []

    for idx, q in enumerate(state["questions"]):
        ans = state["answers"][idx]
        c_ans = q.get("answer", "")
        q_type = q.get("type", "MCQ")
        marks = float(q.get("marks", 1) or 1)
        maximum_score += marks

        if ans == "" or ans == []:
            unanswered_count += 1
            status = "⚪ Unanswered"
            marks_str = f"0 / {marks}"
            sol_text = q.get("solution", "")
        elif q_type in ["Short Answer", "Long Answer"]:
            ev = grade_written(q, ans, state["language"])
            score += ev["score"]
            status = "📝 Evaluated"
            marks_str = f"{ev['score']} / {ev['maximum']}"
            sol_text = f"Feedback: {ev['feedback']} | Missing: {ev['missing_points']} | Improvement: {ev['improvement']}"
        else:
            if compare_answer(ans, c_ans, q_type):
                score += marks
                correct_count += 1
                status = "✅ Correct"
                marks_str = f"+{marks} / {marks}"
            else:
                wrong_count += 1
                score -= state["negative"]
                status = "❌ Incorrect"
                marks_str = f"-{state['negative']} / {marks}"
            sol_text = q.get("solution", "")

        opts_line = ("\n- " + "\n- ".join(q.get("options", []))) if q.get("options") else ""
        report_md_blocks.append(
            f"### Q{idx + 1}. {q.get('question', '')}{opts_line}\n\n"
            f"- **Status:** {status} | **Marks:** **{marks_str}**\n"
            f"- **Your Answer:** **{ans if ans != '' and ans != [] else 'Not Attempted'}** | **Correct Answer:** **{c_ans}**\n"
            f"- **Solution:** {sol_text}"
        )

        pdf_rows.append({
            "num": idx + 1,
            "type": q_type,
            "question": q.get("question", ""),
            "options": q.get("options", []),
            "user_ans": ans if ans != "" and ans != [] else "Not Attempted",
            "correct_ans": c_ans,
            "status": status.replace("✅ ", "").replace("❌ ", "").replace("⚪ ", "").replace("📝 ", ""),
            "marks_awarded": marks_str,
            "solution": sol_text
        })

    score = max(0.0, score)
    total_q = len(state["questions"])
    accuracy = (correct_count / total_q * 100) if total_q else 0.0
    timer_note = "Time limit exceeded" if (timer_limit > 0 and elapsed > timer_limit) else "Completed within time"

    pdf_path = build_detailed_pdf({
        "exam": state["exam"],
        "subject": state["subject"],
        "chapter": state["chapter"],
        "mode": state["mode"],
        "score": score,
        "max_score": maximum_score,
        "accuracy": accuracy,
        "correct": correct_count,
        "wrong": wrong_count,
        "unanswered": unanswered_count,
        "elapsed": elapsed,
        "timer_note": timer_note
    }, pdf_rows)

    with open(pdf_path, "rb") as f:
        b64_pdf = base64.b64encode(f.read()).decode("utf-8")

    pdf_filename = os.path.basename(pdf_path)
    download_banner_html = f"""
    <div style="background: #dcfce7; border: 2px solid #16a34a; border-radius: 14px; padding: 16px; margin: 10px 0; text-align: center;">
        <div style="font-size: 16px; font-weight: 800; color: #14532d; margin-bottom: 10px;">
            ✅ Complete Exam Report PDF Ready (Formatted Math + Bengali/Hindi/English)
        </div>
        <a href="data:application/pdf;base64,{b64_pdf}" download="{pdf_filename}"
           style="display: inline-block; background: #15803d; color: #ffffff !important; font-weight: 800; font-size: 15px; padding: 12px 24px; border-radius: 10px; text-decoration: none;">
            📥 Download Complete Report PDF Now
        </a>
    </div>
    """

    summary_md = (
        f"## 🏆 Final Exam Scorecard — {state['exam']} ({state['subject']})\n\n"
        f"| Metric | Details |\n| :--- | :--- |\n"
        f"| **Chapter / Topic** | {state['chapter']} ({state['mode']}) |\n"
        f"| **Total Score** | **{score:.2f} / {maximum_score:.2f}** |\n"
        f"| **Accuracy** | **{accuracy:.1f}%** |\n"
        f"| **Breakdown** | ✅ Correct: **{correct_count}** | ❌ Wrong: **{wrong_count}** | ⚪ Unanswered: **{unanswered_count}** |\n"
        f"| **Time Taken** | {elapsed:.1f} mins ({timer_note}) |\n\n---\n\n"
        + "\n\n---\n\n".join(report_md_blocks)
    )

    return summary_md, download_banner_html, gr.update(value=pdf_path, visible=True)

def answer_next(state, radio_answer, multi_answer, text_answer):
    if not state or not state.get("questions"):
        return "No active test.", gr.update(), gr.update(), gr.update(), state, "", "", "", gr.update(visible=False)

    answer = save_current_answer(state, radio_answer, multi_answer, text_answer)
    question = state["questions"][state["index"]]
    q_type = question.get("type", "MCQ")

    if state["mode"] == "Practice Mode":
        if q_type in ["Short Answer", "Long Answer"]:
            ev = grade_written(question, answer, state["language"])
            feedback_text = (
                f"### 📝 AI Evaluation ({ev['score']} / {ev['maximum']})\n\n"
                f"**Feedback:** {ev['feedback']}\n\n"
                f"**Missing Points:** {ev['missing_points']}\n\n"
                f"**Improvement:** {ev['improvement']}"
            )
        else:
            correct = compare_answer(answer, question.get("answer"), q_type)
            status = "✅ Correct!" if correct else "❌ Incorrect."
            feedback_text = (
                f"### {status}\n\n"
                f"**Correct Answer:** {question.get('answer')}\n\n"
                f"**Step-by-Step Solution:**\n{question.get('solution')}"
            )
    else:
        feedback_text = "💾 Answer saved."

    if state["index"] >= len(state["questions"]) - 1:
        summary_md, dl_html, pdf_upd = build_full_report(state)
        return (
            "🎉 **Test Completed!** Click the green **Download Complete Report PDF Now** button below.",
            gr.update(), gr.update(), gr.update(), state, feedback_text, summary_md, dl_html, pdf_upd
        )

    state["index"] += 1
    display, radio, multi, textbox, updated_state = render_question(state)
    return display, radio, multi, textbox, updated_state, feedback_text, "", "", gr.update(visible=False)

def finish_exam(state, radio_answer, multi_answer, text_answer):
    if not state or not state.get("questions"):
        return "No active test.", "", gr.update(visible=False)
    save_current_answer(state, radio_answer, multi_answer, text_answer)
    return build_full_report(state)

# ============================================================
# 4. FULLY CUSTOMIZABLE MODULES (TABS 2 TO 7)
# ============================================================

def generate_notes(exam_type, subject, chapter, note_style, include_sections, depth_level, language, extra_pref):
    sections_str = ", ".join(include_sections) if include_sections else "Core Concepts, Formulas, Solved Problems"
    prompt = f"""
You are Beyond 2.0 Master Faculty & Custom Notes Architect.
Create customized study material tailored strictly to the student's choices:
- Exam: {exam_type} | Subject: {subject} | Chapter: {chapter}
- Requested Style: {note_style}
- Depth Level: {depth_level}
- Sections to Include: {sections_str}
{custom_pref_block(extra_pref)}
Follow the student's chosen style and sections strictly (for example, if they asked ONLY for practice problems with solutions, provide rich original solved problems; if they asked for full detailed theory + derivations, explain thoroughly; if one-page revision sheet, keep it ultra-crisp).

{language_rule(language, is_json=False)}
"""
    return ask_ai(prompt, max_tokens=3200)

def solve_doubt(doubt_text, image, help_mode, language, extra_pref):
    prompt = f"""
You are Beyond 2.0 Socratic Faculty & Mistake Vision Scanner.
- Selected Mode: {help_mode}
- Student Query: {doubt_text if doubt_text else "Analyze my uploaded image/notes/solution."}
{custom_pref_block(extra_pref)}
Instructions:
- If an image is uploaded: Inspect carefully, pinpoint exact conceptual or calculation errors (if any), and fulfill the selected mode ({help_mode}) + any custom requests.
- Show clear step-by-step reasoning and equations.

{language_rule(language, is_json=False)}
"""
    return ask_ai(prompt, image=image, max_tokens=2600)

def analyze_screentime(study_hrs, social_hrs, gaming_hrs, daily_goal_hrs, parent_phone, screenshot, extra_pref):
    prompt = f"""
You are Beyond 2.0 Digital Discipline & Parent Guardian AI.
Daily Screen Usage: Study={study_hrs}h (Target Goal={daily_goal_hrs}h), Social Media={social_hrs}h, Gaming={gaming_hrs}h.
{custom_pref_block(extra_pref)}
Provide:
1. 📊 **Focus & Discipline Index (0–100%)** vs. Target Goal
2. 🎯 **Personalized 24-Hour Routine & Course Correction**
3. 📩 **Official Parent Alert Summary (English & Bengali)**
"""
    report = ask_ai(prompt, image=screenshot, max_tokens=1800)
    clean_phone = "".join(filter(str.isdigit, str(parent_phone)))
    if len(clean_phone) == 10:
        clean_phone = "91" + clean_phone
    waste = round(float(social_hrs or 0) + float(gaming_hrs or 0), 1)
    msg = f"🚨 Beyond 2.0 Parent Alert: Study Time: {study_hrs}h / Goal: {daily_goal_hrs}h | Distraction Time: {waste}h. Check full discipline report in Beyond 2.0."
    wa_url = f"https://wa.me/{clean_phone}?text={urllib.parse.quote(msg)}" if clean_phone else "https://wa.me/"
    wa_html = f"""
    <div style="background: #dcfce7; border-left: 5px solid #16a34a; padding: 14px; border-radius: 12px; color: #14532d; font-weight: 700;">
        📲 Parent Guardian Ready: <a href="{wa_url}" target="_blank" style="color: #15803d; font-weight: 800; text-decoration: underline;">Send Instant WhatsApp Report to Parent →</a>
    </div>
    """
    return report, wa_html

def career_simulator(current_class, interests, marks_info, target_goal, horizon, language, extra_pref):
    prompt = f"""
You are Beyond 2.0 Career Time-Machine & Academic Counselor.
Stage: {current_class} | Target: {target_goal} | Simulation Horizon: {horizon}
Interests & Skills: {interests} | Current Stats: {marks_info}
{custom_pref_block(extra_pref)}
Provide:
1. 🧭 **Personalized Stream & Career Roadmap**
2. ⏳ **Dual Timeline Simulation ({horizon}):** Current Pace vs. Beyond 2.0 Accelerated Strategy
3. 🗓️ **Actionable Weekly Milestone Plan**
{language_rule(language, is_json=False)}
"""
    return ask_ai(prompt, max_tokens=2200)

def resume_and_interview(target_role, resume_text, focus_area, language, extra_pref):
    prompt = f"""
You are Beyond 2.0 Career & Interview Mentor.
Target Role / Program: {target_role} | Focus Mode: {focus_area}
Candidate Profile: {resume_text}
{custom_pref_block(extra_pref)}
Provide a comprehensive, tailored response covering {focus_area} and all custom requests from the user.
{language_rule(language, is_json=False)}
"""
    return ask_ai(prompt, max_tokens=2200)

def mindcare_chat(user_message, mood_level, support_style, language, extra_pref, chat_log):
    if not user_message.strip():
        return chat_log, ""
    clean_prev = "" if "Conversation with MindCare" in chat_log else chat_log[-1200:]
    prompt = f"""
You are MindCare inside Beyond 2.0 — a warm, empathetic AI student wellness companion.
Student Mood: {mood_level} | Preferred Support Style: {support_style} | Language: {language}
Recent Chat: {clean_prev}
{custom_pref_block(extra_pref)}
Respond warmly in {language}, matching the requested support style ({support_style}) and any extra preferences.
Student: {user_message}
"""
    reply = ask_ai(prompt, max_tokens=1200)
    updated = clean_prev + f"**🧑 You ({mood_level}):** {user_message}\n\n**💚 MindCare AI:** {reply}\n\n---\n\n"
    return updated, ""

# ============================================================
# 5. BRIGHT-BLUE SELECTION HIGHLIGHT + CRISP WHITE UI CSS
# ============================================================

custom_css = """
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap');

:root, .dark, body, .gradio-container {
    --body-background-fill: #eef2ff !important;
    --background-fill-primary: #ffffff !important;
    --background-fill-secondary: #f8fafc !important;
    --block-background-fill: #ffffff !important;
    --block-border-color: #94a3b8 !important;
    --block-label-background-fill: #e2e8f0 !important;
    --block-label-text-color: #090d16 !important;
    --block-title-text-color: #090d16 !important;
    --body-text-color: #090d16 !important;
    --input-background-fill: #ffffff !important;
    --input-border-color: #64748b !important;
    --checkbox-background-color: #ffffff !important;
    --checkbox-background-color-selected: #1d4ed8 !important;
    --checkbox-border-color: #475569 !important;
    --checkbox-border-color-selected: #1d4ed8 !important;
    --checkbox-label-background-fill: #f8fafc !important;
    --checkbox-label-background-fill-selected: #1d4ed8 !important;
    --checkbox-label-text-color: #090d16 !important;
    --checkbo
x-label-text-color-selected: #ffffff !important;
    color-scheme: light !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    background: #eef2ff !important;
    color: #090d16 !important;
}

.gradio-container .block,
.gradio-container .form,
.gradio-container .wrap,
.gradio-container input,
.gradio-container textarea,
.gradio-container select,
.gradio-container fieldset {
    background-color: #ffffff !important;
    color: #090d16 !important;
    border-color: #94a3b8 !important;
}

.gradio-container label:not(:has(input:checked)) {
    background-color: #f8fafc !important;
    color: #090d16 !important;
    border: 1.5px solid #94a3b8 !important;
    border-radius: 10px !important;
    transition: all 0.2s ease !important;
}

.gradio-container label:has(input:checked),
.gradio-container label.selected,
.gradio-container [aria-checked="true"] {
    background: linear-gradient(135deg, #1d4ed8, #2563eb) !important;
    border: 2px solid #1e3a8a !important;
    color: #ffffff !important;
    box-shadow: 0 4px 12px rgba(29, 78, 216, 0.35) !important;
}

.gradio-container label:has(input:checked) span,
.gradio-container label.selected span,
.gradio-container [aria-checked="true"] span {
    color: #ffffff !important;
    font-weight: 800 !important;
}

.gradio-container span,
.gradio-container p,
.gradio-container li,
.gradio-container h1,
.gradio-container h2,
.gradio-container h3,
.gradio-container h4,
.gradio-container td,
.gradio-container th {
    color: #090d16 !important;
}

.gradio-container code,
.gradio-container pre {
    background-color: #e0e7ff !important;
    color: #1e3a8a !important;
    padding: 2px 7px !important;
    border-radius: 6px !important;
    font-weight: 700 !important;
}

.gradio-container input[type="radio"],
.gradio-container input[type="checkbox"] {
    accent-color: #ffffff !important;
    width: 18px !important;
    height: 18px !important;
}

.hero-banner {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 55%, #065f46 100%) !important;
    padding: 24px 22px !important;
    border-radius: 18px !important;
    box-shadow: 0 12px 28px rgba(15, 23, 42, 0.2) !important;
    margin-bottom: 16px !important;
}

.hero-banner .hero-badge {
    display: inline-block;
    background: rgba(16, 185, 129, 0.25) !important;
    border: 1px solid #34d399 !important;
    color: #a7f3d0 !important;
    font-size: 12px !important;
    font-weight: 800 !important;
    padding: 4px 12px !important;
    border-radius: 999px !important;
    margin-bottom: 8px !important;
}

.hero-banner .hero-title {
    font-size: 28px !important;
    font-weight: 800 !important;
    margin: 0 0 6px 0 !important;
    color: #ffffff !important;
}

.hero-banner .hero-sub {
    font-size: 14px !important;
    color: #e2e8f0 !important;
    margin: 0 0 14px 0 !important;
}

.hero-banner .stats-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

.hero-banner .stat-pill {
    background: rgba(255, 255, 255, 0.16) !important;
    padding: 6px 12px !important;
    border-radius: 10px !important;
    font-size: 12px !important;
    font-weight: 700 !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.25) !important;
}

.tab-nav {
    background: #ffffff !important;
    padding: 8px !important;
    border-radius: 14px !important;
    border: 1px solid #94a3b8 !important;
    margin-bottom: 12px !important;
}

.tab-nav button {
    border-radius: 10px !important;
    font-weight: 700 !important;
    font-size: 13px !important;
    color: #090d16 !important;
    background: #f1f5f9 !important;
    margin: 2px !important;
}

.tab-nav button.selected {
    background: #1e3a8a !important;
    color: #ffffff !important;
}

button.primary {
    background: linear-gradient(135deg, #1e3a8a 0%, #059669 100%) !important;
    border: none !important;
    color: #ffffff !important;
    font-weight: 800 !important;
    border-radius: 12px !important;
    padding: 12px 20px !important;
}

.output-box {
    background-color: #ffffff !important;
    color: #090d16 !important;
    border: 1.5px solid #94a3b8 !important;
    border-left: 6px solid #1e3a8a !important;
    border-radius: 14px !important;
    padding: 18px !important;
    margin-top: 12px !important;
}
"""

with gr.Blocks(title="Beyond 2.0 | Customizable AI Learning Ecosystem") as app:
     gr.Image("logo.png", show_label=False, interactive=False, width=140, height=140, container=False)
     gr.HTML("""
    <div class="hero-banner">
        <div class="hero-badge">⚡ 100% USER-CUSTOMIZABLE AI LEARNING & GUARDIAN ECOSYSTEM</div>
        <h1 class="hero-title">Beyond 2.0</h1>
        <p class="hero-sub">Custom Test Series • Flexible Notes & Problem Vault • Mistake Vision Scanner • Parent Guardian • Career Time-Machine • MindCare</p>
        <div class="stats-row">
            <div class="stat-pill">🎛️ Custom Controls in Every Feature</div>
            <div class="stat-pill">🎯 20 Exams & 8 Languages</div>
            <div class="stat-pill">📄 Formatted Math & Bengali PDF Scorecard</div>
            <div class="stat-pill">🛡️ Parent Screen-Time Alert</div>
        </div>
    </div>
    """)

    exam_state = gr.State(None)

    with gr.Tabs():
        # TAB 1: Interactive Exam & Practice Arena
        with gr.Tab("📝 24/7 Interactive Test Series"):
            gr.Markdown("### 🎯 Customize Your Live Mock Test or Practice Session")
            with gr.Row():
                exam_in = gr.Dropdown(EXAMS, value="JEE Main", label="Target Exam")
                sub_in = gr.Textbox(label="Subject", value="Physics", placeholder="e.g., Physics, Chemistry, Maths")
                chap_in = gr.Textbox(label="Chapter / Topic", value="Thermodynamics", placeholder="e.g., Electrostatics")
            with gr.Row():
                mode_in = gr.Radio(["Practice Mode", "Exam Mode"], value="Practice Mode", label="Session Mode")
                diff_in = gr.Radio(["Easy", "Moderate", "Hard (Rank Booster)"], value="Moderate", label="Difficulty")
                lang_in = gr.Dropdown(LANGUAGES, value="English", label="Language")
            with gr.Row():
                cnt_choice = gr.Dropdown(["5", "10", "15", "20", "Custom"], value="5", label="Number of Questions")
                cust_cnt = gr.Number(value=5, label="Custom Count (Max 25)", precision=0)
                timer_in = gr.Number(value=15, label="Timer (Minutes, 0 = No Limit)", precision=0)
                neg_in = gr.Number(value=1.0, label="Negative Marking per Wrong MCQ")
            qtypes_in = gr.CheckboxGroup(
                ["MCQ", "Multiple Select", "Numerical", "Short Answer", "Long Answer"],
                value=["MCQ"],
                label="Question Formats"
            )
            test_extra_in = gr.Textbox(
                lines=2,
                label="✨ Extra Custom Instructions (Optional)",
                placeholder="e.g., Focus more on Carnot engine & graph-based questions, or include tricky assertion-reason style..."
            )
            gen_btn = gr.Button("🚀 Generate & Start Custom Test", variant="primary")

            q_display = gr.Markdown(
                "Configure your test above and click **Generate & Start Custom Test**.",
                latex_delimiters=LATEX_CONFIG,
                elem_classes="output-box"
            )
            radio_ans = gr.Radio(choices=[], label="Choose Your Option", visible=False)
            multi_ans = gr.CheckboxGroup(choices=[], label="Choose All Correct Options", visible=False)
            text_ans = gr.Textbox(lines=3, label="Enter Numerical or Written Answer", visible=False)
            with gr.Row():
                next_btn = gr.Button("Check Answer & Next ➡️", variant="primary")
                submit_btn = gr.Button("🏁 Submit Test & Generate PDF Scorecard")

            feedback_out = gr.Markdown(latex_delimiters=LATEX_CONFIG, elem_classes="output-box")
            pdf_download_banner = gr.HTML()
            pdf_file_out = gr.File(label="📥 Backup PDF File", visible=False)
            final_report_out = gr.Markdown(latex_delimiters=LATEX_CONFIG, elem_classes="output-box")

            gen_btn.click(
                generate_exam,
                [exam_in, sub_in, chap_in, mode_in, cnt_choice, cust_cnt, qtypes_in, diff_in, lang_in, timer_in, neg_in, test_extra_in],
                [q_display, radio_ans, multi_ans, text_ans, exam_state, feedback_out, final_report_out, pdf_download_banner, pdf_file_out]
            )
            next_btn.click(
                answer_next,
                [exam_state, radio_ans, multi_ans, text_ans],
                [q_display, radio_ans, multi_ans, text_ans, exam_state, feedback_out, final_report_out, pdf_download_banner, pdf_file_out]
            )
            submit_btn.click(
                finish_exam,
                [exam_state, radio_ans, multi_ans, text_ans],
                [final_report_out, pdf_download_banner, pdf_file_out]
            )

        # TAB 2: Customizable Notes & Problem Vault
        with gr.Tab("📚 Custom Notes & Problem Vault"):
            gr.Markdown("### ⚡ Build Notes Your Way — Cheat Sheet, Full Theory, or Only Practice Problems!")
            with gr.Row():
                n_exam = gr.Dropdown(EXAMS, value="JEE Main", label="Target Exam")
                n_sub = gr.Textbox(label="Subject", placeholder="e.g., Physics, Physical Chemistry, Mathematics")
                n_chap = gr.Textbox(label="Chapter / Topic", placeholder="e.g., Rotational Motion, Thermodynamics")
                n_lang = gr.Dropdown(LANGUAGES, value="English", label="Language")
            with gr.Row():
                n_style = gr.Radio(
                    [
                        "Only Practice Problems + Step-by-Step Solutions",
                        "Full Detailed Notes + Derivations + Examples",
                        "One-Page Quick Revision & Formula Sheet",
                        "Custom (Follow My Extra Instructions)"
                    ],
                    value="Full Detailed Notes + Derivations + Examples",
                    label="Choose Your Notes Format"
                )
                n_depth = gr.Radio(
                    ["Crisp & Short", "Standard Exam Level", "Deep & Exhaustive"],
                    value="Standard Exam Level",
                    label="Detail Level"
                )
            n_sections = gr.CheckboxGroup(
                [
                    "Core Concepts & Theory",
                    "Step-by-Step Derivations",
                    "Formula Vault",
                    "Solved Numericals & Problems",
                    "Shortcut Tricks & Exam Traps",
                    "Practice Exercise (Unsolved + Answer Key)"
                ],
                value=["Core Concepts & Theory", "Formula Vault", "Solved Numericals & Problems"],
                label="Select What You Want Included"
            )
            n_extra = gr.Textbox(
                lines=2,
                label="✨ Extra Custom Request (Tell AI Exactly What Else You Want)",
                placeholder="e.g., Give me 10 hard numerical problems only, or explain with real-life analogies, or add memory mnemonics..."
            )
            notes_btn = gr.Button("✨ Generate My Custom Study Material", variant="primary")
            notes_out = gr.Markdown(latex_delimiters=LATEX_CONFIG, elem_classes="output-box")
            notes_btn.click(
                generate_notes,
                [n_exam, n_sub, n_chap, n_style, n_sections, n_depth, n_lang, n_extra],
                notes_out
            )

        # TAB 3: Mistake Vision & Doubt Solver
        with gr.Tab("🔍 Mistake Vision Scanner"):
            gr.Markdown("### 🧠 Upload Photo or Type Any Doubt — Choose How You Want It Solved")
            doubt_img = gr.Image(type="pil", label="Upload Notebook / Question / Code Photo (Optional)")
            with gr.Row():
                doubt_mode = gr.Radio(
                    [
                        "Find My Mistake + Fix Step-by-Step",
                        "Full Detailed Solution",
                        "Shortcut / Trick Method Only",
                        "Hint Mode (Guide Me Without Spoiling Answer)"
                    ],
                    value="Find My Mistake + Fix Step-by-Step",
                    label="Solution Style"
                )
                doubt_lang = gr.Dropdown(LANGUAGES, value="English", label="Language")
            doubt_txt = gr.Textbox(lines=3, label="Describe Your Question or Doubt", placeholder="e.g., Check line 3 of my derivation or solve this integration...")
            doubt_extra = gr.Textbox(lines=2, label="✨ Extra Custom Instructions (Optional)", placeholder="e.g., Give 2 similar practice problems at the end, or explain using graphical method...")
            doubt_btn = gr.Button("🔬 Solve & Analyze My Doubt", variant="primary")
            doubt_out = gr.Markdown(latex_delimiters=LATEX_CONFIG, elem_classes="output-box")
            doubt_btn.click(solve_doubt, [doubt_txt, doubt_img, doubt_mode, doubt_lang, doubt_extra], doubt_out)

        # TAB 4: Screen-Time & Parent Guardian
        with gr.Tab("🛡️ Screen-Time & Parent Alert"):
            gr.Markdown("### 📱 Customizable Digital Discipline Tracker & Parent WhatsApp Report")
            with gr.Row():
                study_h = gr.Number(value=4.0, label="Actual Study Time (Hrs)")
                goal_h = gr.Number(value=6.0, label="Daily Study Target Goal (Hrs)")
                social_h = gr.Number(value=2.0, label="Social Media / Reels (Hrs)")
                gaming_h = gr.Number(value=1.0, label="Gaming / Entertainment (Hrs)")
            with gr.Row():
                parent_num = gr.Textbox(label="Parent's WhatsApp Number", placeholder="e.g., 919876543210")
                screen_img = gr.Image(type="pil", label="Upload Digital Wellbeing Screenshot (Optional)")
            screen_extra = gr.Textbox(lines=2, label="✨ Extra Custom Instructions (Optional)", placeholder="e.g., Make a Pomodoro schedule for tomorrow morning 6 AM to 10 PM...")
            screen_btn = gr.Button("📊 Analyze Screen Balance & Alert Parent", variant="primary")
            wa_link_out = gr.HTML()
            screen_out = gr.Markdown(elem_classes="output-box")
            screen_btn.click(analyze_screentime, [study_h, social_h, gaming_h, goal_h, parent_num, screen_img, screen_extra], [screen_out, wa_link_out])

        # TAB 5: Career Time-Machine
        with gr.Tab("⏳ Career Time-Machine"):
            gr.Markdown("### 🧭 Customize Your Future Career & Exam Simulation")
            with gr.Row():
                curr_cls = gr.Textbox(label="Current Class / Stage", placeholder="e.g., Class 11 Science, B.Sc, M.Sc")
                goal = gr.Textbox(label="Target Career / Exam", placeholder="e.g., IIT CSE, CSIR NET JRF, Doctor, NDA")
                horizon = gr.Dropdown(["3 Months", "6 Months", "1 Year", "2 Years", "5 Years"], value="1 Year", label="Simulation Timeline")
                c_lang = gr.Dropdown(LANGUAGES, value="English", label="Language")
            interests = gr.Textbox(label="Subjects & Skills You Enjoy", placeholder="e.g., Physics, C Programming, Research")
            marks = gr.Textbox(label="Current Strengths, Weaknesses & Daily Study Hours", placeholder="e.g., Strong in Physics, weak in Organic Chemistry, 5 hrs/day")
            career_extra = gr.Textbox(lines=2, label="✨ Extra Custom Request (Optional)", placeholder="e.g., Compare Backup Options like IISER/NISER vs Engineering, or include book list...")
            career_btn = gr.Button("🔮 Simulate My Custom Future Timeline", variant="primary")
            career_out = gr.Markdown(elem_classes="output-box")
            career_btn.click(career_simulator, [curr_cls, interests, marks, goal, horizon, c_lang, career_extra], career_out)

        # TAB 6: Resume & Mock Interview
        with gr.Tab("💼 Resume & Interview Prep"):
            gr.Markdown("### 🏆 Customizable ATS Resume Scorer & Mock Interview Coach")
            with gr.Row():
                role_in = gr.Textbox(label="Target Role / Scholarship / Program", placeholder="e.g., Software Engineering Intern, Research Fellowship")
                res_focus = gr.Radio(
                    [
                        "Full ATS Audit + Rewrite + 5 Interview Q&A",
                        "Resume Rewrite & Bullet Upgrades Only",
                        "10 Tough Mock Interview Questions + Answers Only"
                    ],
                    value="Full ATS Audit + Rewrite + 5 Interview Q&A",
                    label="Choose Output Mode"
                )
                res_lang = gr.Dropdown(LANGUAGES, value="English", label="Language")
            resume_in = gr.Textbox(lines=4, label="Paste Resume Summary, Skills & Projects", placeholder="e.g., Class 11 Science student skilled in C, Python, built Beyond 2.0...")
            res_extra = gr.Textbox(lines=2, label="✨ Extra Custom Request (Optional)", placeholder="e.g., Tailor for a summer research internship or write a cold email to a professor...")
            res_btn = gr.Button("🎯 Run Custom Career & Interview Prep", variant="primary")
            res_out = gr.Markdown(elem_classes="output-box")
            res_btn.click(resume_and_interview, [role_in, resume_in, res_focus, res_lang, res_extra], res_out)

        # TAB 7: MindCare Wellness
        with gr.Tab("💚 MindCare Wellness"):
            gr.Markdown("### 🌿 Personalized Mental Wellness, Focus & Stress Support")
            with gr.Row():
                mood = gr.Radio(["😊 Calm & Focused", "😰 Exam Stress", "😴 Burnout / Tired", "😔 Overthinking"], value="😰 Exam Stress", label="Current Mood")
                mind_style = gr.Radio(
                    [
                        "Gentle Empathy + 2-Min Calm Exercise",
                        "Practical Action Plan to Restart Studying",
                        "Motivational Pep Talk"
                    ],
                    value="Gentle Empathy + 2-Min Calm Exercise",
                    label="How Should MindCare Help?"
                )
                mind_lang = gr.Dropdown(LANGUAGES, value="English", label="Language")
            mind_input = gr.Textbox(lines=2, label="Share What's On Your Mind", placeholder="e.g., Exam-er tension-e porashonay mon bosche na...")
            mind_extra = gr.Textbox(lines=2, label="✨ Extra Custom Request (Optional)", placeholder="e.g., Give me a 25-minute Pomodoro focus reset routine...")
            mind_btn = gr.Button("💚 Talk to MindCare AI", variant="primary")
            mind_history = gr.Markdown(value="*Conversation with MindCare will appear here...*", elem_classes="output-box")
            mind_btn.click(mindcare_chat, [mind_input, mood, mind_style, mind_lang, mind_extra, mind_history], [mind_history, mind_input])

app.launch(
    server_name="0.0.0.0",
    server_port=int(os.environ.get("PORT", 7860)),
    css=custom_css,
    favicon_path="logo.png"

)

