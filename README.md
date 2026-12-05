# imc-reply-gate-core

The code of Rob's imc-reply-gate: Claude hooks that check replies before they are sent.

This repository is fetched at run time by the imc-reply-gate loader plug-in (private marketplace robkh1984/imc-claude-plugins). The loader reads MANIFEST.json, downloads any file whose sha256 changed, refuses the update if any hash or path is wrong or the serial goes backwards, and falls back to its last good copy or to the copy bundled in the plug-in.

To release: change the files, bump `serial` (and `version`) in MANIFEST.json with every file's sha256, commit to main. Sessions pick it up within the loader's 10-minute refresh, plus GitHub's raw-file caching.

Where releases are pushed from (O15, OI-0997; route changed 2026-12-04, chat "Improving my Claude (Overall)" review): any cloud session, through the Composio GitHub connection (account robkh1984), with no add_repo and so no approval prompt. Measured 2026-12-04 20:13 PST: GITHUB_COMMIT_MULTIPLE_FILES committed 793b54d on a throwaway branch and GITHUB_DELETE_A_REFERENCE removed it, main unchanged at b32a7e4; a plain `git push` from an unattached session is refused by the session's git proxy. Read the core with a plain `git clone` (public repo, no attach). Use add_repo (access push) only when a step genuinely needs `git push` from a local clone. The Mac clone at ~/Claude/Improving-my-Claude/o4-routing/core has no GitHub push credential (measured O14: 'could not read Username for https://github.com'), so a lock, release or lift committed there stays local. Use the Mac clone for reading and `git pull` only, and check `git status -sb` shows no 'ahead' after any Mac-side commit. Every release follows hooks/releaselock.py, which treats Composio GITHUB_* commit and reference writes as pushes: commit RELEASE-LOCK naming the session, commit the release, then commit the deletion of RELEASE-LOCK from the same session.

The hash list catches a damaged download. It does not protect against someone who controls this repository.
