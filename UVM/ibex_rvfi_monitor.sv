// Copyright lowRISC contributors.
// Licensed under the Apache License, Version 2.0, see LICENSE for details.
// SPDX-License-Identifier: Apache-2.0

class ibex_rvfi_monitor extends uvm_monitor;

  protected virtual core_ibex_rvfi_if vif;

  uvm_analysis_port#(ibex_rvfi_seq_item) item_collected_port;

  `uvm_component_utils(ibex_rvfi_monitor)
  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction : new

  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(virtual core_ibex_rvfi_if)::get(this, "", "rvfi_if", vif))
      `uvm_fatal("NOVIF", "rvfi_if not found in config_db")
    item_collected_port = new("item_collected_port", this);
  endfunction: build_phase

  virtual task run_phase(uvm_phase phase);
    ibex_rvfi_seq_item trans_collected;

    wait (vif.monitor_cb.reset === 1'b0);

    forever begin
      while(!vif.monitor_cb.valid) vif.wait_clks(1);
      trans_collected                  = ibex_rvfi_seq_item::type_id::create("trans_collected");
      trans_collected.pc               = vif.monitor_cb.pc_rdata;
      trans_collected.rd_addr          = vif.monitor_cb.rd_addr;
      trans_collected.rd_wdata         = vif.monitor_cb.rd_wdata;
      trans_collected.order            = vif.monitor_cb.order;    

      //added fields
      trans_collected.insn               = vif.monitor_cb.insn;
      trans_collected.trap               = vif.monitor_cb.trap;
      trans_collected.mem_addr           = vif.monitor_cb.mem_addr;
      trans_collected.mem_rmask          = vif.monitor_cb.mem_rmask; 
      trans_collected.mem_wmask          = vif.monitor_cb.mem_wmask;
      trans_collected.mem_rdata          = vif.monitor_cb.mem_rdata;
      trans_collected.mem_wdata          = vif.monitor_cb.mem_wdata; 


      `uvm_info(get_full_name(), $sformatf("Seen instruction:\n%s", trans_collected.sprint()),
        UVM_LOW)

      item_collected_port.write(trans_collected);

      vif.wait_clks(1);
    end
  endtask : run_phase
endclass : ibex_rvfi_monitor
