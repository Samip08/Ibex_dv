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

    # seed 1308020743   len 200   ext 0.3
    li   x5, 0x80000000
    li   x6, 0x7fffffff
    li   x7, 0x80000000
    li   x8, 0x799fcf39
    li   x9, 0xf272abef
    li   x10, 0xffffffff
    li   x11, 0xf2ec5d6c
    li   x12, 0x45050676
    li   x13, 0xaf04b99c
    li   x14, 0xcd2cb65d
    li   x15, 0x86db093c
    li   x16, 0x7364c08c
    li   x18, 0xf42b21da
    li   x19, 0xc10a6d99
    li   x20, 0x7fffffff
    li   x21, 0x72bc34c5
    li   x22, 0xe164a8b8
    li   x23, 0x63be8fd1
    li   x24, 0x7fffffff
    li   x25, 0x00000001
    li   x26, 0xc7e2a939
    li   x27, 0x713b95e6
    li   x28, 0xcf70f639
    li   x29, 0x1233d1e8
    li   x30, 0x5a7b9623
    li   x31, 0
    sub  x18, x29, x15
    bne  x24, x19, .Lbr1
    beq  x19, x30, .Lbr2
    slt  x26, x25, x19
    sltu x5, x28, x16
    bgeu x25, x26, .Lbr5
    and  x12, x15, x27
    bgeu x10, x14, .Lbr7
    sub  x16, x29, x14
    bltu x14, x27, .Lbr9
    sub  x13, x16, x19
    bltu x18, x14, .Lbr11
    slt  x19, x26, x14
    slt  x25, x18, x8
    slt  x15, x15, x25
    li   x31, 8
.Lloop15:
    bltu x19, x27, .Lbr15
    bne  x10, x6, .Lbr16
    addi x31, x31, -1
    bgtz x31, .Lloop15
    srl  x21, x14, x11
    bltu x6, x16, .Lbr18
    blt  x27, x29, .Lbr19
    srl  x19, x29, x19
    bge  x19, x0, .Lbr21
    beq  x0, x7, .Lbr22
    add  x19, x7, x19
    or   x5, x19, x18
    sltu x13, x20, x9
    xor  x27, x27, x0
    bne  x0, x15, .Lbr27
    add  x5, x13, x27
    bge  x10, x7, .Lbr29
    slt  x21, x23, x12
    slt  x27, x13, x6
    sltu x5, x8, x7
    srl  x13, x7, x8
    or   x5, x13, x20
    add  x15, x26, x6
    add  x15, x25, x7
    sltu x14, x10, x14
    slt  x14, x6, x6
    slt  x12, x7, x28
    bgeu x18, x21, .Lbr40
    beq  x20, x24, .Lbr41
    xor  x6, x20, x23
.Lbr2:
    sltu x24, x6, x7
.Lbr18:
    li   x31, 5
.Lloop44:
    or   x19, x21, x9
    sra  x28, x29, x21
    sltu x28, x29, x14
    sll  x23, x6, x28
    add  x29, x15, x6
    sltu x28, x22, x12
.Lbr27:
    slt  x22, x8, x15
    and  x24, x12, x22
    addi x31, x31, -1
    bgtz x31, .Lloop44
.Lbr7:
.Lbr40:
    slt  x27, x9, x5
    bgeu x22, x11, .Lbr53
    slt  x5, x28, x14
    li   x31, 6
.Lloop55:
    bge  x0, x25, .Lbr55
    sra  x27, x8, x20
.Lbr5:
    sub  x28, x16, x30
    sltu x15, x14, x8
    xor  x14, x29, x18
.Lbr55:
    add  x28, x25, x30
    addi x31, x31, -1
    bgtz x31, .Lloop55
.Lbr21:
    sub  x25, x13, x16
    bgeu x15, x30, .Lbr62
.Lbr53:
    sub  x16, x12, x13
.Lbr29:
    sltu x29, x26, x12
.Lbr16:
    or   x28, x20, x7
    sub  x7, x5, x22
    or   x27, x25, x0
    sltu x25, x11, x24
    bne  x21, x25, .Lbr69
    sub  x12, x14, x18
.Lbr11:
    bltu x11, x7, .Lbr71
    slt  x8, x25, x9
.Lbr1:
    add  x26, x24, x7
    and  x6, x20, x16
    bne  x23, x21, .Lbr75
    add  x18, x7, x11
    sub  x18, x7, x19
    bltu x27, x5, .Lbr78
    add  x26, x7, x28
    and  x25, x11, x22
    beq  x8, x11, .Lbr81
    sltu x19, x11, x18
    or   x20, x13, x24
    bgeu x18, x28, .Lbr84
    bge  x11, x24, .Lbr85
    bne  x14, x16, .Lbr86
    bne  x25, x16, .Lbr87
    sltu x23, x29, x16
.Lbr86:
    bgeu x14, x21, .Lbr89
    sub  x13, x30, x6
    add  x5, x23, x11
    bgeu x11, x11, .Lbr92
    srl  x28, x21, x28
    sll  x20, x13, x19
.Lbr78:
    bgeu x22, x25, .Lbr95
    sub  x26, x20, x23
.Lbr62:
    sra  x11, x5, x16
