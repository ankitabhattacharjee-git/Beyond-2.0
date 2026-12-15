# 🚀 Beyond 2.0 — All-in-One Customizable AI Learning & Guardian Ecosystem

**SVC Tech AI Buildathon 2026 | Problem Statement 01: AI-Powered Education & Career Intelligence Platform**
### 🌐 Live Web App
👉 **[Launch Beyond 2.0 Live App](https://beyond-2-0.onrender.com)** *(Note: Hosted on Render free tier — first load may take ~30–50 seconds if the server is waking up)*


Beyond 2.0 is a unified, user-customizable AI learning, assessment, career simulation, and student wellness ecosystem built for competitive and board exam aspirants (JEE, NEET, CSIR NET, UPSC, Class 10/12 Boards) across **20 exams** and **8 Indian languages** (English, Bengali, Hindi, Tamil, Telugu, Marathi, Gujarati, Kannada).

---

## ✨ Key Modules (7-in-1 Ecosystem)

1. **📝 24/7 Interactive Test Series & Unicode PDF Scorecard:** Real-time dynamic mock test generator supporting MCQ, Multiple Select, Numerical, Short, and Long Answer formats with custom timers, negative marking, KaTeX math rendering, and downloadable Unicode Bengali/Hindi/English PDF scorecards via WeasyPrint.
2. **📚 Custom Notes & Problem Vault:** Tailored study guides, derivations, formula vaults, and solved numericals generated on demand with customizable depth and sections.
3. **🔍 Multimodal Mistake Vision Scanner:** Upload photos of handwritten derivations, textbook problems, or code snippets for step-by-step error diagnosis, shortcut tricks, or Socratic hint mode.
4. **🛡️ Screen-Time & Parent Guardian Alert:** Calculates a daily Focus & Discipline Index (0–100%), builds a 24-hour course-correction schedule, and generates one-click WhatsApp guardian reports in English and Bengali.
5. **⏳ Career Time-Machine:** Simulates dual 1-year academic trajectories comparing current study habits against an accelerated strategy alongside personalized stream/career roadmaps.
6. **💼 Career & Interview Prep Mentor:** Performs ATS resume audits, bullet-point rewrites, and role-specific mock interview Q&A.
7. **💚 MindCare Wellness Companion:** Empathetic AI stress-relief support with breathing exercises and Pomodoro study-restart plans.

---

## 🛠️ Tech Stack

- **Frontend / UI:** Gradio, Custom High-Contrast CSS3, KaTeX Math Rendering
- **Backend:** Python 3, JSON Schema Validation, Regex LaTeX Sanitizer
- **AI Engine:** Google GenAI SDK (`gemini-3.5-flash-lite`)
- **Document & Alerts:** WeasyPrint HTML-to-PDF, Noto Indic Fonts, WhatsApp Deep-Link API (`wa.me`)

---

## ⚙️ How to Run Locally or on Google Colab

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   
