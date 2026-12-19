#pragma once
#include <support/support.h>
static char *support_create_temp_directory(const char *prefix) { char *p=xasprintf("/tmp/%sXXXXXX",prefix); TEST_VERIFY(mkdtemp(p)!=NULL); return p; }
static void add_temp_file(const char *p) { (void)p; }
