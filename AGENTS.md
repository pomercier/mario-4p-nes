# Permanent release instructions

## Original-ROM cumulative patches

Every verified public game release must target the exact original, unmodified Super Mario Bros. ROM (`smb.nes`) as its primary patch input. Users must not need an earlier Mario 4P build or a chain of update patches.

- Generate a fresh cumulative `mario-4p-nes-vNN.xdelta` directly from the original ROM and the verified target build.
- Record the original ROM revision, header format, file size, SHA-256, patch SHA-256 and expected output SHA-256.
- Decode the patch in a clean directory and compare its output byte-for-byte with the verified target.
- Publish the cumulative Xdelta and checksums as GitHub Release assets once redistribution permissions have been established, then download and verify the published asset again.
- Do not substitute an incremental patch as the primary installation method. An incremental patch may be offered separately and must be clearly labeled.
- If third-party redistribution terms remain unresolved, retain the verified cumulative patch locally, report the specific blocker, and prioritize resolving it. Do not claim that the cumulative patch is publicly available until the release asset is actually published.
- Never upload complete ROMs or proprietary inputs. Preserve historical releases.

The public repository and release notes remain in English. Local development and hardware validation follow the project's existing requirements.
