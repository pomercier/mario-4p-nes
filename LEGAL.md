# Rights and acknowledgements

Mario 4P is an unofficial project independent of Nintendo. Nintendo created Super Mario Bros. and the NES. The title-card illustration was created for this project. Players supply their own compatible original ROM.

The maintainer confirmed that contributions from the historical two-player patch were removed. The verified source build uses the player's original cartridge and project sources with zero imported bytes from historical patches.

A distinct historical four-player patch remains under review. Its decoded image is identified by SHA-256 `1ada695f6725d6b24a223283edff848035b103e56a3c594035da4b0e635f1014`. The recorded 173-byte PRG span `0xD59A–0xD646` matches its output and the current build. The span is assembled across `QueueBalanceRope` and `PrepareBalanceRopeAddress` in `src/mapper_platform.asm`. Nine positions differ from the historical two-player image. The four-player patch header supplies a filename. Its authorship and redistribution terms remain unverified.

The engine source package and cumulative patch are pending confirmation of rights in that separate four-player material. The public repository provides the independently authored build entry point, distribution tooling, and browser UI. The browser decoder's third-party licenses are documented alongside it. [Decoder notices](docs/vendor/rom-patcher/README.md)

[Back to Mario 4P](README.md)
