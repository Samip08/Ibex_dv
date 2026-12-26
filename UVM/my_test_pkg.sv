package my_test_pkg;

  import uvm_pkg::*;
  `include "uvm_macros.svh"
  `include "ibex_response_driver.sv"
  `include "ibex_rvfi_seq_item.sv"
  `include "ibex_rvfi_monitor.sv"
  `include "ibex_core_env.sv"

  class ibex_first_test extends uvm_test;

    `uvm_component_utils(ibex_first_test)

    core_ibex_env env;

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction : new

    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      env = core_ibex_env::type_id::create("env", this);
    endfunction : build_phase

    virtual task run_phase(uvm_phase phase);
      phase.raise_objection(this);
      fork
        begin
          wait (env.response_driver.done);
          `uvm_info("TEST", "program finished", UVM_LOW)
        end
        begin
          #1ms;
          `uvm_error("TEST", "timeout: no halt write seen")
        end
      join_any
      disable fork;
      #100ns;   // let the last instructions reach the monitor
      phase.drop_objection(this);
    endtask : run_phase

  endclass : ibex_first_test

endpackage : my_test_pkg