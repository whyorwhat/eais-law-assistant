# Project 3 proposal

**Team name:** Chill guys

**Members:** Luca Beltrami, Simone Cotardo

**Track (standard or research):** Standard

**Hand in one proposal per team by Tuesday 24 November, 23:59.**

**Be concise! Answer in 1-3 sentences.** The purpose of this is simply to lay out what you plan on doing in enough detail for me to be able to quickly determine how feasible/appropriate it is. It does not need to be a beautiful document.

## 1. Task

1. What will your system do?
   It answers a user's legal question by finding the relevant articles of the Swiss Civil Code (SR 210) and the Code of Obligations (SR 220), in English, and giving a short answer that cites them.

2. Give one example input and the output you want for it.

   - User: _"My employer fired me while I was on sick leave. I have worked there for 3 years. Is this allowed?"_
   - System: a short answer such as "No. After the probation period, an employer cannot dismiss an employee who is sick for 90 days in the 2nd to 5th year of service, and a dismissal during this period is void", citing Art. 336c of the Code of Obligations.

3. Why is the task hard for current AI systems?
   (1) Users write in everyday words and the law uses legal terms: "fired while sick" against "the employer may not terminate the employment relationship ... while the employee ... is partially or entirely prevented from working by illness" (Art. 336c para. 1 let. b CO).
   (2) Once the law is split into articles, an article can lose its context when read on its own: Art. 271 CO says only "Notice of termination may be challenged where it contravenes the principle of good faith", and only its headings say that it is about rented homes and business premises.

## 2. Design decision and technique

1. Which part of your system's design will you experiment with?
   Context engineering (design area 1b): how we prepare the law articles that our system searches.

2. Which paper or report will you take a technique from? Give the authors, title, venue, year and a link.
   Kexin Wang, Nils Reimers, Iryna Gurevych. "DAPR: A Benchmark on Document-Aware Passage Retrieval." ACL 2024. https://aclanthology.org/2024.acl-long.236/

3. What is the technique, in your own words, and what result did the authors measure to show its effectiveness?
   The authors add the document's title to the start of each passage, so that the passage keeps the context of its document when it is searched. This improved search on 4 of their 5 datasets and made it worse on 1. The biggest gains were on questions that need the document's context (NQ-hard, where nDCG@10 went from 0 to 34–40).

## 3. Data

1. Where will your data come from?
   We use the English laws from [Fedlex](https://www.fedlex.admin.ch) in the versions in force today: the Civil Code of 1 July 2026 and the Code of Obligations of 1 October 2026, about 2,750 articles in total. We write the questions and their correct articles ("gold articles") ourselves.

2. If you create a dataset/benchmark cases yourselves, or have a model create them, how will you make sure the data is good?
   - **Representativeness:** we write 150 questions in everyday language, based on ch.ch FAQs and legal-advice forums. That is 25 questions for each of six areas, so that no area dominates: employment, renting, buying and selling, marriage and divorce, inheritance, and property and neighbours.
   - **Hand checking:** each of us writes half of the questions (with the help of an LLM), and the other one checks every question and its gold articles against the law (without LLM-judge). If we can't agree on a case, we drop it, and an LLM never writes questions or chooses gold articles.
   - **Fixing problems:** a script flags near-duplicate questions and questions that copy the article's wording (too easy), and we rewrite or drop them.

3. How many cases will you put in your development/training set and in your test set? How many held-out test/validation sets will you compile?
   We'll have 150 cases: 50 development and 100 test. There is one test set, which we upload to Gradescope before our first change and never edit.

## 4. Experiments

1. Which system configurations will you compare, and what will you change between them? If you were going to make a graph showing something, list the graphs and the axes you'd use.
   All versions will search the same collection, with one article per passage, using the same embedding model (`bge-m3`) and no BM25, so that only the text of each chunk changes. Keyword search would also do poorly on everyday words (1.3).
   - **A (baseline):** the plain article.
   - **B (change):** the article with its heading path in front, e.g., "Code of Obligations > Title Eight: The Lease > Section Three: Protection against Termination of Leases ... | Art. 271 ...".
   - **A-v2:** use A’s plain articles but return more results, so the answer model receives about as many tokens as it does with B. Headings make each article longer, so A-v2 answers the question: is the extra text better spent on headings (B) or on a few more articles (A-v2)? If B still wins, the headings really help.

   **Steps:** on the development set, we will run A first and label each missed result by cause: vocabulary, missing context, both, or another reason. We will then run B and A-v2 to see which misses the headings fix. On the test set, we will label A’s misses before running B. We expect B to fix only missing-context misses, so if most misses are about vocabulary, B will gain little, and we will report that.

   **Graphs:**
   - Graph 1: y-axis: recall@k; x-axis: retrieved tokens; one line for A and one for B.
   - Graph 2: y-axis: number of A's misses; x-axis: miss type; each bar shows how many misses B fixes.
   - Graph 3: y-axis: citation correctness; x-axis: tokens sent to the model.

2. Which metrics will you track? For each one, say how you will compute it.
   - **Recall@k:** the share of questions with a gold article in the top k results (with k = 1, 3, 5, 10, 20).
   - **Citation correctness:** the answer cites at least one gold article and whether every cited article appeared in the search results.
   - **Answer quality:** a model grades the answer against the gold articles. We will check its grades by hand as described at 4.4
   - **Cost per case:** tokens and dollars.
   - **Time per case:** seconds per question.
   - **No-usable-answer rate:** the share of questions where the system crashes, times out or can't be parsed.

3. Which of these metrics will you use to decide whether a change helped? Which others will you watch, so you notice when a change improves one metric and makes another worse?
   B's recall@5 against A-v2's recall at the same number of retrieved tokens decides whether the change helped. We also track citation correctness, cost, time and the no-usable-answer rate. For each k, we report how much recall@k rises from A to B, and we list the questions that only B retrieves and those that only A retrieves.

4. How will you make sure you measure what you intend to measure?
   A question can have several acceptable gold articles, and we check that the scorer marks an almost-right answer as wrong (e.g., Art. 336 instead of Art. 336c). To see whether we can trust the LLM grader (4.2), we grade 50 answers by hand and compare our grades with the model's. We can trust the model grader only if it agrees with us on at least 90% of them.

5. How many times will you run each configuration, and how will you tell a real difference from the variation between runs?
   Search gives the same results each time, so we will count the questions where only B finds a gold article and those where only A-v2 does. We will count B as better only if it wins on significantly more questions under an exact McNemar test (*p* < 0.05). For example, 10 wins against 2 qualifies, while 6 against 3 does not. Since generated answers can vary, we will run the answer step three times and count how many questions get a different result across runs.
