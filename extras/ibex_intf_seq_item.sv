// Copyright lowRISC contributors.
// Licensed under the Apache License, Version 2.0, see LICENSE for details.
// SPDX-License-Identifier: Apache-2.0

//------------------------------------------------------------------------------
// CLASS: ibex_intf_seq_item
//------------------------------------------------------------------------------

class ibex_intf_seq_item extends uvm_sequence_item;

  rand bit [31:0]     addr;
  rand bit [31:0]     data;
  bit [3:0]                gnt_delay=4'h0;
  bit [3:0]                req_delay=4'h0;
  bit [5:0]                rvalid_delay=6'h0;

    `uvm_object_utils_begin(ibex_intf_seq_item)
    `uvm_field_int      (addr,                       UVM_DEFAULT)
    `uvm_field_int      (data,                       UVM_DEFAULT)
    `uvm_field_int      (gnt_delay,                  UVM_DEFAULT)
    `uvm_field_int      (rvalid_delay,               UVM_DEFAULT)
  `uvm_object_utils_end

  function new(string name = "ibex_intf_seq_item");
    super.new(name);
  endfunction
endclass : ibex_intf_seq_item