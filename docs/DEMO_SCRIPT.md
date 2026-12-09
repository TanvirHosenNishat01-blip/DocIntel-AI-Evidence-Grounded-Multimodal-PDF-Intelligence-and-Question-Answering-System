# Demo script · about four minutes

Before recording, place the reference PDF, build the index, start the app, and open the chat at `http://127.0.0.1:8774/`. Warm `/ready` first. Use a clean browser tab and keep your `.env`, keys, and other tabs offscreen.

| Time | Say and show |
| --- | --- |
| 0:00–0:25 | “Hi, I’m [your name]. I built DocIntel AI for the NidusLab internship home task. It answers questions from Machine Learning Essentials and shows the page behind each answer.” Show the reference sidebar and the chat. |
| 0:25–0:55 | “Text alone loses table structure and can miss figures drawn into a PDF. I preserve table cells and searchable descriptions, and use hybrid retrieval to find complete evidence. Calculations run in Python.” |
| 0:55–1:35 | Click **Book overview** (`Talk about the book.`) or **Core concept** (`What is ML?`) to show natural-language abbreviation & Preface grounding, then click **Table comparison** (`Which algorithms are slow to scale to big data?`). Point out k-nearest neighbours and kernel SVM and open **Table A.1.1 · p. 47**. |
| 1:35–2:15 | Start a fresh conversation and click **Figure decision tree**. Open **Figure 7.1.1 · p. 33** and click **Zoom figure** to show the crisp lightbox crop. Trace income above 40k → yes, debt ratio 0.5 above 0.45 → yes, then Reject. |
| 2:15–2:50 | Click **Book math formula** in a new conversation. Show the substituted coefficients, **$179,500**, and the formula and units on PDF page 16. |
| 2:50–3:15 | Click **Out-of-scope check** (`Who discovered penicillin?`) and show the empty source list. |
| 3:15–4:10 | Ask “Compare Table 7.2.1 and Figure 5.5.1. Why might early stopping matter for boosting, and what pattern in those curves signals overfitting?” Open Table 7.2.1 and Figure 5.5.1 to show the two pieces of evidence. The archived protected run answered this question successfully. Give the 76-question score and distinguish warm local latency from Gemini latency. [Release audit](PHASE_05_2_REPORT.md) |

Show the grammatically incorrect “What are machine learning?” with its p. 5 definition and ask “In Table 3.5.1, does Ridge set weights exactly to zero?” to show the false-premise correction. Both were verified on the protected release. Use the launcher’s displayed URL for a fresh checkout. Run the provider probe before recording and use the response and citations that appear in the app. Recording, uploading, and access checks are applicant actions. [Live LLM verification](LIVE_LLM_VERIFICATION.md)
