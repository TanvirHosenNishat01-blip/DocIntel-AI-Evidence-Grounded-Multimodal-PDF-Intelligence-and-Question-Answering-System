# Demo script · about four minutes

Before recording, place the reference PDF, build the index, start the app, and open the chat at `http://127.0.0.1:8000/`. Warm `/ready` first. Use a clean browser tab and keep your `.env`, keys, and other tabs offscreen.

| Time | Say and show |
| --- | --- |
| 0:00–0:25 | “Hi, I’m [your name]. I built DocIntel AI for the NidusLab internship home task. It answers questions from Machine Learning Essentials and shows the page behind each answer.” Show the reference sidebar and the chat. |
| 0:25–0:55 | “Text alone loses table structure and can miss figures drawn into a PDF. I preserve table cells and searchable descriptions, and use hybrid retrieval to find complete evidence. Calculations run in Python.” |
| 0:55–1:35 | Click **Book overview** (`Talk about the book.`) or **Core concept** (`What is ML?`) to show natural-language abbreviation & Preface grounding, then click **Table comparison** (`Which algorithms are slow to scale to big data?`). Point out k-nearest neighbours and kernel SVM and open **Table A.1.1 · p. 47**. |
| 1:35–2:15 | Start a fresh conversation and click **Figure decision tree**. Open **Figure 7.1.1 · p. 33** and click **Zoom figure** to show the crisp lightbox crop. Trace income above 40k → yes, debt ratio 0.5 above 0.45 → yes, then Reject. |
| 2:15–2:50 | Click **Book math formula** in a new conversation. Show the substituted coefficients, **$179,500**, and the formula and units on PDF page 16. |
| 2:50–3:15 | Click **Out-of-scope check** (`Who discovered penicillin?`) to show the calm abstention badge and empty evidence. If Gemini has since been verified, ask `"Why can a single perceptron not solve the XOR problem?"` and open its citations. |
| 3:15–4:00 | “The 50-question regression scored 46/50 (46/46 completed; 4 needed an unconfigured LLM) plus 19/19 completed on a 24-question natural-language challenge, with 151 passing automated tests and ~42 ms median local latency. I used exact NumPy search because the corpus is small and Windows blocked the native FAISS DLL.” State any changed results from live Gemini verification, then thank the reviewers. |

Use the latest facts after retesting. The current local run verified the table, figure, calculation, and abstention tracks. If Gemini remains unconfigured, describe that limitation aloud instead of presenting a mocked or scripted response. This document is a script. Recording, uploading, and access checks are applicant actions.
