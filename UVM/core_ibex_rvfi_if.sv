// Copyright lowRISC contributors.
// Licensed under the Apache License, Version 2.0, see LICENSE for details.
// SPDX-License-Identifier: Apache-2.0

// Interface to probe Ibex RVFI interface, monitors value from rvfi
interface core_ibex_rvfi_if(input logic clk);
  logic        reset;
  logic        valid;
  logic [63:0] order;
  logic [31:0] pc_rdata;
  logic [31:0] insn;
  logic        trap;
  logic [4:0]  rd_addr;
  logic [31:0] rd_wdata;
  logic [31:0] mem_addr;
  logic [3:0]  mem_rmask;
  logic [3:0]  mem_wmask;
  logic [31:0] mem_rdata;
  logic [31:0] mem_wdata;

  clocking monitor_cb @(posedge clk);
    input reset;
    input valid;
    input order;
    input pc_rdata;
    input insn;
    input trap;
    input rd_addr;
    input rd_wdata;
    input mem_addr;
    input mem_rmask;
    input mem_wmask;
    input mem_rdata;
    input mem_wdata;
  endclocking

  task automatic wait_clks(input int num);
    repeat (num) @(monitor_cb);
  endtask
endinterface
