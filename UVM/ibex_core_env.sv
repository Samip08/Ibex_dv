// Copyright lowRISC contributors.
// Licensed under the Apache License, Version 2.0, see LICENSE for details.
// SPDX-License-Identifier: Apache-2.0

// ---------------------------------------------
// ibex processor core environment class
// ---------------------------------------------

class core_ibex_env extends uvm_env;

   ibex_response_driver   response_driver;
   ibex_rvfi_monitor      rvfi_monitor;

  `uvm_component_utils(core_ibex_env)

  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction // `uvm_component_new doesnt exist here

  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    // no check for the config_db here to setup anything cuz basic test doesnt have config_db
    response_driver = ibex_response_driver::type_id::create("response_driver", this);
    rvfi_monitor = ibex_rvfi_monitor::type_id::create("rvfi_monitor", this);
  endfunction : build_phase

endclass : core_ibex_env

