* `include "uvm_macros.svh"
provides preprocessed macros like uvm_component_utils, uvm_object_utils.

* import uvm_pkg::* allows constructor, as well as configuration using uvm_config_db

* import my_test_pkg::*;
allows you to use all the classes and objects defined inside my_test_pkg

* made internal clk to power whole test, and reset to start Test executable from start, starts with reset=1, then drops.

* ibex_mem_intf instr_mem_vif (.clk(clk));
we need to extend clk to the interfaces as they contain clocking blocks which handle delays, alongside other helping functions like wait_cycles()

* assign instr_mem_vif.we    = 1'b0;
  assign instr_mem_vif.be    = '0;
  assign instr_mem_vif.wdata = '0;
we tie the instr's write ports to 0 because it never needs access to write, its used for request, grant , rvalid, rdata, addr.we tie all the writing related ports(used by data) to 0.

*   ibex_top_tracing #(...)
instantiating the ibex module according to the specs of the maxperf model(genuinely dont touch anything here , we take what we want and leave the rest)

* assign rvfi_vif.reset     = ~rst_n;....
you cannot have a seperate file defining this and instantiating it because its not just a connect or a port of uvm, you can tap it and take values rather its something inside ibex itself, so you need to deal with it via the top tb.

* uvm_config_db#(virtual ibex_mem_intf)::set(null, "*", "instr_vif", instr_mem_vif);
publishes the handle of the interface to the config_db, so we can do get and get the vif.