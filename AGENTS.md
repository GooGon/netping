# NetPing project guidelines

- Read README.md, docs/architecture.md, and docs/roadmap.md before starting.
  Follow the phase approved by the user. Stop for review after Phase 3.
- Use Python 3.11, the standard library, curses, asyncio, Linux iputils
  ping, and zipapp. Do not install dependencies without permission. Never use sudo.
- Keep all writes inside the project unless the user approves another location.
  This includes fixtures, caches, logs, builds, and test artifacts. Do not
  overwrite or delete existing work destructively. Obtain specific approval
  before installing an executable in `~/.local/bin`.
- Do not change the network, DNS, routing, firewall, ICMP permissions or
  capabilities, NVIDIA or Intel drivers, Xorg, DKMS, driver packages,
  OS configuration, mounts, the NTFS file system, `.bashrc`, or `.profile`.
  Do not create systemd services.
- Use LF line endings and portable paths. Avoid symlinks and do not rely
  on executable bits in the workspace. Run Python with `-B`.
- Never hardcode a gateway, local address, or interface. Run subprocesses
  without a shell. Simulate failures with mocks and fixtures. Sandbox
  restrictions alone do not establish a network outage.
- Run commands from the project root. Report actual results and the limits
  of verification.

```sh
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
```

## Always-on dashboard in XFCE Terminal

- Design Ultra-wide Compact primarily for 117×8, with a minimum of 100×8.
  Show all three default targets without scrolling. Each target gets one
  row with status, current, average and maximum RTT, jitter, packet loss,
  and a horizontal sparkline. Keep the header and shortcuts concise.
  Avoid extra rows, wrapping, and flicker. Preserve the terminal background.
- Select a view automatically based on the available space and respond
  immediately to resizing. V cycles only through views that fit.
  Keep monitoring active when switching views.
- In Phases 6–7, add layout tests for 117×8, 100×8, and 120×8. Optimize CPU
  and memory use for sessions lasting hours or days. Verify stability in
  Phase 9 as described in docs/roadmap.md.

## Development governance

- The Project Owner defines requirements and acceptance criteria and
  approves each milestone. Work only within the approved scope. Preserve
  the architecture and roadmap. Wait for explicit approval before moving
  to the next phase.
- Communicate with the Project Owner in clear Indonesian, including reports
  and explanations. Use English for project documentation, user-facing
  content, source code, identifiers, and all new commit messages.
- Run unit and regression tests before requesting review. Document technical
  decisions, changes, obstacles, and limitations. Report only tests you ran.
- The system safeguards above apply throughout development. Keep changes
  inside the workspace, including tests and Git preparation.

## Local Git workflow

- Use `main` during this development phase and follow Conventional Commits.
  Check `git status` before and after work.
- Review every file for security issues before staging, including new files.
  Exclude credentials and personal information. If you suspect exposure,
  stop preparing the commit. Report only the location and category, never
  the value.
- Wait for staging approval and list paths explicitly. Do not use
  `git add .` without a review and specific approval.
- Review the staged file list and the contents of `git diff --cached`.
  Run `git diff --cached --check` before committing. Commit only the
  reviewed changes explicitly approved by the Project Owner.
- Do not change commit history or remotes without approval. Never force-push,
  run `git reset --hard` or `git clean`, or change global Git configuration.

## GitHub

- The Project Owner authorized the transition from private to public for
  v1.0.0 only after a successful security review of all files and history.
  Do not otherwise change visibility without explicit approval. A push requires
  explicit Project Owner approval separate from commit approval.
- Do not create releases, tags, GitHub Actions, or CI/CD workflows, or
  publish packages without approval.
- Do not access private SSH keys or store tokens or credentials in source
  code. Never bypass sandbox restrictions.
- If the sandbox limits networking or authentication, report the limitation
  and provide an alternative command for an authorized local terminal.
  See the [Project Owner's guide](docs/git-workflow.md).
