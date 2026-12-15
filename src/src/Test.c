#include "simple_system_common.h"

extern uint32_t test_body(uint32_t a, uint32_t b);

int main(void) {
  uint32_t r = test_body(5, 7);
  puts("result: 0x");
  puthex(r);
  puts("\n");
  return 0;
}