.Lbr22:
    slt  x23, x7, x10
    bne  x15, x14, .Lbr99
    bge  x9, x22, .Lbr100
    and  x15, x30, x30
.Lbr19:
    or   x7, x21, x19
.Lbr84:
    sltu x5, x22, x29
    or   x21, x19, x24
    bne  x30, x8, .Lbr105
    or   x16, x9, x10
    bge  x6, x13, .Lbr107
    sra  x23, x13, x11
    add  x21, x7, x7
.Lbr100:
    sltu x6, x7, x8
.Lbr75:
    and  x12, x18, x23
    li   x31, 5
.Lloop112:
    sub  x9, x0, x7
    blt  x6, x20, .Lbr113
    addi x31, x31, -1
    bgtz x31, .Lloop112
.Lbr15:
.Lbr81:
    bge  x0, x15, .Lbr114
.Lbr89:
    srl  x14, x0, x10
.Lbr85:
.Lbr105:
    blt  x11, x5, .Lbr116
.Lbr69:
    sltu x15, x30, x15
    bgeu x28, x27, .Lbr118
    and  x19, x22, x6
.Lbr92:
.Lbr113:
    or   x11, x20, x26
    sll  x23, x20, x14
    sub  x18, x30, x14
.Lbr116:
    sll  x22, x11, x24
    sub  x22, x23, x29
.Lbr114:
    sub  x30, x6, x27
    bge  x5, x21, .Lbr126
.Lbr87:
    or   x25, x24, x7
    sub  x8, x14, x11
    sltu x27, x27, x10
.Lbr107:
    sub  x27, x13, x10
    bge  x15, x18, .Lbr131
.Lbr9:
    slt  x13, x28, x16
    bne  x13, x25, .Lbr133
    li   x31, 8
.Lloop134:
    xor  x30, x24, x23
.Lbr41:
    sll  x16, x30, x19
    addi x31, x31, -1
    bgtz x31, .Lloop134
    sub  x14, x12, x9
.Lbr95:
    slt  x27, x15, x15
    sltu x25, x22, x15
    sltu x10, x8, x24
    sra  x13, x30, x11
    srl  x9, x29, x0
.Lbr99:
    bne  x6, x18, .Lbr142
.Lbr71:
    blt  x16, x12, .Lbr143
    sltu x11, x7, x13
    xor  x11, x13, x7
    li   x31, 2
.Lloop146:
    sra  x26, x24, x29
.Lbr118:
    and  x9, x7, x5
    xor  x30, x8, x13
    beq  x5, x11, .Lbr149
    addi x31, x31, -1
    bgtz x31, .Lloop146
.Lbr142:
    bgeu x30, x29, .Lbr150
    srl  x27, x25, x30
    sub  x23, x29, x23
.Lbr131:
    bge  x19, x11, .Lbr153
    bltu x16, x22, .Lbr154
    slt  x26, x20, x29
    sra  x10, x30, x22
    sltu x5, x19, x15
    and  x27, x19, x0
    xor  x15, x12, x14
    bltu x30, x28, .Lbr160
    or   x18, x15, x29
    slt  x15, x15, x21
    srl  x5, x25, x27
    sltu x12, x22, x6
    xor  x22, x12, x11
    sub  x21, x21, x25
    xor  x29, x19, x16
    bge  x19, x25, .Lbr168
.Lbr149:
    li   x31, 4
.Lloop169:
    sra  x26, x28, x24
    bne  x22, x6, .Lbr170
    sltu x10, x28, x18
    bgeu x9, x11, .Lbr172
    xor  x10, x10, x14
    sra  x29, x30, x12
    sltu x28, x12, x24
    addi x31, x31, -1
    bgtz x31, .Lloop169
    sub  x6, x14, x7
    sub  x21, x15, x11
    sltu x22, x15, x6
    slt  x10, x22, x13
    sra  x20, x21, x9
    slt  x13, x10, x11
.Lbr133:
    slt  x7, x18, x21
    slt  x20, x19, x28
    xor  x14, x28, x23
    bgeu x6, x14, .Lbr185
    li   x31, 3
.Lloop186:
    slt  x18, x27, x7
    sub  x15, x30, x14
    addi x31, x31, -1
    bgtz x31, .Lloop186
    sltu x12, x27, x23
.Lbr143:
    srl  x7, x13, x7
.Lbr126:
    bltu x9, x18, .Lbr190
    sltu x7, x6, x28
    sltu x27, x21, x27
    add  x29, x16, x29
    li   x31, 4
.Lloop194:
    bgeu x8, x20, .Lbr194
    sub  x16, x29, x19
    bge  x11, x23, .Lbr196
.Lbr150:
    add  x23, x28, x30
    addi x31, x31, -1
    bgtz x31, .Lloop194
    beq  x7, x20, .Lbr198
    li   x31, 6
.Lloop199:
    bltu x23, x12, .Lbr199
    addi x31, x31, -1
    bgtz x31, .Lloop199
.Lbr153:
.Lbr154:
.Lbr160:
.Lbr168:
.Lbr170:
.Lbr172:
.Lbr185:
.Lbr190:
.Lbr194:
.Lbr196:
.Lbr198:
.Lbr199:

    jr   ra                 # Return to caller (value in a0)