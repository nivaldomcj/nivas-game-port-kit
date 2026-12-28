# Rules for the kit

The repository is public, and its skills are for anyone who ports a game.

- The skills speak of "the user", never of a person by name, and use "they". Names stand only in `LICENSE`, the plugin's manifests and the repository's address.
- A lesson from a port goes in without the game's name, its task numbers, its addresses or its file types. Write "seen in one port", and invent the examples.
- Nothing about anyone's machines, accounts or folders.
- Commit messages follow the same rules, in the form of the `git-commit` skill.
- The skills hold the method. What only one project needs stays in that project's notes (README.md, "What a project provides").
- After a change to `skills/init`, run `python3 -I skills/init/test_init.py`. After a change to a manifest or a skill's header, run `claude plugin validate .`.
- Markdown is never hard-wrapped: one paragraph per line.
