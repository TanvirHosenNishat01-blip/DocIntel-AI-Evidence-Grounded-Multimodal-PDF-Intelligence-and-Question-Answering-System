# Viva preparation · English and বাংলা

Explain why the protected English release is the dependable demonstration path and present the measured multilingual tradeoffs separately. For an ambiguous pronoun, point out that the endpoint is stateless and the experimental clarification adds no facts or sources. For Gemini, distinguish an infrastructure error from a book-supported abstention. [Final release report](FINAL_MULTILINGUAL_RELEASE_REPORT.md)

Open the code and demonstrate a question when possible. Use the actual report for results. The chat's answer language follows the current runtime behavior; these Bengali notes help explain the implementation.

| Topic | Simple English | সহজ বাংলা |
| --- | --- | --- |
| RAG | Retrieve passages, then answer using that evidence. | আগে বই থেকে প্রাসঙ্গিক অংশ খুঁজি, পরে সেই তথ্য দিয়ে উত্তর তৈরি করি। |
| Embeddings | BGE maps text into 384 numbers so related meanings can be compared. | BGE লেখাকে ৩৮৪টি সংখ্যায় রূপ দেয়, ফলে অর্থের মিল তুলনা করা যায়। |
| Vector search | Compare the query vector with stored passage vectors. | প্রশ্নের ভেক্টরের সঙ্গে সংরক্ষিত অংশগুলোর ভেক্টর তুলনা করি। |
| NumPy exact search | Check every stored vector. The corpus is small, and Windows blocked the FAISS DLL. | সব ভেক্টরের স্কোর হিসাব করি। ডেটা ছোট, আর Windows-এ FAISS DLL চালু হয়নি। |
| Cosine similarity | For unit vectors, the dot product equals cosine similarity. | দুই ভেক্টরের দৈর্ঘ্য ১ হলে dot product-ই cosine similarity। |
| BM25 | Rank passages by informative shared words and term frequency. | গুরুত্বপূর্ণ মিল থাকা শব্দ ও তাদের উপস্থিতির ভিত্তিতে অংশ সাজায়। |
| Reciprocal rank fusion | Combine the rankings without mixing incompatible raw scores. | কাঁচা স্কোর যোগ না করে দুই তালিকায় অবস্থান দেখে মিলিয়ে সাজাই। |
| Chunking | Split by document structure. Keep each table, formula and worked example whole. | নথির গঠন ধরে ভাগ করি। প্রতিটি টেবিল, সূত্র ও উদাহরণ অক্ষত রাখি। |
| Parent-child retrieval | Search a compact child when needed, then recover the complete parent. | ছোট অংশ খুঁজে মিল পেলে তার পূর্ণ টেবিল বা figure ফিরিয়ে আনি। |
| Multimodal processing | The same book supplies text, tables, vector plots, diagrams and formulas. | একই বই থেকে লেখা, টেবিল, গ্রাফ, ডায়াগ্রাম ও সূত্র কাজে লাগাই। |
| Structured tables | A cell retains its row and column meaning. | সেলের তথ্য কোন সারি ও কলামের তা অক্ষত থাকে। |
| Figure descriptions | Audited descriptions are searchable. An actual PDF crop supports inspection. | যাচাই করা বর্ণনায় খোঁজা যায়, এবং PDF-এর আসল crop দেখে মিল যাচাই করা যায়। |
| Token limits | The actual tokenizer checked the 512-token input limit. The longest embedded chunk used 473. | বাস্তব tokenizer দিয়ে ৫১২ টোকেন সীমা যাচাই করেছি। সর্বোচ্চ ব্যবহৃত অংশে ৪৭৩ টোকেন ছিল। |
| Deterministic math | Python validates inputs and computes with an allowlisted formula. | Python ইনপুট যাচাই করে অনুমোদিত সূত্র দিয়ে ফল হিসাব করে। |
| Decision-tree traversal | Check each printed branch and follow its yes/no path. Equality does not satisfy “above.” | প্রতিটি শর্ত দেখে হ্যাঁ বা না শাখা অনুসরণ করি। সমান হলে “above” সত্য হয় না। |
| Grounding | Claims need evidence from the supplied book. | উত্তরের দাবিগুলো সরবরাহ করা বইয়ের প্রমাণ দিয়ে সমর্থন করতে হয়। |
| Gemini execution | One answer can need a bounded retry. Count logical calls, SDK attempts, received drafts, and grounded HTTP responses separately. | একটি উত্তরের জন্য সীমিত retry হতে পারে। Gemini call, SDK attempt, পাওয়া draft এবং যাচাই করা HTTP উত্তর আলাদা করে গুনি। |
| Timing | Warm local latency measures requests without Gemini. SDK latency includes network and provider work. Local draft validation has its own timer. | স্থানীয় সময় মাপি Gemini ছাড়া। SDK-এর সময়ের মধ্যে নেটওয়ার্ক ও provider-এর কাজ থাকে। Draft যাচাইয়ের সময় আলাদাভাবে মাপি। |
| Hallucination | A plausible-looking claim may lack evidence. Quote and number checks catch some cases. | বিশ্বাসযোগ্য শোনালেও তথ্যের প্রমাণ নাও থাকতে পারে। উদ্ধৃতি ও সংখ্যা যাচাইয়ে কিছু ভুল ধরা পড়ে। |
| Abstention | If the book does not support an answer, return an explicit refusal and no sources. | বইয়ে তথ্য না থাকলে তা জানাই এবং কোনো citation দিই না। |
| Citation validation | The backend attaches actual section, physical page, type and label from verified chunks. | যাচাই করা অংশ থেকে backend প্রকৃত section, PDF page, type ও label দেয়। |
| FastAPI and Pydantic | FastAPI handles HTTP. Pydantic validates requests, response shapes and source fields. | FastAPI HTTP অনুরোধ নেয়। Pydantic অনুরোধ, উত্তর ও citation-এর ধরন যাচাই করে। |
| Recall@K and MRR | Recall@K checks whether gold evidence enters the first K results. MRR measures how early the first gold match appears. | প্রথম K ফলে প্রমাণ আছে কি না Recall@K বলে। প্রথম সঠিক ফল কত আগে এসেছে MRR তা মাপে। |
| Accuracy and latency | Overall accuracy divides correct answers by all questions. p50 is median time, and 95% of samples fall at or below p95. | সব প্রশ্ন দিয়ে সঠিক উত্তরের সংখ্যা ভাগ করলে overall accuracy। p50 মাঝের সময়, আর ৯৫% অনুরোধের সময় p95-এর সমান বা কম। |
| Unseen vs. regression | The first score tests a frozen unseen dataset. After it informed fixes, rerunning the same questions measured regression. The 20 confirmation questions provide a separate unseen check. | প্রথম স্কোর নতুন প্রশ্নে পাওয়া। সেই ফল দেখে কোড বদলানোর পর একই প্রশ্নের রান regression। নতুন ২০টি প্রশ্ন দিয়ে আলাদা যাচাই হয়েছে। |
| Multi-source recall | Any-source recall asks whether one gold group was found. All-source recall requires every essential group. | Any-source recall-এ অন্তত একটি দরকারি উৎস লাগবে। All-source recall-এ প্রতিটি দরকারি উৎস লাগবে। |
| Query understanding | Expand verified book abbreviations (ML, KNN, SVM, PCA) without blindly expanding ambiguous acronyms like CV; route book/chapter overview requests to actual Preface and Chapter Summary chunks. | বইয়ে যাচাই করা সংক্ষিপ্ত রূপ (ML, KNN, SVM, PCA) প্রসারিত করি, কিন্তু অস্পষ্ট সংক্ষিপ্ত রূপ (যেমন CV) অনুমান করি না; বই বা অধ্যায়ের সারসংক্ষেপ সরাসরি Preface ও Chapter Summary থেকে দেখাই। |

