#pragma once
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define FAIL(...) do { fprintf(stderr, "%s:%d: ", __FILE__, __LINE__); fprintf(stderr, __VA_ARGS__); fputc('\n', stderr); _exit(1); } while (0)
#define TEST_VERIFY(x) do { if (!(x)) FAIL("failed: %s", #x); } while (0)
#define TEST_VERIFY_EXIT(x) TEST_VERIFY(x)
#define TEST_COMPARE(x,y) TEST_VERIFY((x)==(y))
#define TEST_COMPARE_STRING(x,y) TEST_VERIFY(strcmp((x),(y))==0)
