# Word Bomb — report outline (headings only — the team writes the text)

> The report must be written by the team. If it is more than 40% AI-generated, **every member gets 0/4**. Use this only as a list of headings; write each section yourselves. The tables in `docs/DESIGN.md` (message format, requirements) and the diagram may be reused because they describe the design, but explain them in your own words.

Target: 6–12 pages, one PDF.

1. **Title page** — SE239 Network Programming, Dr. Ahmad Sawalmeh, Alfaisal University; Sarah Almoqhim 202502039, Alanoud Alnasser 202501269, Sarah Alhezaimi 202501568, Deema Aldawood 202501812; GitHub link.
2. **Summary** — what you built, in 4–5 sentences.
3. **Problem and main features** — the game, the rules, the requirements list.
4. **Architecture** — `docs/architecture.png` + a paragraph explaining each box.
5. **Message format** — the table (message | sent by | meaning) and error reasons; explain newline framing.
6. **Implementation** — login, matchmaking, turns/timer, word check, LIST, disconnect, GUI. Short real snippets (5–15 lines) from `server.py`, `game.py`, `client.py`, and your own GUI screenshots (welcome, gameplay, invalid word, BOOM, winner, status window).
7. **Handling multiple clients** — thread per client, the lock, turn numbers on timers, `finally:` cleanup, the client's queue.
8. **Testing** — table: what you tried | expected | what happened. Must include every main feature, 3+ clients at once, bad input and a sudden disconnect. Mention `test_network.py` results.
9. **Wireshark** — one screenshot of `tcp.port == 5050` / Follow TCP Stream + 3–4 sentences.
10. **Team contributions** — who did what (should match Git commits).
11. **Future improvements** — e.g. better dictionary, more than 2 players per match, passwords, encryption (TLS).
12. **Conclusion**.
13. **Acknowledgements** — Python standard library, CMU Pronouncing Dictionary, any tutorials, ChatGPT and Claude (say what each was used for).