## Practice questions

- What happens if the local parser misses a mathematical input? Gemini can identify a verified rule and exact phrases that supply each input. Python checks those bindings, computes the result and assembles the citation. **বাংলা:** Gemini সূত্র আর প্রশ্নে দেওয়া মানের অংশ চিহ্নিত করে। মান যাচাই, হিসাব ও উৎস যোগ করে Python।
- What happens when a draft fails grounding? Gemini gets one corrective generation with the same evidence and a safe validation message. A second rejection returns a visible error. **বাংলা:** একই প্রমাণ আর যাচাইয়ের বার্তা দিয়ে একবার উত্তর ঠিক করার সুযোগ দেওয়া হয়। আবার ব্যর্থ হলে API ত্রুটি দেখায়। [Phase 05.5 verification](PHASE_05_5_FINAL_RELEASE_REPORT.md)

- How can a correct calculation fail grounding? The prose validator checks model-stated numbers against quoted evidence. New scenario arithmetic should run in the deterministic engine using the supplied inputs and a verified book rule. [Reasoning report](REASONING_IMPROVEMENT_REPORT.md)
- Why can chapter numbers appear in supported prose? They are verified source metadata. The numeric-claim check still applies to other numbers. [Grounding analysis](GROUNDING_REJECTION_ANALYSIS.md)

**Why reuse a pretrained model?** The task supplies one specific book. Retrieval lets us locate its evidence and keep a clear audit trail without a training dataset.

**বাংলা:** একটি নির্দিষ্ট বই থেকে উত্তর দিতে হবে। নতুন মডেল শেখানোর ডেটা লাগে না, আর retrieval দিয়ে প্রমাণের ঠিকানা দেখা যায়।

**Why is this book the only source?** It is the assignment's source boundary. The assignment PDF, benchmark keys and development notes are never part of `app.retrieval.corpus.load_corpus` inputs.

**বাংলা:** কাজের নিয়ম অনুযায়ী উত্তর শুধু বই থেকে আসবে। প্রশ্নপত্র, benchmark বা রিপোর্ট দিয়ে index বানানো হয়নি।

**Why use hybrid search and full parents?** Dense search handles related wording. BM25 and exact labels find exact terms. `HybridRetriever` recovers the complete source so a small matching row group does not lose the rest of its table.

**বাংলা:** অর্থের মিলের জন্য dense search, হুবহু শব্দ ও লেবেলের জন্য BM25 ও exact lookup। মিল পাওয়া ছোট অংশ থেকে পূর্ণ প্রমাণ দেখাই।

**Walk me through the loan and house examples.** Figure 7.1.1 traces both threshold branches in `figure_reasoner.py`. The house handler in `math_engine.py` substitutes the two values into the audited model and converts thousands of dollars to dollars.

**বাংলা:** loan tree-তে দুই শর্ত ধরে শাখা দেখি। বাড়ির উদাহরণে আয়তন ও বয়স সূত্রে বসিয়ে হাজার ডলারের ফলকে ডলারে রূপান্তর করি।

**How do you prove the product works?** Reproduce the documented index, run `pytest`, and run `evaluation.evaluate --mode api --split all` against the server. Explain the failures, the difference between source recall and answer accuracy, and which cases need a live provider.

**বাংলা:** index তৈরি করে test ও API benchmark চালাব। কোথায় প্রমাণ পাওয়া গেছে, কোথায় উত্তর সঠিক ছিল, আর কোথায় Gemini চালু না থাকায় ব্যর্থ হয়েছে আলাদা করে দেখাব।
