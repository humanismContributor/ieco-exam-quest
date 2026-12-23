# 📈 IECO Exam Quest

A learning game for the economics module IECO (BFH). It is separate from IMBE Exam Quest.

## Start

Open PowerShell in this folder. The first line is needed only once.

```powershell
python -m pip install -r requirements.txt
```
```powershell
python -m streamlit run app.py
```

Then open http://localhost:8501. Press Ctrl+C in PowerShell to stop.

## The learning loop

1. **Try it** and say how you got there. A lucky guess counts as "not proven yet".
2. **Find the error**: first a hint and a second try, then what *your* answer suggests you mixed up.
3. **Explain it yourself** in one sentence, then compare it with the model explanation.
4. **New version**: the same idea with other numbers or another situation.
5. **Prove it**: a mistake is cleared after new versions are right on **two different days**.

## Your progress

- **On your own computer** it is saved in `my_progress.json` in this folder.
- **On the website** it is saved in your browser, on that device only. Other visitors have their own progress and cannot see yours.
- *Save progress as a file* in the sidebar makes a backup, or moves your progress to another device.

## Which source wins

Slides and class notes, then answer keys of quizzes and example exams, then the cheat sheet. The 🚩 page lists every conflict.

## Put it online

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
2. **Create app → Deploy a public app from GitHub**: repository `ieco-exam-quest`, branch `main`, main file `app.py`.
3. Click **Deploy**. Later pushes to `main` update the app.

## Change or add content

| File | Content |
|---|---|
| `content/topics.txt` | 18 lessons |
| `content/questions_micro.txt`, `questions_macro.txt` | concept questions, with a diagnosis for every wrong option |
| `quest/numbers.py` | questions with new numbers each time |
| `quest/graphs.py` | the 10 graph labs |
| `content/cards.txt`, `written.txt`, `sorts.txt`, `flags.txt` | flashcards, written tasks, sorting games, conflicts in the material |

After a change, run all checks (about one minute) and restart the app:

```powershell
python tests/run_all.py
```

The questions are written for this game. No course files, past exams or quizzes are included.
