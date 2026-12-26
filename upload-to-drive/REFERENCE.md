# Upload to Drive (`rclone`) Reference

## Commands
- Upload file: `timeout <dur> rclone copyto <local> "content:<dir>/<name>" --progress`
- Upload directory: `timeout <dur> rclone copy <local-dir> "content:<dir>" --progress`
- List: `rclone lsf content: --dirs-only` or `rclone lsl content: --max-depth 3`
- Verify: `rclone check <local-dir> "content:<dir>" --one-way` (compares Drive MD5) or compare `rclone lsl` vs `ls -l`
- Share link (public-by-link): `rclone link "content:<path>"`

## Local video layout (`~/Videos/editing/<project>/`)
- `source/`: downloaded originals — delete only after Drive MD5 matches.
- `work/`: rebuildable intermediates — delete once work is done.
- `exports/`: finished outputs — delete only after uploaded and verified.
- `tools/`: helper scripts — keep.

Note: `~/Videos/insta`, `~/Videos/Insta-reels`, and `~/Videos/upwork-profile-edit` are symlinks; measure with `du -sh -L`.
Shared client_id retirement doc: https://rclone.org/drive/#making-your-own-client-id
