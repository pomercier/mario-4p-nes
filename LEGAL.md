# Rights and acknowledgements

Mario 4P is an unofficial research project. Nintendo developed Super Mario Bros. and the NES. The source-only builder reproduces the verified v1.1.0 build from the verified original cartridge. Original technical illustrations depict hardware concepts and measured timing.

The distribution uses the original cartridge supplied by the player and the project's production sources. The browser decoder is accompanied by its upstream license notices. [Public repository](https://github.com/pomercier/mario-4p-nes)

Keep local game images, supplied patches, extracted graphics or audio, and emulator states outside published material. The public gameplay gallery includes previously approved Release 1 screenshots and the v1.1.0 selection and solo Toad captures. Nintendo’s game artwork remains credited to Nintendo. The V63 release contains the audited project update from the exact V62 build. Confirm permission for any externally sourced content. [Nintendo Game Content Guidelines](https://www.nintendo.co.jp/networkservice_guideline/en/index.html)

## Release 1 provenance

The maintainer confirmed removal of contributions from the historical two-player hack. The verified build uses the original cartridge and project sources, with zero imported bytes from historical patches.

The prior review identified a 173-byte span across the rope queue and address routines in the separate historical four-player patch. The production tree implements the work in [balance_rope.asm](src/balance_rope.asm) using a shared packet writer and row/nametable address calculation. It uses the project's existing slot-index adapters for row and cursor adjustments. The historical implementation is retained locally for validation. It is excluded from the production source tree.

The cumulative patch is built and decoded against the exact original cartridge. Its checksum and the checksum of the resulting ROM are in [SHA256SUMS.txt](SHA256SUMS.txt). A complete ROM is required to apply it.
