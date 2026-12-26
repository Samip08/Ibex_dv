* import uvm_pkg::* contains the uvm associated classes, functions, types and parameters, it contains basic classes like uvm_driver, uvm_monitor, uvm_agent. stimulus and sequencing like uvm_sequence_item, uvm_sequencer. config and phasing like uvm_config_db.

* uvm_macros.svh contains preprocessed macros factory macros like uvm_component_utils, uvm_object_utils. logging macros like uvm_info, uvm_warning.

* test package usually list down the env(s), other components like a common scoreboard, however we dont have an env container so it lists directly the component.(interfaces and top level testbenches are not allowed in this list)

* `uvm_component_utils is used for generating boilerplate code, it creates a component which can extend a component utils class.

* function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction : new
is the standard function for making a new component defining itself and the parent component that it extends on

* BUILD PHASE
function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      env = core_ibex_env::type_id::create("env", this);
    endfunction : build_phase
super.build_phase or super.new basically means it builds the requirements from the parent class first, in the sense a super.build_phase runs the parent classes's(the tet uvm that this file extends/build upon, that is the framework) build phase first before any specifications of the child are adopted. Type_id::create is a factory method for create, and its useful because its not a hardcoded create, rather it allows extending on a base, so if extending is available it swaps for it.

* virtual task run_phase(uvm_phase phase);
      phase.raise_objection(this);
      fork
        begin
          wait (env.response_driver.done);
          `uvm_info("TEST", "program finished", UVM_LOW)
        end
        begin
          #1ms;
          `uvm_error("TEST", "timeout: no halt write seen")
        end
      join_any
      disable fork;
      #100ns;   // let the last instructions reach the monitor
      phase.drop_objection(this);
    endtask : run_phase
here its a virtual task because it asks for the run_phase from the parent module which extends it uvm_test to not be run rather this be run. run phase is the one with physical delays and requires to return an output so its a task. we raise an objection in the start and it is only dropped before end of the run_phase, calling it an end to task.

* fork creates two child processes running in parallel here(begin ... end), one of them waits for the driver to send a signal done, other is a watchdog timer of 1 ms ,one of these ends first and the join_any removes the other one, so it doesnt remain hanging in memory