// Copyright lowRISC contributors.
// SPDX-License-Identifier: Apache-2.0
// Modified from Ibex's core_ibex_tb_top.sv: reduced to clock, reset, memory interfaces and the core.

`include "uvm_macros.svh"

module tb_top;

  import uvm_pkg::*;
  import my_test_pkg::*;

  localparam bit [31:0] BootAddr = 32'h0010_0000;  // first fetch is BootAddr + 0x80

  // Clock
  logic clk = 1'b0;
  always #5 clk = ~clk;

  // Reset (active low)
  logic rst_n = 1'b0;
  initial begin
    repeat (10) @(posedge clk);
    @(negedge clk);
    rst_n = 1'b1;
  end

  ibex_mem_intf instr_mem_vif (.clk(clk));
  ibex_mem_intf data_mem_vif  (.clk(clk));
  core_ibex_rvfi_if rvfi_vif  (.clk(clk));


  assign instr_mem_vif.reset = ~rst_n;
  assign data_mem_vif.reset  = ~rst_n;

  // Instruction port never writes
  assign instr_mem_vif.we    = 1'b0;
  assign instr_mem_vif.be    = '0;
  assign instr_mem_vif.wdata = '0;

  // maxperf settings; all other parameters keep their defaults
  ibex_top_tracing #(
    .RV32M           (ibex_pkg::RV32MSingleCycle),
    .BranchTargetALU (1'b1),
    .WritebackStage  (1'b1)
  ) dut (
    .clk_i                     (clk),
    .rst_ni                    (rst_n),
    .test_en_i                 (1'b0),
    .scan_rst_ni               (1'b1),
    .ram_cfg_icache_tag_i      ('{default: prim_ram_1p_pkg::RAM_1P_CFG_REQ_DEFAULT}),
    .ram_cfg_icache_tag_o      (                           ),
    .ram_cfg_icache_data_i     ('{default: prim_ram_1p_pkg::RAM_1P_CFG_REQ_DEFAULT}),
    .ram_cfg_icache_data_o     (                           ),

    .hart_id_i                 (32'b0),
    .boot_addr_i               (BootAddr),
    .trvk_heap_base_addr_i     (32'b0),

    // Instruction port
    .instr_req_o               (instr_mem_vif.request),
    .instr_gnt_i               (instr_mem_vif.grant),
    .instr_rvalid_i            (instr_mem_vif.rvalid),
    .instr_addr_o              (instr_mem_vif.addr),
    .instr_rdata_i             (instr_mem_vif.rdata),
    .instr_rdata_intg_i        ('0),
    .instr_err_i               (1'b0),

    // Data port
    .data_req_o                (data_mem_vif.request),
    .data_gnt_i                (data_mem_vif.grant),
    .data_rvalid_i             (data_mem_vif.rvalid),
    .data_we_o                 (data_mem_vif.we),
    .data_be_o                 (data_mem_vif.be),
    .data_addr_o               (data_mem_vif.addr),
    .data_wdata_o              (data_mem_vif.wdata),
    .data_wdata_intg_o         (),
    .data_tag_o                (),
    .data_rdata_i              (data_mem_vif.rdata),
    .data_rdata_intg_i         ('0),
    .data_tag_i                (ibex_pkg::IbexMuBiOff),
    .data_err_i                (1'b0),

    .trvk_revbm_req_o          (),
    .trvk_revbm_gnt_i          (1'b0),
    .trvk_revbm_rvalid_i       (1'b0),
    .trvk_revbm_addr_o         (),
    .trvk_revbm_rdata_i        ('0),
    .trvk_revbm_rdata_intg_i   ('0),
    .trvk_revbm_err_i          (1'b0),

    .irq_software_i            (1'b0),
    .irq_timer_i               (1'b0),
    .irq_external_i            (1'b0),
    .irq_fast_i                ('0),
    .irq_nm_i                  (1'b0),

    .scramble_key_valid_i      (1'b0),
    .scramble_key_i            ('0),
    .scramble_nonce_i          ('0),
    .scramble_req_o            (),

    .debug_req_i               (1'b0),
    .crash_dump_o              (),
    .double_fault_seen_o       (),

    .cheriot_enable_i          (ibex_pkg::IbexMuBiOff),
    .cheriot_enable_shadow_i   (ibex_pkg::IbexMuBiOff),
    .cheriot_enable_cmp_i      (ibex_pkg::IbexMuBiOff),

    .fetch_enable_i            (ibex_pkg::IbexMuBiOn),
    .mcounteren_writable_i     (ibex_pkg::IbexMuBiOn),
    .alert_minor_o             (),
    .alert_major_internal_o    (),
    .alert_major_bus_o         (),
    .core_sleep_o              (),

    .lockstep_cmp_en_o         (),
    .data_req_shadow_o         (),
    .data_we_shadow_o          (),
    .data_be_shadow_o          (),
    .data_addr_shadow_o        (),
    .data_wdata_shadow_o       (),
    .data_wdata_intg_shadow_o  (),
    .instr_req_shadow_o        (),
    .instr_addr_shadow_o       (),
    .trvk_revbm_req_shadow_o   (),
    .trvk_revbm_addr_shadow_o  ()
  );


  assign rvfi_vif.reset     = ~rst_n;
  assign rvfi_vif.valid     = dut.rvfi_valid;
  assign rvfi_vif.order     = dut.rvfi_order;
  assign rvfi_vif.insn      = dut.rvfi_insn;
  assign rvfi_vif.trap      = dut.rvfi_trap;
  assign rvfi_vif.pc_rdata  = dut.rvfi_pc_rdata;
  assign rvfi_vif.rd_addr   = dut.rvfi_rd_addr;
  assign rvfi_vif.rd_wdata  = dut.rvfi_rd_wdata;
  assign rvfi_vif.mem_addr  = dut.rvfi_mem_addr;
  assign rvfi_vif.mem_rmask = dut.rvfi_mem_rmask;
  assign rvfi_vif.mem_wmask = dut.rvfi_mem_wmask;
  assign rvfi_vif.mem_rdata = dut.rvfi_mem_rdata;
  assign rvfi_vif.mem_wdata = dut.rvfi_mem_wdata;

  initial begin
    uvm_config_db#(virtual ibex_mem_intf)::set(null, "*", "instr_vif", instr_mem_vif);
    uvm_config_db#(virtual ibex_mem_intf)::set(null, "*", "data_vif", data_mem_vif);
    uvm_config_db#(virtual core_ibex_rvfi_if)::set(null, "*", "rvfi_if", rvfi_vif);
    run_test("ibex_first_test");  // named here because UVM_NO_DPI cannot read +UVM_TESTNAME
  end

endmodule