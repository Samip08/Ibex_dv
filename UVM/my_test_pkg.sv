package my_test_pkg;

  import uvm_pkg::*;
  `include "uvm_macros.svh"
  `include "ibex_response_driver.sv"

  class ibex_first_test extends uvm_test;

    `uvm_component_utils(ibex_first_test)

    ibex_response_driver drv;

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction : new

    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      drv = ibex_response_driver::type_id::create("drv", this);
    endfunction : build_phase

    virtual task run_phase(uvm_phase phase);
      phase.raise_objection(this);
      fork
        begin
          wait (drv.done);
          `uvm_info("TEST", "program finished", UVM_LOW)
        end
        begin
          #1ms;
          `uvm_error("TEST", "timeout: no halt write seen")
        end
      join_any
      disable fork;
      phase.drop_objection(this);
    endtask : run_phase

  endclass : ibex_first_test

endpackage : my_test_pkg
