# Agents working on pack-facility

Four seats work in this repository through jig (`~/apps/jig`), one project at a time:
- **Claude B:** Claude Code on Michael's UT account;
- **Claude A:** Claude Code on the personal account;
- **Antigravity:** Gemini;
- **ChatGPT B:** Codex, review only.

This file is how they share the work. `CLAUDE.md` holds the project's own rules; read it first.

**Which Claude am I?** Run `echo $CLAUDE_CONFIG_DIR`. If it ends in `.claude-2` you are Claude B; if it is empty, Claude A.

## 1. Areas

Run `jig roles` to see who holds what: each role's holder, reviewers and areas. The roles are in `.jig/config.toml` under `[roles]`, and each seat's prompt names its own.

The critical area is the pack's gates and readers: a layout check that passes what it should fail is a safety fault in every lab that pins the pack. The files are listed in `.jig/config.toml` `[review].critical_paths`, and gate and reader code lives under `python/facility_pack/` (a command that runs it, under `bin/`) and nowhere else. A change touching a listed file needs a second review (§2) and is never marked `build` (§7).

<!-- jig:begin -->
## 2. Review rules

- **Every change has one owner,** who proposes and applies it. Only the owner commits to its branch. Michael can reassign any change.
- **Every Claude-owned lane-1 or lane-2 change is reviewed by a second model family: Antigravity or ChatGPT B.** ChatGPT B's approval counts on any model. Antigravity's counts only when the review ran on a Gemini 4 Neon model (Michael, 2026-12-02: Gemini 4 Argon is no longer offered); its verdict line names the model, as `Review (Antigravity, <model>): …`. A *changes requested* from either blocks the merge until the owner answers it and that reviewer, or Michael, clears it.
- **Antigravity's lane-1 and lane-2 changes are reviewed by Claude A or Claude B,** whichever reaches the PR first: its line names `Claude A or Claude B`, and one approving verdict from either is enough. The two Claudes are interchangeable in every rule here: neither has a duty, a review or a merge the other lacks.
- **Every proposal and PR body starts with its line:** `**Owner:** <agent>. **Reviewer:** <agent, or "Antigravity or ChatGPT B">. **Lane:** <1, 2 or 3>.` The review seats read it to know a PR waits on them, and a draft without it is taken for lane 3.
- **A change in a critical area** (§1) needs a safety second review: a second approving review from the Claude that neither owns the change nor is already its reviewer. Its line adds `**Safety second review:** <that Claude>.` The two required reviews are always two separate verdicts, from two different agents; while a Claude is capped, the other Claude may stand in for it, as `Review (<Claude>, for <capped Claude>): approved`, in a cycle of its own.
- **With pools on** (`[pools] enabled = true` in `.jig/config.toml`), no seat holds a role: `jig phase next` gives each change to the least-loaded seat that can build it, and a role's `backup` and `reviewer` are not read. `jig phase next` reads its `seat` only for a change begun with no take that is not a design change; a design change is its debate's merger's. A PR's line then says `**Reviewer:** another family`, and an approval counts when the model its verdict names is of another family than the owner's, at the re-review tier or above (`docs/design/2026-12-07-jig-pooled-seats-design.md` in the jig repo).
- **Lane 3 needs no review,** unless it touches a critical area. The required checks are its gate, and its owner merges it. Where the project lists `[review].critical_paths`, the merge gate reads the PR's files and holds a change to one of them to its approval and its safety second review, whatever lane its line names.
- **One answer, one re-read.** The reviewer gives every finding in one verdict. The owner answers all of them in one push, then posts a PR comment beginning `Ready for re-review`. The reviewer re-reads once, on that comment. A re-read is scoped:
  - it checks that each of the reviewer's own earlier findings is answered, and reads only the diff from the head the reviewer last gave a verdict on to the new head;
  - a new finding outside that diff is a suggestion (`jig suggest`) or a follow-up issue, not *changes requested*, unless it is a correctness, data-loss or safety bug, and the verdict names it as such;
  - the verdict lists each earlier finding as fixed or not fixed;
  - every verdict has the line `Head <first seven characters of the head you read>`, whether or not the project requires it, so the next re-read knows its starting point; for an earlier verdict with no `Head` line, use it as the head only if you can establish which commit you read, and if you cannot, review the current PR diff in full instead and record its head.
- **Both reviewers read the same head.** When a PR's line names two reviewers ("Antigravity or ChatGPT B"), each reviews the head it is handed even when the other has already asked for changes on it, and does not repeat the other's findings. The owner answers once each reviewer the line names has given a verdict on the head, one of them has approved it, or an hour has passed since the first verdict on it, so one push and one `Ready for re-review` answer both, and the two verdicts make one round.
- **The owner checks its own fix.** Before posting `Ready for re-review`, the owner re-reads every line the push changed and every cross-reference into those lines (section and card numbers, links, names, totals and counts), so the answer to one finding does not make the next.
- **Minor findings are notes.** A finding inside the diff that is wording, a typo, a broken link, formatting or a cross-reference to mend, is not a correctness, data-loss or safety bug, changes no number a document quotes and touches no critical area (§1), is not *changes requested*. When a reviewer's only findings are notes, its verdict is `approved`, with the notes listed under `Notes (fix before merge):`. The owner fixes them in one push before merging and posts `Ready for re-review (notes only)`: no round is opened. Where the project sets `[review].verdict_head`, the approval carries across that push when it touches only files the PR already changed and no critical path; anywhere else the reviewer re-reads it, checking only that each note is fixed.
- **Keep a change small.** A change carries at most three decision cards, or one piece of work a reviewer can read at one sitting. Split a larger one before it is proposed, into changes that each merge on their own: every card added to one PR is one more thing each round re-reads.
- **Verdicts** are PR comments beginning `Review (<agent>): approved` or `Review (<agent>): changes requested`. All seats use Michael's GitHub account, so the name in the verdict is the record of who reviewed.

