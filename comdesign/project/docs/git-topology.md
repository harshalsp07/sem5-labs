# Git topology decision

**Decision (2026-11-14):** the project root `/home/harshal/course/comdesign/project`
is its own standalone git repository (branch `main`). The Rust engine in
`key-vault/` remains its **own repository** with its own history and its own
GitHub remote (`Kanadb30/key-vault`), and is tracked by the project repo as an
**embedded repository (gitlink)**.

## Why

* `key-vault` has 10+ commits of real engine history and a healthy remote;
  absorbing it via `git subtree` would rewrite nothing but adds no value for a
  single-author course project, and losing the nested `.git` would break
  `git -C key-vault push` muscle memory.
* A gitlink keeps the two histories independent: engine commits stay engine
  commits; compiler/console commits stay in the project repo.
* The project repo was created *because* `git ls-files` previously returned
  zero files for everything outside `key-vault` — the proposal, decks, and all
  new Python/console code are now version-controlled.

## Practical consequences

* Cloning the project repo alone will **not** include engine sources; clone
  `key-vault` separately (or push both to GitHub).
* Tags:
  * project repo: `demo-ready` tags mark every demoable state (convention).
  * key-vault repo: tag `v0-format` **before** the on-disk catalog/row format
    changes land (Phase 4 of the plan), so the legacy layout stays reproducible.
* Daily small commits in both repos; never commit `target/`, `node_modules/`,
  `.venv/`, `*.db`, or `uv.lock` regeneration churn.
