#pragma once
#include <sys/stat.h>
#include <support/check.h>
static void xmkdir(const char *p, mode_t m) { TEST_COMPARE(mkdir(p,m),0); }
static void xsymlink(const char *a,const char *b) { TEST_COMPARE(symlink(a,b),0); }
