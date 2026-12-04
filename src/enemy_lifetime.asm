; Normal enemy updates call this after movement with native PRG mapped.
; The native camera's right edge is the left edge plus 255. An actor in
; that visible interval satisfies both retirement tests for every margin.
; $AD0E immediately consumes X and reloads A from the score entry. The
; old margin scratch is local to the offscreen path and is dead on return.
.org $CF26
RetainVisibleEnemy:
    LDA $8D,X
    SEC
    SBC $071C
    LDA $71,X
    SBC $071A
    BNE NativeEnemyLifetime
    RTS
NativeEnemyLifetime:
    JMP $D79E
