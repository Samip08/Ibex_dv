# stress_hazard_test.S -- uint32_t test_body(uint32_t a, uint32_t b)
# Heavy pipeline & RV32M stress test: deep forwarding chains, load-use into
# branches and indirect jumps (jalr), mixed-width byte/half/word store-load
# forwarding with sign/zero extension, signed/unsigned M-extension chains,
# and multi-loop control flow. Results go to a 160-byte buffer; checksum in a0.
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
    la   a7, results            # a7 = results buffer base
    li   a2, 0                  # counters / accumulators
    li   a3, 0
    li   a4, 0
    li   a5, 0

    # ---- A. Deep register forwarding & x0 discard ----
    li   t0, 0x15
    addi t1, t0, 0x2a           # dist 1 -> 0x3f (63)
    xori t2, t1, 0xff           # dist 1 -> 0xffffffc0
    andi t3, t2, 0x7f           # dist 1 -> 0x40 (64)
    slli t4, t3, 3              # dist 1 -> 0x200 (512)
    srli t5, t4, 2              # dist 1 -> 0x80 (128)
    srai t6, t2, 4              # dist 1 arithmetic right shift -> -4 (0xfffffffc)
    sw   t1, 0(a7)
    sw   t3, 4(a7)
    sw   t5, 8(a7)
    sw   t6, 12(a7)

    li   t0, 3
    li   t1, 5
    add  t2, t0, t1             # 8
    addi a2, a2, 1              # dist 2 gap
    add  t3, t2, t0             # 11
    addi a2, a2, 1
    addi a3, a3, 1              # dist 3 gap
    sub  t4, t3, t1             # 6
    addi a2, a2, 1
    addi a3, a3, 1
    addi a4, a4, 1              # dist 4 gap
    add  t5, t4, t2             # 14
    sw   t2, 16(a7)
    sw   t3, 20(a7)
    sw   t4, 24(a7)
    sw   t5, 28(a7)

    li   t0, 0xdeadbeef
    addi x0, t0, 123            # x0 write must be ignored
    xori x0, t0, -1             # another x0 write
    add  t1, x0, x0             # 0
    or   t1, t1, x0             # still 0
    sw   t1, 32(a7)

    # ---- B. Load-use hazards into ALU, store, branch & jump ----
    li   t0, 0x80000080
    sw   t0, 36(a7)
    lw   t1, 36(a7)
    addi t2, t1, 1              # immediate load-use -> 0x80000081
    sw   t2, 40(a7)

    lw   t3, 40(a7)
    beqz t3, .Lbad_branch       # load-use into branch (not taken)
    addi a2, a2, 1
    lw   t4, 32(a7)             # 0
    beqz t4, .Lok_b1            # load-use into branch (taken)
    j    .Lbad_branch
.Lok_b1:
    addi a3, a3, 1
    sw   a2, 44(a7)
    sw   a3, 48(a7)

    la   t0, results
    addi t0, t0, 36
    sw   t0, 52(a7)
    lw   t1, 52(a7)
    lw   t2, 0(t1)              # 0x80000080 via loaded pointer
    sw   x0, 52(a7)             # wipe pointer before checksum
    sw   t2, 56(a7)

    # ---- C. Chained signed/unsigned branches ----
    li   t0, -15
    li   t1, 15
    blt  t0, t1, .Lsigned_ok
    j    .Lbad_branch
.Lsigned_ok:
    bltu t0, t1, .Lbad_branch
    bgeu t0, t1, .Lunsigned_ok
    j    .Lbad_branch
.Lunsigned_ok:
    bne  t0, t1, .Lneq_ok
    j    .Lbad_branch
.Lneq_ok:
    li   t2, 1
    sw   t2, 60(a7)

    # ---- D. RV32M multiply / divide / remainder chains ----
    li   t0, -54321
    li   t1, 987
    mul  t2, t0, t1
    addi t3, t2, -7
    mulh t4, t0, t1
    mulhu t5, t0, t1
    mulhsu t6, t0, t1
    sw   t2, 64(a7)
    sw   t3, 68(a7)
    sw   t4, 72(a7)
    sw   t5, 76(a7)
    sw   t6, 80(a7)

    div  t2, t0, t1
    rem  t3, t0, t1
    divu t4, t0, t1
    remu t5, t0, t1
    add  t6, t2, t3
    sw   t2, 84(a7)
    sw   t3, 88(a7)
    sw   t4, 92(a7)
    sw   t5, 96(a7)
    sw   t6, 100(a7)

    li   t0, 1000000
    li   t1, 7
    div  t2, t0, t1
    div  t3, t2, t1
    rem  t4, t3, t1
    sw   t2, 104(a7)
    sw   t3, 108(a7)
    sw   t4, 112(a7)

    # ---- E. Mixed-width stores & loads on same word slot ----
    li   t0, 0x1234abcd
    sw   t0, 116(a7)
    sb   t0, 116(a7)
    lw   t1, 116(a7)
    lbu  t2, 116(a7)
    lb   t3, 116(a7)
    sh   t0, 120(a7)
    lhu  t4, 120(a7)
    lh   t5, 120(a7)
    sw   t1, 124(a7)
    sw   t2, 128(a7)
    sw   t3, 132(a7)
    sw   t4, 136(a7)
    sw   t5, 140(a7)

    # ---- F. Loop + load-fed indirect jump (jalr) ----
    li   t0, 6
    li   t1, 0
.Lloop:
    beqz t0, .Lloop_done
    addi t2, t0, 3
    mul  t2, t2, t1
    xori t2, t2, 0x5a
    add  t1, t1, t2
    addi t0, t0, -1
    j    .Lloop
.Lloop_done:
    sw   t1, 144(a7)

    la   t0, .Ltarget_ok
    sw   t0, 148(a7)
    lw   t1, 148(a7)
    sw   x0, 148(a7)
    jalr t2, 0(t1)
    li   t3, 0xbadbad
    sw   t3, 152(a7)

.Ltarget_ok:
    li   t3, 0x000000a5
    sw   t3, 152(a7)
    li   t4, 0x0000005a
    sw   t4, 156(a7)
    j    .Lchecksum

.Lbad_branch:
    li   a0, 0xdead0001
    jr   ra

.Lchecksum:
    li   a0, 0
    mv   t1, a7
    li   t0, 40
.Lsum_loop:
    lw   t2, 0(t1)
    add  a0, a0, t2
    slli t3, a0, 5
    srli t4, a0, 27
    or   a0, t3, t4
    addi t1, t1, 4
    addi t0, t0, -1
    bnez t0, .Lsum_loop
    jr   ra