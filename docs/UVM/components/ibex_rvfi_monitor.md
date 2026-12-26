* protected virtual core_ibex_rvfi_if vif;
instantiates the interface connecting it to the tb_top from which it reads rvfi data directly.

* uvm_analysis_port#(ibex_rvfi_seq_item) item_collected_port;
the monitor's broadcast port(one to many) which boradcasts every retired instruction to all the components listening scoreboard,coverage collector. item_collected_port is mentioned in the run_phase.

*   function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(virtual core_ibex_rvfi_if)::get(this, "", "rvfi_if", vif))
      `uvm_fatal("NOVIF", "rvfi_if not found in config_db")
    item_collected_port = new("item_collected_port", this);
  endfunction: build_phase
build phase w a super meaning it builds the parent class's build_phase first, this one needs config_db to pass the handle, as it needs to access rvfi interface. instantiates item_collected_port.

* virtual task run_phase(uvm_phase phase);
defines a local rvfi object, waits till the top tb module sets reset low(functioning), runs a forever loop, if data is not valid it runs without taking any values, then notes values from the interface to local object to publish

* item_collected_port.write(trans_collected);
publishes the data collected in local object called trans_collected to all the subscribers.
