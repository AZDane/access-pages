#pragma once
#include <dlfcn.h>
#include <support/check.h>
static void *xdlsym(void *h,const char *n) { void *p=dlsym(h,n); if (!p) _exit(1); return p; }
