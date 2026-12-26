* wire is a safe option for datatype as it is allowed to have multiple drivers. when the DUT sends a request signal , UVM testbench has to send a grant high, followed by instr + rvalid high on the next cycle together.

* clocking response_driver_cb @(posedge clk);
means that the response driver samples inputs and drives outputs only when the timer specifies, it acts as a scheduler to prevent race conditions


