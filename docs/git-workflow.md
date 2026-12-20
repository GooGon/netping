# Git and GitHub guide for the NetPing Project Owner

**Feature acceptance, staging, a local commit, and a push to GitHub are
four separate decisions.** For example, you can accept backend test results
before sending that version to GitHub.

## Where changes are stored

Git keeps project history on your computer. GitHub stores a remote copy for
review by people with access. Your local repository may contain versions
that have never reached the remote. If the computer fails before another
copy exists, a local commit alone may be lost.

| Term | What it means during review |
|---|---|
| Working tree | Files in the project directory. Changes here may still be excluded from the next commit. |
| Staging area or index | Files and specific contents selected for the next commit. Later edits can make a working file differ from its staged version. |
| Commit | A local snapshot of the index, with a message and author identity. |
| Commit hash | A version identifier such as `f78769e`. Use it to match the final result to the approved version. |
| Branch | A line of development. NetPing currently uses `main` as its primary branch. |
| Remote origin | A local name for a synchronization destination. Check the destination before pushing. |
| Push | Sends local commits to the remote. The first push can include all earlier history, including files deleted from the latest version. |
| Fetch | Retrieves remote history and updates local remote-tracking information without merging changes into working files. |
| Pull | Retrieves and integrates remote changes. It can change working files and history. Request review before proceeding if versions differ. |

## Working with ChatGPT and Codex

1. The Project Owner describes requirements and acceptance criteria through
   ChatGPT. Agree on the scope and which areas must remain untouched.
2. Codex checks the starting state, reads [AGENTS.md](../AGENTS.md), and
   works within the approved scope. AGENTS.md instructs the agent. Git
   itself does not enforce these approvals.
3. Codex runs tests, reviews changes, and reports results, risks, and
   untested areas. The Project Owner reviews the findings.
4. After the security review, authorize staging by naming the files.
   Check the selected contents again, including new files.
5. Approve the local commit with a clear message. Verify the hash and file
   list afterward. A limited approval might read “Commit the reviewed file
   list locally. Do not push.”
6. Before a push, verify the destination repository, approved visibility,
   branch, author identity that will be shared, and every commit missing
   from the remote. Authorize the push separately, specifying the destination,
   branch, and latest hash. Review any subsequent changes again.
7. Publication, releases, tags, GitHub automation, and the next development
   phase each require separate approval.

### Reading commit messages

Use Conventional Commits. Begin each new English message with the change
type. Examples include `feat: add probe parser` for a feature,
`fix: handle empty output` for a fix, `docs: explain review steps` for
documentation, and `chore: update project rules` for maintenance.

## Safe local checks

Run these commands from the project directory. They do not send data to
GitHub. Review the output privately. Avoid sharing raw output that includes
personal details, sensitive file contents, or author identities.

| Command | Review question |
|---|---|
| `git status --short --branch` | Which branch is active and which files changed? |
| `git remote` | Is a remote named origin configured? |
| `git log --oneline -5` | What are the five latest local commits? |
| `git ls-files` | Which files are in the index? |
| `git diff --stat` | Which tracked files have unstaged changes? |
| `git diff --cached --name-status` | Which files will the next commit add, modify, or delete? |
| `git diff --cached` | What content is staged? Review this after checking the file names for sensitive material. |
| `git diff --check` and `git diff --cached --check` | Are there whitespace problems or conflict markers in the changes? |
| `git check-ignore -v -- sample.log` | Which rule ignores this sample file name? |

In short status output, the first column describes the index and the
second describes the working tree. `??` marks an untracked file, ` M` an
unstaged edit, and `AM` a newly staged file edited again afterward.
If only the branch line appears, Git reports no local file changes.
This alone does not confirm a successful push.

### Security review before staging

- Match every file name against the approved scope. Ordinary diffs omit
  untracked files marked `??`. Check documentation, test data, and history
  for secrets and private network details.
- [Ignore rules](../.gitignore) help Git skip new local files. They leave
  tracked files and earlier history intact. Use only fictitious values in
  `.env.example`. Store example test logs as synthetic `.txt` files.
  The `*.csv` pattern covers CSV files in all directories. Check logs with
  other extensions too. See the [Git ignore documentation](https://git-scm.com/docs/gitignore).
- If you suspect a secret is present, stop staging, committing, and pushing.
  Report only its category and location. Do not open credential directories,
  copy keys, or rewrite history. The Project Owner decides how to proceed.

## Troubleshooting

**Commit failed.** Check status and history first. Confirm whether Git
created the commit and whether the intended contents are still staged.
If the author identity is missing, ask the Project Owner to check it
privately. If the sandbox denies writes, report the limitation and perform
local checks in XFCE Terminal. Do not restage files in bulk.

**Push failed.** Check the local hash and GitHub history before retrying.
If the remote contains other changes, stop and request review. With network
approval and an existing remote branch, use `git fetch origin` followed by
`git log --oneline --left-right main...origin/main` to compare histories.
Do not immediately pull or force-push.

**SSH agent unavailable.** The agent assists with SSH authentication.
For an SSH remote, the Project Owner can run `ssh-add -l` privately in
XFCE Terminal. If the terminal cannot reach the agent, open a terminal in
the user session normally used for GitHub. If necessary, the Project Owner
can start a temporary agent for that terminal session with
`eval "$(ssh-agent -s)"` and check again. An active agent may have no
identities loaded. In that case, stop and let the owner manage authentication
privately. Codex does not open private keys.

With network access approved, the owner can test connectivity in a local
terminal using `ssh -T git@github.com` without pushing commits. Check the
server fingerprint against official guidance before accepting a new host.
Stop if it differs. Do not change system settings to bypass the sandbox.
See GitHub's [SSH authentication guidance](https://docs.github.com/en/authentication/troubleshooting-ssh/error-permission-denied-publickey)
and [connection test](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/testing-your-ssh-connection).

**Avoid destructive operations.** A hard reset can discard edits, Git
cleanup can delete untracked files, and a force-push can overwrite shared
history. NetPing prohibits all three. If results differ from expectations,
preserve the current state and report the discrepancy.

## Public release policy

The repository was private during development. The Project Owner authorized
public visibility for v1.0.0 after a successful security review of all tracked
files and Git history. Check visibility separately from push status. Confirm
the approved commit, tag, license, executable, and checksum before publishing.

## Verifying GitHub after an approved push

Open the destination repository, confirm the approved visibility, select
`main`, and open the commit list. Compare the latest hash, message order,
and file list with the local report. Inspect the commit diff for a sample
of approved files. If a hash differs or files are missing, record the
discrepancy and stop further pushes. Automated check indicators, if present,
cover only configured tests. Include the local regression report in
acceptance decisions.
