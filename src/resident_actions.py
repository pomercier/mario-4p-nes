"""Install physical previous-action access at audited native call sites."""

def install(patch):
    reader = bytes.fromhex(
        "48 ad 7a 62 f0 05 68 3d 8a 01 60 68 3d 51 01 60"
    )
    # This remnant of the native firebar sampler is unreachable from the
    # fused emitter. Both movement callers run with the native bank mapped.
    old_reader = bytes.fromhex("18 69 07 c9 27 90 1a b0 36 a5 07 38 f5 c3 38 e9")
    patch(6, 0xCF0F, old_reader, reader)
    for address in (0xB25D, 0xB372):
        patch(5, address, bytes.fromhex("3d 51 01"), bytes.fromhex("20 0f cf"))
    # AD70 returns A=0, X=FF, N=1, Z=0, and the old C/V/Y. Copy the fallback
    # outputs to their owners and recreate its A/N/Z without changing C/V/Y.
    tail = bytes.fromhex("ad 51 01 8d 8a 01 ad 52 01 8d 8b 01 68 8d 52 01 "
                         "68 8d 51 01 a9 00 a2 ff 60")
    patch(1, 0xCD5D, b"\xff" * len(tail), tail)
