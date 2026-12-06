# Final submission checklist — deadline **Sunday 6 December, 9:00 PM**

Submit on **both GitHub and Moodle**. Only **one** member submits on Moodle for the team, listing all names and IDs.
Presentations start **Monday 7 December** — every member presents and defends their own part.

## Grading (20 points)
| Item | Points | Where it comes from |
|------|--------|---------------------|
| Proposal | 1 | already submitted |
| Midsemester code & GitHub | 0 | — |
| Design (requirements, architecture diagram, message format, multi-client handling) | 1.5 | `docs/DESIGN.md` + report |
| Network setup (1 server + ≥3 simultaneous TCP clients) | 1.5 | code + video |
| Functionality (login, main feature, status/list, clean disconnect) | 2.5 | code + video |
| GUI working and responsive | 1.5 | `client.py` |
| Code quality + GitHub commits from **every** member | 1 | repository history |
| Report: structure & completeness | 1 | PDF |
| Report: architecture diagram & message table | 1 | PDF |
| Report: implementation & multi-client handling | 1 | PDF |
| Report: testing table | 1 | PDF |
| Slides (team) | 1 | slides |
| Delivery, own part (individual) | 1 | presentation |
| Understanding of main functionality (individual) | 1.5 | Q&A |
| Q&A responses (individual) | 1.5 | Q&A |
| Video: required steps in order | 1 | video |
| Video: every member appears and explains own part | 1 | video |

⚠️ Can't explain main functionality → 0/5 presentation. Can't explain own code → 0/8 implementation. Report >40% AI-generated → **0/4 for everyone**. Study `docs/CODE_WALKTHROUGH.md`.

## a) GitHub
- [ ] Copy these files into your existing cloned repository (keep the old history).
- [ ] **Each member commits their own part** with clear messages (e.g. `server: split command handlers`, `client: add status window`, `tests: timeout and rematch`, `docs: message format table`). Commits from every member are graded.
- [ ] README explains how to run server and clients (done — check it on GitHub).
- [ ] Repository is public, or the instructor is added as collaborator. Open the link in a private window to check.
- [ ] Put the repository link in the Moodle submission.

## b) Final report (one PDF, written by the team in your own words)
Required by the announcement — tick each one:
- [ ] Title page: course, instructor, all 4 names + IDs
- [ ] Short summary of what you built
- [ ] Problem and main features
- [ ] Architecture diagram (`docs/architecture.png`)
- [ ] Message format table — each message, who sends it, what it means (from `docs/DESIGN.md`)
- [ ] Implementation: how main features were built, **GUI screenshots** (your own), short code snippets
- [ ] How the server handles multiple clients
- [ ] Testing table: *What you tried | Expected | What happened* — must cover every main feature, **3+ clients at once**, **bad input**, **sudden disconnect**
- [ ] What each member worked on (match the Git commits)
- [ ] Conclusion
- [ ] Acknowledgement of tutorials, libraries and AI tools (ChatGPT, Claude, CMU dictionary, Python stdlib)
- [ ] Guide also asks for: a short Wireshark screenshot + explanation, and "what we would improve"

Suggested test rows (run them yourselves and write what actually happened):
| What you tried | Expected |
|----------------|----------|
| Start server, connect 4 clients, log in | 4 WELCOMEs, two matches start |
| Fifth client joins | waits until another player is free |
| Same username twice | "already online" error, back to login |
| LIST / PLAYER STATUS during matches | shows waiting, both matches with lives, finished |
| Valid word containing prompt | accepted on both screens, turn switches |
| Word without the prompt / fake word / repeated word | rejected with reason, still your turn |
| Typing when it's not your turn | entry disabled; raw `WORD` → NOT_YOUR_TURN |
| Wait 10 seconds | BOOM, life lost on both screens |
| Lose all 3 lives | opponent wins, PLAY AGAIN enabled |
| PLAY AGAIN on two finished clients | new match between them |
| Malformed message (e.g. `nc 127.0.0.1 5050` then `HELLO`) | ERROR|BAD_MESSAGE, server keeps running |
| DISCONNECT button | opponent wins by FORFEIT, other match continues |
| Kill a client (force-quit / close terminal) | same as above, server does not crash |
| Ctrl+C on server | clients show "Server stopped" |
| `python3 test_network.py` | all PASS lines |

## c) Video (5–10 minutes) — in **this order**
1. Start the server (show the terminal log).
2. Connect at least 3 clients (use 4 → two matches).
3. Log in on each client.
4. Main feature between clients: valid word, invalid word, timeout/BOOM, a winner; press PLAYER STATUS.
5. Something going wrong on purpose: bad input (repeated / fake word, duplicate username, or `nc` + `HELLO`) **and** a sudden disconnect (force-quit a client) — show the other match continues.
6. (Guide) quick look at the Wireshark capture: interface **Loopback (lo0)** for one Mac, filter `tcp.port == 5050`, right-click → Follow → TCP Stream to show the `JOIN|`, `TURN|` lines.
7. Stop the server with Ctrl+C.
8. **Every member appears** (camera or voice + face) and explains **their own part** for ~60 seconds.
- [ ] Upload the video file to Moodle.

## d) Slides
- [ ] Title + team, problem, features, architecture diagram, message table, multi-client handling (lock + timers), GUI screenshots, testing, who did what, demo/conclusion. One section per member.

## e) Moodle (one member)
- [ ] Report PDF · video file · slides · GitHub link · all names and IDs.
