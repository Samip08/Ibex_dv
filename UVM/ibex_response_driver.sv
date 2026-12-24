class ibex_response_driver extends uvm_driver;

  `uvm_component_utils(ibex_response_driver)

  localparam bit [31:0] BASE  = 32'h0010_0000;
  localparam int        DEPTH = 65536;

  virtual ibex_mem_intf instr_vif;
  virtual ibex_mem_intf data_vif;
  bit done;

  logic [31:0] mem [DEPTH];

  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction : new

  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(virtual ibex_mem_intf)::get(this, "", "instr_vif", instr_vif))
      `uvm_fatal("NOVIF", "instr_vif not found in config_db")
    if (!uvm_config_db#(virtual ibex_mem_intf)::get(this, "", "data_vif", data_vif))
      `uvm_fatal("NOVIF", "data_vif not found in config_db")
    foreach (mem[i]) mem[i] = '0;
    $readmemh("src/src/Test.vmem", mem);   // relative to where you run from
  endfunction : build_phase

  virtual task run_phase(uvm_phase phase);
    reset_signals(instr_vif);
    reset_signals(data_vif);
    wait (instr_vif.response_driver_cb.reset === 1'b0);
    forever begin
      fork begin : isolation_fork
        fork
          drive_stimulus(instr_vif);
          drive_stimulus(data_vif);
          wait (instr_vif.response_driver_cb.reset === 1'b1);
        join_any
        disable fork;
      end join
      handle_reset();
    end
  endtask : run_phase

  virtual protected task handle_reset();
    reset_signals(instr_vif);
    reset_signals(data_vif);
    wait (instr_vif.response_driver_cb.reset === 1'b0);
  endtask : handle_reset

  virtual protected task reset_signals(virtual ibex_mem_intf vif);
    vif.response_driver_cb.rvalid <= 1'b0;
    vif.response_driver_cb.grant  <= 1'b0;
    vif.response_driver_cb.rdata  <= 'b0;
  endtask : reset_signals

  virtual protected task drive_stimulus(virtual ibex_mem_intf vif);
    bit [31:0]   addr;
    int unsigned idx;

    @(vif.response_driver_cb);
    vif.response_driver_cb.grant <= 1'b1;          // zero delay: always ready

    forever begin
      @(vif.response_driver_cb);
      vif.response_driver_cb.rvalid <= vif.response_driver_cb.request;

      if (vif.response_driver_cb.request === 1'b1) begin
        addr = vif.response_driver_cb.addr;
        idx  = (addr - BASE) >> 2;

        if (vif.response_driver_cb.we === 1'b1 && addr == 32'h0002_0008)
          done = 1'b1;                             // simple_system halt write
        else if (idx < DEPTH) begin
          if (vif.response_driver_cb.we === 1'b1) begin
            for (int b = 0; b < 4; b++)
              if (vif.response_driver_cb.be[b])
                mem[idx][8*b +: 8] = vif.response_driver_cb.wdata[8*b +: 8];
          end else
            vif.response_driver_cb.rdata <= mem[idx];
        end
        `uvm_info("MEM", $sformatf("addr=%08h we=%b", addr, vif.response_driver_cb.we), UVM_LOW)
      end
    end
  endtask : drive_stimulus

endclass : ibex_response_driver
