# imc-reply-gate-core

The code of Rob's imc-reply-gate: Claude hooks that check replies before they are sent.

This repository is fetched at run time by the imc-reply-gate loader plug-in (private marketplace robkh1984/imc-claude-plugins). The loader reads MANIFEST.json, downloads any file whose sha256 changed, refuses the update if any hash or path is wrong or the serial goes backwards, and falls back to its last good copy or to the copy bundled in the plug-in.

To release: change the files, bump `serial` (and `version`) in MANIFEST.json with every file's sha256, commit to main. Sessions pick it up within the loader's 10-minute refresh, plus GitHub's raw-file caching.

Where releases are pushed from (O15, OI-0997): a cloud session's clone, attached with add_repo (owner robkh1984, repo imc-reply-gate-core, access push) and cloned to /home/claude/imc-reply-gate-core. The Mac clone at ~/Claude/Improving-my-Claude/o4-routing/core has no GitHub push credential (measured O14: 'could not read Username for https://github.com'), so a lock, release or lift committed there stays local. Use the Mac clone for reading and `git pull` only, and check `git status -sb` shows no 'ahead' after any Mac-side commit. Every release follows hooks/releaselock.py: commit and push RELEASE-LOCK naming the session, push the release, then push the deletion of RELEASE-LOCK from the same session.

The hash list catches a damaged download. It does not protect against someone who controls this repository.