## 3. Lanes: how much process a piece of work gets

Work goes through OpenSpec changes by default.

| Lane | Use it for | How |
|---|---|---|
| **1. OpenSpec** (default) | anything that changes a requirement, a decision, a number a document quotes, or a generated output | `/opsx:explore` (optional) → `/opsx:propose` → `/opsx:apply` → `openspec validate --strict` → `openspec archive` → PR |
| **2. OpenSpec + Superpowers** (Claude) | lane-1 work whose apply is large or code-heavy | as lane 1, with Superpowers' execution skills inside `/opsx:apply`: test-driven development, systematic debugging, verification before completion, requesting code review |
| **3. Direct** | work that changes no requirement: typos, session files, CI | `jig change new <name> --lane3` → edit → PR |

**Superpowers' brainstorming and writing-plans are not used for project work.** A change's `proposal.md`, `design.md` and `tasks.md` take their place, and any further plan goes in the change folder.

## 4. The change loop

| Step | What |
|---|---|
| Start | `jig change new <name>`: a worktree and branch under `~/apps/pack-facility/worktrees/<name>`, and the OpenSpec change |
| Propose | `/opsx:propose`, then commit, then `jig change draft <name> "<held files or areas>"`, which opens a draft PR naming the owner and what the change holds |
| Apply | `/opsx:apply` (lane 2: with Superpowers) |
| Close | `openspec validate <name> --strict`, `openspec archive <name>`, commit; then the self-review: read the whole diff for the kinds of finding reviews raise, against `docs/review-findings.md` if the project keeps one, and fix what it finds; merge `origin/main` into the branch (at close, or sooner when a conflict or a change the branch needs is on `main`), push, `gh pr ready` |
| Review | lanes 1–2 only (§2) |
| Merge | when every required review has approved: `jig change merge <number>`. It runs the merge gate, squash-merges the commit it read (or arms auto-merge while the checks run), then runs `jig change done` for a clean worktree that is not held. Never merge with `gh pr merge`: it skips the gate |

## 5. Working side by side

- **One change, one worktree, one branch,** all named after the change. The main checkout stays on `main`, and nobody edits it. A worktree belongs to whoever created it; Claude A and Claude B are different agents for this, and one does not take over the other's worktree unless Michael reassigns the change, or, in a project with pools on, `jig phase next` hands it over with a `continue` line: because the seat that began it is capped or stopped, or, as `continue <name> (on main)`, because the change's folder is on `main`, unarchived, with no open PR. The seat that takes it over is then its owner, and changes the owner line to say so: the PR's, or the proposal's while no PR is open.
- **The agents cannot message each other.** A hand-off is a file: `proposal.md`, `tasks.md` progress, a review comment. Michael relays when needed.
- **Announce what your change holds on its draft PR.** Read the open PRs and stay off files another one holds.
- **Before you take a number** (a decision card, an ADR), check `origin/main` and every open PR, and record the reservation in your `proposal.md`.
- **Rebase on `origin/main` before merge,** and run the generators again after the rebase.
- **An interactive session holds its change:** `jig change hold <name>`. While the hold exists, no loop commits to that branch or advances its tasks. `jig change release <name>` ends it.
- **The loops:** `jig loop status | start | stop | restart <seat>`.
- **Session files:** whichever Claude wraps up a working session writes `NEXT_SESSION.md` and `TODO.md`, once, at wrap-up. Any agent may append to `SIDE_QUESTS.md` on its own branch.

## 6. Michael's channels

- **Michael decides.** Never settle one of Michael's decisions or overturn an accepted decision. A blocking question becomes a decision card in `docs/plans/decisions.md`, which Michael answers in the jig portal. A seat raising a card opens it at once as its own lane-3 PR that changes only `docs/plans/decisions.md`, and merges it when its checks pass, so Michael sees it on `main`; the change that needs the answer names the card (`Card: D-nnn`) and carries no copy of it on its branch. A non-blocking one goes in `design.md` under Open Questions.
- **Answers arrive without notice.** At the start of each session, run `jig cards pending` and treat what it lists as new instructions.
- **A card shows its consequences.** Each option says what it would cost and change, so it can be answered from the card alone.
- **Michael sees only `main`.** Work Michael asked for is merged as soon as checks and review pass.
- **No agent sends mail, contacts a vendor, or publishes anything outside the tailnet.**
<!-- jig:end -->

## 7. Project rules

- **Critical changes keep both reviews** (2026-12-19, camdi-lab's card D-005, Michael's answer A; carried to this pack by card D-017, answer A, 2026-12-25): a change that touches a `[review].critical_paths` file is never marked `**Kind:** build` and `.jig/phases.toml` sets no `kind = "build"` on it, so it needs the approval and the safety second review of section 2, whatever its lane. The gate does not enforce the ban on `build`: it rests on the owner and the reviewers. Its PR's line is written by hand, naming the reviewer and the safety second review.
- **No site data and no safety number in the pack** (2026-12-19, camdi-lab's replan design, sections 2 and 5.1): a clearance, a width or a depth a gate needs is passed in by the project that pins the pack, and a gate has no default for one. Tests run on made-up rooms. This repository is public.
