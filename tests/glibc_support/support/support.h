#pragma once
#include <stdarg.h>
#include <locale.h>
#include <support/check.h>
static const char *support_objdir_root = "/glibc-tests";
static void *xmalloc(size_t n) { void *p=malloc(n); TEST_VERIFY(p!=NULL); return p; }
static char *xasprintf(const char *fmt, ...) { char *p; va_list a; va_start(a,fmt); int n=vasprintf(&p,fmt,a); va_end(a); TEST_VERIFY(n>=0); return p; }
static void xsetlocale(int cat,const char *s) { TEST_VERIFY(setlocale(cat,s)!=NULL); }
