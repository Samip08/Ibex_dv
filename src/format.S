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

    # ... body / logic here ...

    jr   ra                 # Return to caller (value in a0)