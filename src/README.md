running assembly tests, load your assembly code in Test_source.S
cd ~/ibex-ml-dv/src/src

cleaup previous make files and create new makefile for current run(.o , .d, .bin, .logs , .vmem, .elf)
make clean       
make distclean
make ARCH=rv32im_zicsr

cleanup previous logs(might overwrite itself, not neccesary)
cd ~/ibex-ml-dv
rm -f trace_core_*.log

run simulation after makefile is done
~/ibex-ml-dv/scripts/run.sh ~/ibex-ml-dv/src/src/Test.elf

to check output 
cat ~/ibex-ml-dv/out/ibex_simple_system.log