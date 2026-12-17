# format.S -- Minimal RISC-V assembly format based on test_body

.option norvc               # Disable 16-bit compressed instructions

.section .data              # Data section for buffers/variables
.align 4                    # Align to 2^4 = 16 bytes
results:
    .space 256              # Reserve 256 bytes (64 words)

.section .text              # Code section for instructions
.globl test_body            # Export symbol for external callers

test_body:
    la   a7, results        # Load address of buffer into a7

    # seed 1963131537   len 200   ext 0.3
    li   x5, 0x00000000
    li   x6, 0x2558e1f7
    li   x7, 0xa308bca7
    li   x8, 0xffffffff
    li   x9, 0x0122e38b
    li   x10, 0xa9aa0101
    li   x11, 0x00000001
    li   x12, 0xc827a0ca
    li   x13, 0x404bdfbd
    li   x14, 0xcebcb4ad
    li   x15, 0x5e273445
    li   x16, 0xb60c5797
    li   x18, 0x8672e03d
    li   x19, 0x435f7c47
    li   x20, 0xb1fc01de
    li   x21, 0xc6a5e5d6
    li   x22, 0x4cad98c2
    li   x23, 0x00000001
    li   x24, 0x2f39a80c
    li   x25, 0x12a5dd9c
    li   x26, 0xa948efe0
    li   x27, 0x2e06232d
    li   x28, 0xcf21cfdd
    li   x29, 0x83cab7bc
    li   x30, 0x9e76258f
    li   x31, 0x0b442c8e
    xor  x30, x7, x13
    slt  x25, x13, x18
    sll  x25, x6, x29
    sub  x5, x19, x0
    and  x25, x23, x0
    or   x16, x29, x15
    sll  x25, x8, x20
    srl  x30, x12, x16
    sltu x21, x0, x12
    sub  x21, x27, x13
    and  x23, x24, x5
    or   x22, x6, x14
    sltu x13, x12, x14
    and  x23, x30, x18
    and  x26, x10, x14
    add  x6, x20, x22
    or   x16, x16, x26
    slt  x14, x0, x14
    sub  x12, x10, x20
    sltu x31, x12, x30
    sltu x27, x29, x6
    xor  x28, x5, x13
    add  x12, x31, x25
    sll  x15, x31, x5
    add  x28, x23, x30
    add  x19, x10, x29
    srl  x18, x23, x29
    add  x25, x14, x9
    add  x30, x24, x29
    sra  x10, x12, x23
    sll  x31, x24, x9
    srl  x16, x13, x30
    sll  x31, x6, x16
    or   x29, x8, x10
    sll  x19, x22, x15
    srl  x22, x21, x14
    slt  x11, x20, x14
    or   x11, x16, x25
    slt  x25, x28, x26
    sll  x22, x7, x18
    slt  x6, x20, x23
    xor  x23, x18, x0
    sra  x10, x30, x12
    sub  x28, x26, x6
    sll  x22, x12, x29
    or   x19, x24, x14
    xor  x31, x28, x10
    sra  x12, x12, x20
    sltu x11, x30, x30
    sra  x14, x26, x24
    sltu x6, x27, x29
    xor  x22, x31, x6
    xor  x6, x24, x0
    xor  x12, x30, x14
    srl  x26, x31, x24
    and  x27, x0, x21
    add  x13, x7, x5
    xor  x24, x15, x10
    or   x26, x24, x18
    sltu x11, x27, x16
    or   x23, x31, x27
    and  x24, x18, x10
    slt  x27, x23, x28
    xor  x8, x26, x12
    sub  x9, x26, x15
    slt  x15, x30, x7
    sra  x18, x29, x7
    and  x7, x5, x19
    and  x10, x19, x12
    sub  x9, x30, x31
    and  x31, x10, x13
    add  x25, x13, x23
    srl  x31, x23, x22
    add  x28, x30, x10
    sub  x23, x9, x30
    sll  x26, x10, x15
    and  x7, x13, x7
    and  x26, x11, x19
    sra  x20, x28, x26
    and  x21, x14, x20
    sltu x22, x7, x22
    xor  x27, x28, x0
    slt  x29, x13, x31
    sra  x29, x16, x11
    and  x8, x23, x12
    sll  x14, x14, x18
    srl  x27, x24, x12
    or   x15, x26, x24
    slt  x12, x15, x19
    and  x18, x24, x22
    slt  x27, x15, x6
    or   x21, x24, x14
    xor  x27, x15, x21
    sll  x8, x10, x7
    sub  x25, x10, x11
    sll  x24, x0, x31
    or   x20, x22, x0
    sra  x24, x22, x7
    or   x20, x5, x13
    srl  x5, x16, x21
    sll  x11, x27, x24
    slt  x21, x16, x29
    add  x11, x28, x11
    and  x29, x10, x22
    xor  x29, x29, x19
    slt  x6, x9, x19
    sub  x12, x28, x7
    slt  x8, x18, x19
    xor  x26, x20, x16
    sub  x10, x19, x11
    sltu x18, x27, x0
    slt  x21, x14, x18
    xor  x23, x22, x6
    add  x27, x31, x5
    sltu x6, x25, x12
    xor  x21, x31, x21
    sll  x9, x29, x15
    and  x28, x9, x11
    xor  x7, x9, x21
    add  x28, x8, x15
    xor  x22, x12, x16
    add  x16, x19, x10
    sra  x14, x15, x28
    and  x29, x31, x18
    xor  x31, x28, x31
    xor  x15, x19, x16
    slt  x12, x30, x31
    sll  x24, x26, x29
    sltu x8, x27, x30
    sltu x28, x11, x14
    sub  x24, x11, x0
    sll  x20, x28, x5
    sll  x26, x27, x28
    sra  x16, x11, x13
    slt  x25, x28, x16
    sll  x20, x8, x18
    sltu x19, x26, x9
    sll  x27, x22, x10
    add  x30, x20, x30
    xor  x8, x23, x11
    and  x7, x11, x12
    srl  x27, x19, x23
    xor  x12, x0, x15
    srl  x25, x9, x19
    srl  x27, x5, x0
    xor  x24, x14, x11
    srl  x10, x23, x12
    slt  x12, x11, x25
    or   x11, x11, x11
    or   x27, x28, x12
    sll  x12, x6, x14
    sra  x7, x27, x0
    sub  x21, x15, x15
    sll  x13, x14, x18
    add  x24, x13, x12
    srl  x10, x10, x9
    and  x27, x26, x15
    sll  x9, x7, x0
    sra  x21, x26, x7
    add  x27, x28, x0
    sra  x24, x19, x20
    sra  x31, x9, x31
    sra  x27, x25, x15
    slt  x31, x28, x27
    srl  x9, x7, x13
    sra  x10, x28, x23
    add  x24, x15, x28
    xor  x29, x14, x7
    sra  x29, x0, x9
    xor  x30, x7, x8
    sub  x14, x6, x23
    sub  x30, x16, x20
    slt  x31, x8, x28
    sub  x7, x26, x0
    srl  x14, x20, x18
    srl  x22, x16, x5
    or   x10, x21, x0
    sra  x29, x18, x13
    and  x16, x31, x6
    sra  x31, x16, x12
    or   x7, x15, x18
    sra  x28, x27, x9
    slt  x22, x9, x7
    sra  x9, x0, x25
    add  x19, x24, x22
    sub  x13, x18, x20
    sltu x16, x7, x12
    sub  x26, x26, x0
    add  x13, x18, x14
    and  x13, x14, x0
    xor  x30, x20, x29
    sub  x25, x15, x10
    or   x26, x23, x23
    sll  x30, x22, x12
    add  x28, x28, x31
    sra  x21, x7, x24
    xor  x22, x22, x16
    add  x13, x5, x20
    sra  x10, x29, x26
    xor  x12, x9, x26

    jr   ra                 # Return to caller (value in a0)