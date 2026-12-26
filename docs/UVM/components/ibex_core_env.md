* ibex_response_driver   response_driver;
  ibex_rvfi_monitor      rvfi_monitor;
instantiates the required components inside to be build that further build the things inside them.

* function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    // no check for the config_db here to setup anything cuz basic test doesnt have config_db
    response_driver = ibex_response_driver::type_id::create("response_driver", this);
    rvfi_monitor = ibex_rvfi_monitor::type_id::create("rvfi_monitor", this);
  endfunction : build_phase

