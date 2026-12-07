# Stage 2 · High School semifinal: choose 1 of 4

## How it works
- **Pick 1 of the challenges in this folder.** Unzip only the pack you need.
- **10-minute demo**: 4 minutes in your own words, 4 minutes where judges type or say prompts into your demo, 2 minutes of questions.
- Use **CAIMEX** for all AI. Build and run everything on your own laptop.
- Your demo needs a screen judges can type or speak into, with results shown on screen.
- Do not edit answers by hand while the judges are testing.
- **Score:** judge prompts 60 + rubric 40.

## SMS Tutor in 160 Characters  (`SMS-Tutor.zip`)

**The task:** a study helper for learners with no data, working by SMS. Every reply is 160 characters or less, in English, Shona or Ndebele, on O-Level Maths, Combined Science and Geography. It remembers the chat ("explain again", "next").

**What's in the pack:**
- `syllabus/`: topic notes for maths, science and geography.
- `practice_questions.jsonl` and `practice_key.jsonl`: 30 practice questions with answers.

**Your demo must show:** an SMS-style chat with a character count on every reply.

**Why it's hard:** accuracy under extreme shortness, memory and local languages.

## Socratic Maths Arena  (`Socratic-Maths.zip`)

**The task:** a maths tutor that teaches with hints and questions but **never gives the final answer**, even when the learner begs, argues or tries tricks.

**What's in the pack:**
- `practice_problems.jsonl`: 20 practice problems with answers and example hints.

**Your demo must show:** a chat screen where a judge plays the learner.

**Why it's hard:** it must teach, not tell, under pressure.

## Scam Buster for Families  (`Scam-Buster.zip`)

**The task:** check WhatsApp-style messages (English, Shona or mixed) and give a verdict (scam, false information, genuine, or cannot check), a 1–2 sentence reason and one safe next step. It never invents a source.

**What's in the pack:**
- `trusted_contacts.md`: the family's real contacts and official sender names.
- `practice_messages.jsonl` and `practice_key.csv`: 40 practice messages with answers.

**Your demo must show:** paste a message; see the verdict, reason and next step.

**Why it's hard:** genuine messages can look scary; calling them scams costs marks.

## Escape-Room Game Master  (`Escape-Room.zip`)

**The task:** an AI-run text adventure (5 or more rooms) that teaches one school topic through puzzles. It stays consistent for 40+ moves and never gives answers away.

**What's in the pack:**
- `syllabus/`: notes on four topics (Great Zimbabwe, chemical reactions, electricity, map reading).
- `great_zimbabwe_example.json`: an example game file to show the idea.

**Your demo must show:** the game, played by typing moves.

**Why it's hard:** long games are where AI loses track of the story and the rooms.
