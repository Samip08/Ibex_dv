# hazard_test.S -- uint32_t test_body(uint32_t a, uint32_t b)
# Pipeline-hazard test: back-to-back dependencies at distance 1-4, load-use,
# branches right after loads/ALU ops, multi-cycle MUL/DIV followed by dependent
# instructions, store-then-load to the same address, and a jump whose target
# comes straight from a load. Results go to a buffer; a checksum is returned in a0.
# Rules: only caller-saved regs (t0-t6, a0-a7), ra/sp/gp/tp untouched, no CSR reads,
# no misaligned accesses, no compressed instructions, no address-dependent values
# left in the buffer (so the checksum never changes if the code moves).

.option norvc

.section .data
.align 4
results:
    .space 160

.section .text
.globl test_body

test_body:
    la   a7, results            # a7 = results buffer base (reserved)
    li   a2, 0                  # filler counters
    li   a3, 0
    li   a4, 0
    li   a5, 0

    # ---- A. register dependencies at distance 1, 2, 3, 4 ----
    li   t0, 7
    addi t1, t0, 1              # distance 1 -> 8
    sw   t1, 0(a7)
    li   t2, 9
    addi a2, a2, 1              # filler
    addi t3, t2, 1              # distance 2 -> 10
    sw   t3, 4(a7)
    li   t4, 11
    addi a2, a2, 1
    addi a3, a3, 1
    addi t5, t4, 1              # distance 3 -> 12
    sw   t5, 8(a7)
    li   t6, 13
    addi a2, a2, 1
    addi a3, a3, 1
    addi a4, a4, 1
    addi t0, t6, 1              # distance 4 -> 14
    sw   t0, 12(a7)
    sw   a2, 16(a7)             # 3
    sw   a3, 20(a7)             # 2
    sw   a4, 24(a7)             # 1
    li   t0, 1                  # a chain where every instruction needs the previous result
    add  t0, t0, t0
    add  t0, t0, t0
    add  t0, t0, t0
    add  t0, t0, t0
    add  t0, t0, t0
    sw   t0, 28(a7)             # 32
    li   t0, 5
    addi x0, t0, 100            # write to x0 must be discarded
    add  t1, x0, t0             # reads x0 as 0 -> 5
    sw   t1, 32(a7)

    # ---- B. load-use hazards ----
    li   t0, 41
    sw   t0, 36(a7)
    lw   t1, 36(a7)
    addi t2, t1, 1              # use the loaded value immediately -> 42
    sw   t2, 40(a7)
    li   t3, 50
    sw   t3, 44(a7)
    lw   t4, 44(a7)
    addi a2, a2, 1              # one instruction between load and use
    add  t5, t4, t4             # -> 100
    sw   t5, 48(a7)
    lw   t6, 44(a7)
    sw   t6, 52(a7)             # loaded value used as store data immediately -> 50
    la   t0, results
    addi t0, t0, 52             # address of the slot holding 50
    sw   t0, 56(a7)
    lw   t1, 56(a7)             # load a pointer...
    lw   t2, 0(t1)              # ...and use it as an address immediately
    sw   x0, 56(a7)             # clear the address-dependent slot
    sw   t2, 60(a7)             # 50

    # ---- C. branches right after a load / an ALU op ----
    lw   t0, 36(a7)             # 41
    bnez t0, .Lc1               # branch on a value loaded one instruction earlier (taken)
    ori  a5, a5, 1              # skipped
.Lc1:
    li   t2, 4
    addi t2, t2, -4
    beqz t2, .Lc2               # branch on a just-computed value (taken)
    ori  a5, a5, 2              # skipped
.Lc2:
    sw   a5, 64(a7)             # 0: both skipped paths stayed skipped
    li   a6, 0
    li   t0, 1
    li   t1, 2
    blt  t0, t1, .Ld1           # taken
    ori  a6, a6, 16             # skipped
.Ld1:
    ori  a6, a6, 1              # executed
    bge  t0, t1, .Ld2           # not taken
    bne  t0, t1, .Ld3           # taken, directly after a not-taken branch
    ori  a6, a6, 2              # skipped
.Ld2:
    ori  a6, a6, 4              # skipped
.Ld3:
    ori  a6, a6, 8              # executed
    sw   a6, 68(a7)             # 1|8 = 9

    # ---- D. multi-cycle MUL/DIV followed by dependent instructions ----
    li   t0, 123456
    li   t1, 789
    mul  t2, t0, t1
    addi t3, t2, 1              # consumer right after mul
    sw   t3, 72(a7)
    div  t4, t0, t1
    add  t5, t4, t4             # consumer right after div
    sw   t5, 76(a7)
    rem  t6, t0, t1
    mulh a2, t0, t1             # back-to-back independent multi-cycle ops
    mul  a3, t6, t6
    sw   t6, 80(a7)
    sw   a2, 84(a7)
    sw   a3, 88(a7)
    div  t2, t0, t1             # divide feeding a dependent divide
    div  t3, t2, t1
    sw   t3, 92(a7)

    # ---- E. store then load of the same address, mixed sizes ----
    li   t0, 0x11223344
    sw   t0, 96(a7)
    lw   t1, 96(a7)             # load straight after the store
    sb   t0, 100(a7)
    lw   t2, 100(a7)            # word load after a byte store
    sh   t0, 104(a7)
    lhu  t3, 104(a7)            # half load after a half store
    sw   t1, 108(a7)
    sw   t2, 112(a7)
    sw   t3, 116(a7)

    # ---- F. data-dependent loop, and a jump whose target comes from a load ----
    li   t0, 0xF0F0F0F1
    li   t1, 0
.Lpop:
    beqz t0, .Lpopdone
    andi t2, t0, 1
    add  t1, t1, t2
    srli t0, t0, 1
    j    .Lpop
.Lpopdone:
    sw   t1, 120(a7)            # popcount = 17
    la   t0, .Ljt
    sw   t0, 124(a7)
    lw   t1, 124(a7)
    jalr t2, 0(t1)              # target comes from the load just above
    li   t3, 1                  # skipped
.Ljt:
    li   t3, 0x77
    sw   t3, 128(a7)            # 0x77 proves the jump landed correctly
    sw   x0, 124(a7)            # clear the address-dependent slot

    # ---- G. checksum of the whole buffer ----
    li   a0, 0
    mv   t1, a7
    li   t0, 40                 # 160 bytes = 40 words
.Lsum:
    lw   t2, 0(t1)
    add  a0, a0, t2
    slli t3, a0, 1
    srli t4, a0, 31
    or   a0, t3, t4             # rotate left by 1
    addi t1, t1, 4
    addi t0, t0, -1
    bnez t0, .Lsum
    jr   ra