# 06. Security pass and ready to publish

**Read first:** `CLAUDE.md`, `docs/ARCHITECTURE.md` ("Security and privacy"), and the full repo.

**Do:**

1. Review the code as an attacker: file reading, hostile text, database queries, error messages, dependencies. Fix what you find and add a test for each fix.
2. Run a trial with a unique word in the contract and search for it in logs, database, temporary files and cache. It must not appear.
3. Search the repo and its history for keys, tokens, emails, personal data and local paths.
4. Write the English README with a real capture, the diagram, the numbers of the evaluation, the limits and a line saying it was built with Claude Code.
5. Prepare the static hosting configuration with a strict content policy, the preview image and a thirty-second script for the video.

**Do not:** publish, push or create accounts. Leave the commands ready for the owner.

**Done when:** a clean clone runs with only the README, and you give me a list of what is still weak.
