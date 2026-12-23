* import argparse, random, re, shutil, sys ; argparse parses command line flags and suboptions, like --seed , --restore. random gives random.Random(seed) and rng.choice(...), choses one out of given list. re library is regular alignment used to understand .v and .sv files, understanding alignments, removing comments and end/begin blocks closing and keeping. shutil used to restore the rtl files once you hit the inject_bugs --restore. sys is used for sys.exit incase of FATAL events, its also used for invoking child processes inside py

* from pathlib import Path, used for reading writing files to a path, check if file exists at given path, cannot however refer to export path, for that os.environment is needed.

* POOL = ["ibex_alu.sv", "ibex_multdiv_fast.sv", "ibex_load_store_unit.sv", "ibex_decoder.sv",
        "ibex_compressed_decoder.sv", "ibex_controller.sv", "ibex_ex_block.sv", "ibex_id_stage.sv","ibex_if_stage.sv", "ibex_cs_registers.sv", "ibex_wb_stage.sv", "ibex_prefetch_buffer.sv","ibex_fetch_fifo.sv", "ibex_core.sv"]
has total list of all the rtl files this code can inject bugs into, basically its master control.
