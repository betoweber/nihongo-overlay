/* glibc keeps freed pages for reuse; an idle worker gives them back. */
#ifdef __GLIBC__
#include <malloc.h>
void yomibento_reader_trim(void) { malloc_trim(0); }
#else
void yomibento_reader_trim(void) {}
#endif
