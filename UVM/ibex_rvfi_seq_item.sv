// Copyright lowRISC contributors.
// Licensed under the Apache License, Version 2.0, see LICENSE for details.
// SPDX-License-Identifier: Apache-2.0

class ibex_rvfi_seq_item extends uvm_sequence_item;
  bit        trap;
  bit [31:0] pc;
  bit [4:0]  rd_addr;
  bit [31:0] rd_wdata;
  bit [63:0] order;
  bit [31:0] insn;
  bit [31:0] mem_addr;
  bit [3:0]  mem_rmask;
  bit [3:0]  mem_wmask;
  bit [31:0] mem_rdata;
  bit [31:0] mem_wdata;

  `uvm_object_utils_begin(ibex_rvfi_seq_item)
    `uvm_field_int (trap, UVM_DEFAULT)
    `uvm_field_int (pc, UVM_DEFAULT)
    `uvm_field_int (rd_addr, UVM_DEFAULT)
    `uvm_field_int (rd_wdata, UVM_DEFAULT)
    `uvm_field_int (order, UVM_DEFAULT)
    `uvm_field_int (insn, UVM_DEFAULT)
    `uvm_field_int (mem_addr, UVM_DEFAULT)
    `uvm_field_int (mem_rmask, UVM_DEFAULT)   
    `uvm_field_int (mem_wmask, UVM_DEFAULT)
    `uvm_field_int (mem_rdata, UVM_DEFAULT)
    `uvm_field_int (mem_wdata, UVM_DEFAULT) 
  `uvm_object_utils_end

  function new(string name = "ibex_rvfi_seq_item");
    super.new(name);
  endfunction : new
endclass : ibex_rvfi_seq_item
